from pathlib import Path
from streamlit.testing.v1 import AppTest
from platform_core import Platform
from seed import seed

def test_fresh_cloud_view_has_research_without_write_forms(tmp_path, monkeypatch):
    monkeypatch.setenv('EWASTE_DB', str(tmp_path/'cloud.db'))
    monkeypatch.delenv('EWASTE_ALLOW_EDITS', raising=False)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'dashboard.py'),default_timeout=30).run()
    assert not app.exception
    assert app.metric[0].value == '31'
    assert app.metric[2].value == '12'
    for page in ['Human approvals','Registers','Financial what-if']:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
        assert not app.form_submit_button
    app.sidebar.radio[0].set_value('Registers').run()
    app.selectbox[0].set_value('assumptions').run()
    assert not app.form_submit_button
    assert not app.exception

def test_local_editing_is_explicit_opt_in(tmp_path, monkeypatch):
    monkeypatch.setenv('EWASTE_DB',str(tmp_path/'local.db'))
    monkeypatch.setenv('EWASTE_ALLOW_EDITS','1')
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'dashboard.py'),default_timeout=30).run()
    app.sidebar.radio[0].set_value('Human approvals').run()
    assert not app.exception
    assert any(b.label == 'Record human decision' for b in app.form_submit_button)

def test_dashboard_views_and_registers(tmp_path,monkeypatch):
    db=tmp_path/'dashboard.db'
    p=Platform(db); seed(p); p.db.close()
    monkeypatch.setenv('EWASTE_DB',str(db))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'dashboard.py'),default_timeout=20).run()
    assert not app.exception
    for page in ['Registers','Evidence explorer','Human approvals','Financial what-if','Decision overview']:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
    app.sidebar.radio[0].set_value('Registers').run()
    for table in ['dependencies','prospects','patents','materials','suppliers','requirements','risks','executions','milestones']:
        app.selectbox[0].set_value(table).run()
        assert not app.exception
