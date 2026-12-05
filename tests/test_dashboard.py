from pathlib import Path
from streamlit.testing.v1 import AppTest
from platform_core import Platform
from seed import seed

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
