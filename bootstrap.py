"""Initialize an empty installation from committed public research, offline.

Build in a temporary database first. Existing project records are never reset.
The process lock serializes Streamlit sessions during first startup. SQLite backup
publishes the complete build atomically; a failed build can be retried safely.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from platform_core import Platform

_INITIALIZE_LOCK = Lock()


def ensure_research_database(path):
    path = Path(path)
    with _INITIALIZE_LOCK:
        target = Platform(path)
        try:
            if target.db.execute('SELECT 1 FROM entities LIMIT 1').fetchone():
                return False
            from ingest_initial import run as import_initial
            from research.register_fto import run as import_fto
            with TemporaryDirectory(prefix='ewaste-bootstrap-') as directory:
                built = Platform(Path(directory) / 'research.db')
                try:
                    import_initial(built, write_artifacts=False)
                    import_fto(built, write_artifacts=False, quiet=True)
                    built.db.commit()
                    if built.db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                        raise ValueError('Research database integrity check failed')
                    if built.db.execute('PRAGMA foreign_key_check').fetchall():
                        raise ValueError('Research traceability check failed')
                    built.db.backup(target.db)
                finally:
                    built.db.close()
            return True
        finally:
            target.db.close()
