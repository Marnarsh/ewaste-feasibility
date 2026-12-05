import copy
import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from platform_core import Platform, RESTRICTED


@pytest.fixture
def p(tmp_path):
    platform = Platform(tmp_path / 'test.db')
    yield platform
    platform.db.close()


def prepared(p, title='Research'):
    req = p.record('requirements', 'Evidence requirement', {'must': 'trace sources'})
    task = p.task(title, 'systems')
    p.db.commit()
    packet = next(x for x in p.dispatch() if x['task']['id'] == task)
    result = {
        'execution_id': packet['execution_id'], 'agent': 'systems',
        'status': 'Under review', 'summary': 'Bounded literature findings',
        'findings': [{
            'title': 'Primary source', 'url': 'https://example.org/primary',
            'publication_date': None, 'retrieved_at': '2026-12-05',
            'evidence': 'A reported observation', 'interpretation': 'Needs validation',
            'confidence': 'medium', 'limitations': 'Not an operational approval',
            'agent': 'systems', 'kind': 'supplier claim', 'related_ids': [req],
        }], 'unresolved': ['Confirm downstream acceptance'],
    }
    return task, result


def complete(p, task, result):
    p.import_result(result)
    checks = {x: True for x in json.loads(p.get_task(task)['criteria'])}
    p.review(task, 'independent', checks, 'Desk-research acceptance only')


def test_database_integrity_and_persistence(p):
    task, result = prepared(p)
    complete(p, task, result)
    assert p.db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert p.db.execute('PRAGMA foreign_key_check').fetchall() == []
    reopened = Platform(p.path)
    try:
        assert reopened.get_task(task)['status'] == 'Complete'
        assert len(reopened.rows('evidence')) == 1
    finally:
        reopened.db.close()
    with pytest.raises(sqlite3.IntegrityError):
        p.link('missing', task)
    p.db.rollback()


def test_dependencies_and_cycles(p):
    parent = p.task('Parent', 'systems')
    child = p.task('Child', 'systems')
    p.dependency(child, parent)
    with pytest.raises(ValueError, match='cycle'):
        p.dependency(parent, child)
    with pytest.raises(ValueError, match='Dependencies'):
        p.transition(child, 'Ready')
    p.db.commit()
    packets = p.dispatch()
    assert [x['task']['id'] for x in packets] == [parent]
    assert p.get_task(child)['status'] == 'Backlog'
    with pytest.raises(ValueError, match='locked'):
        p.dependency(parent, child)


def test_invalid_transition_and_acceptance_gate(p):
    task, result = prepared(p)
    with pytest.raises(ValueError):
        p.transition(task, 'Complete')
    p.import_result(result)
    with pytest.raises(ValueError, match='review'):
        p.transition(task, 'Complete')
    checks = {x: True for x in json.loads(p.get_task(task)['criteria'])}
    with pytest.raises(ValueError, match='Independent'):
        p.review(task, 'systems', checks, 'self review')
    with pytest.raises(ValueError, match='criterion'):
        p.review(task, 'independent', {}, 'missing checks')
    checks[next(iter(checks))] = False
    p.review(task, 'independent', checks, 'Criteria not met')
    assert p.get_task(task)['status'] == 'Rejected'


@pytest.mark.parametrize('action', sorted(RESTRICTED))
def test_restricted_actions_need_approval_and_never_dispatch(p, action):
    task = p.task('Restricted ' + action, 'systems', action=action)
    with pytest.raises(PermissionError):
        p.transition(task, 'Ready')
    approval = p.request_approval(task, 'Concrete unsent draft')
    p.db.commit()
    assert p.dispatch() == []
    p.decide_approval(approval, True, 'Test human', 'Fixture authorization')
    p.transition(task, 'Ready')
    p.db.commit()
    assert p.dispatch() == []
    assert p.get_task(task)['status'] == 'Ready'


def test_scope_and_spending_limits(p):
    task = p.task('Purchase', 'systems', action='purchase', amount=10, scope='one exact item')
    approval = p.request_approval(task, 'Concrete quotation', max_amount=10)
    p.decide_approval(approval, True, 'Human', 'Fixture')
    with pytest.raises(PermissionError, match='limit'):
        p.transition(task, 'Ready')
    p.set_budget(10, 'Human', 'Fixture budget')
    altered = p.get_task(task)
    altered['scope'] = 'different item'
    with pytest.raises(PermissionError, match='Exact'):
        p.authorization(altered)
    p.transition(task, 'Ready')
    with pytest.raises(ValueError):
        p.decide_approval(approval, True, 'Human', 'Reuse decision')


@pytest.mark.parametrize('amount', [-1, float('inf'), float('nan')])
def test_nonfinite_negative_spending_rejected(p, amount):
    with pytest.raises(ValueError):
        p.task('Bad spend', 'systems', amount=amount)
    with pytest.raises(ValueError):
        p.set_budget(amount, 'Human', 'Fixture')


