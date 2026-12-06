from concurrent.futures import ThreadPoolExecutor
import pytest
from bootstrap import ensure_research_database
from platform_core import Platform


def test_empty_installation_and_repeat_startup(tmp_path):
    path = tmp_path / 'research.db'
    # Matches the empty schema left by the previously deployed dashboard.
    p = Platform(path); p.db.close()
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(ensure_research_database, [path, path]))
    assert sorted(results) == [False, True]
    p = Platform(path)
    assert len(p.rows('evidence')) == 31
    assert len(p.rows('patents')) == 5
    assert sum(t['status'] == 'Complete' for t in p.rows('tasks')) == 16
    assert len(p.rows('approvals')) == 12
    assert all(a['status'] == 'Pending' for a in p.rows('approvals'))
    assert not p.db.execute('PRAGMA foreign_key_check').fetchall()
    before = p.rows('audit'); p.db.close()
    assert ensure_research_database(path) is False
    p = Platform(path); assert p.rows('audit') == before; p.db.close()


def test_existing_work_is_never_replaced(tmp_path):
    path = tmp_path / 'custom.db'
    p = Platform(path)
    with p.db:
        task = p.task('Existing private project task', 'systems')
    p.db.close()
    assert ensure_research_database(path) is False
    p = Platform(path)
    assert [t['id'] for t in p.rows('tasks')] == [task]
    assert not p.rows('evidence')
    p.db.close()


def test_failed_build_leaves_target_empty_and_retryable(tmp_path, monkeypatch):
    import research.register_fto as fto
    original = fto.run
    def fail(*args, **kwargs):
        raise ValueError('Fixture import failure')
    path = tmp_path / 'failed.db'
    monkeypatch.setattr(fto, 'run', fail)
    with pytest.raises(ValueError, match='Fixture import failure'):
        ensure_research_database(path)
    p = Platform(path); assert not p.rows('tasks'); p.db.close()
    monkeypatch.setattr(fto, 'run', original)
    assert ensure_research_database(path)