def test_duplicate_detection_and_traceability(p):
    task, result = prepared(p)
    assert p.task('  RESEARCH  ', 'systems') == task
    execution = p.import_result(result)
    assert p.import_result(copy.deepcopy(result)) == execution
    assert len(p.rows('sources')) == len(p.rows('evidence')) == 1
    assert len([x for x in p.rows('tasks') if x['title'].startswith('Resolve:')]) == 1
    ev = p.rows('evidence')[0]
    assert any(x['from_id'] == ev['id'] and x['to_id'] == task for x in p.rows('links'))
    requirement = result['findings'][0]['related_ids'][0]
    assert any(x['from_id'] == ev['id'] and x['to_id'] == requirement for x in p.rows('links'))


@pytest.mark.parametrize('mutation', ['missing_source', 'missing_trace', 'bad_trace', 'bad_agent', 'bad_kind', 'bad_date', 'empty_findings'])
def test_bad_result_atomic_rejection(p, mutation):
    task, result = prepared(p)
    f = result['findings'][0]
    if mutation == 'missing_source': del f['url']
    elif mutation == 'missing_trace': f['related_ids'] = []
    elif mutation == 'bad_trace': f['related_ids'] = [task]
    elif mutation == 'bad_agent': f['agent'] = 'other'
    elif mutation == 'bad_kind': f['kind'] = 'proven safe'
    elif mutation == 'bad_date': f['retrieved_at'] = 'yesterday'
    elif mutation == 'empty_findings': result['findings'] = []
    with pytest.raises(ValueError):
        p.import_result(result)
    assert p.rows('evidence') == []
    assert p.rows('sources') == []
    assert p.get_task(task)['status'] == 'In progress'


def test_interruption_recovery_rejects_stale_import(p):
    task, result = prepared(p)
    p.db.execute("UPDATE executions SET lease_until='2000-01-01T00:00:00+00:00'")
    p.db.commit()
    with pytest.raises(ValueError, match='expired'):
        p.import_result(result)
    assert p.recover() == [result['execution_id']]
    assert p.get_task(task)['status'] == 'Ready'
    assert p.recover() == []
    fresh = p.dispatch()[0]
    assert fresh['execution_id'] != result['execution_id']
    with pytest.raises(ValueError, match='active'):
        p.import_result(result)
    result['execution_id'] = fresh['execution_id']
    p.import_result(result)
    assert p.get_task(task)['status'] == 'Under review'


def test_bounded_dispatch(p):
    for i in range(6): p.task(f'Task {i}', 'systems', priority=i)
    p.db.commit()
    assert len(p.dispatch(max_tasks=2)) == 2
    assert len(p.dispatch(max_tasks=3)) == 1
    assert p.dispatch() == []
    with pytest.raises(ValueError): p.dispatch(max_tasks=100)
    with pytest.raises(ValueError): p.dispatch(minutes=0)


def test_source_budget_counts_distinct_external_sources(p):
    task, result = prepared(p)
    repeated = copy.deepcopy(result['findings'][0])
    repeated['evidence'] = 'A separate observation from the same source'
    internal = copy.deepcopy(repeated)
    internal['url'] = 'document:internal-judgment'
    internal['kind'] = 'engineering judgment'
    result['findings'] += [repeated, internal]
    p.validate_result(result, p.get_task(task), 1)
    result['findings'].append(dict(repeated, url='https://example.org/second'))
    with pytest.raises(ValueError):
        p.validate_result(result, p.get_task(task), 1)


def test_mock_separation(p, tmp_path):
    p.task('Production task', 'systems')
    p.db.commit()
    with pytest.raises(ValueError, match='isolated'):
        p.dispatch('mock')
    mock = Platform(tmp_path / 'mock.db')
    try:
        mock.db.execute("UPDATE settings SET value='mock' WHERE key='mode'")
        mock.task('Synthetic task', 'mock')
        mock.db.commit()
        with pytest.raises(ValueError, match='isolated'): mock.dispatch('native')
        assert len(mock.dispatch('mock')) == 1
        assert not p.rows('executions')
    finally:
        mock.db.close()


def test_report_and_csv_are_reviewable(p):
    task, result = prepared(p)
    complete(p, task, result)
    p.record('assumptions', '=formula', {'unknown': True})
    p.db.commit()
    report = p.report()
    assert 'HOLD advancement' in report
    assert 'https://example.org/primary' in report
    assert 'supplier claim' in report
    assert 'Not an operational approval' in report
    assert 'downstream acceptance' in report
    assert "'=formula" in p.export_csv('assumptions')
    with pytest.raises(ValueError): p.rows('tasks; DROP TABLE tasks')


def test_positive_cost_work_cannot_dispatch_even_when_approved(p):
    p.set_budget(10, 'Human', 'Total authorized fixture spend')
    for i in range(2):
        task = p.task(f'Paid analysis {i}', 'systems', action='research', amount=10)
        approval = p.request_approval(task, 'Concrete paid analysis scope', 10)
        p.decide_approval(approval, True, 'Human', 'Subject to aggregate budget')
        p.transition(task, 'Ready')
    p.db.commit()
    try:
        packets = p.dispatch()
    except (PermissionError, ValueError):
        packets = []
    assert packets == [], 'No paid execution adapter exists; positive-cost work must stay human-executed'
