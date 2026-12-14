"""Registro SQLite locale. Un solo coordinatore per raccolta."""
import sqlite3
from contextlib import contextmanager, closing
from studio.core import Error, ErrorCode, Job, State, StudioError


class Store:
    def __init__(self, root):
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path = root / "jobs.sqlite3"
        with self.db() as db:
            if db.execute("PRAGMA user_version").fetchone()[0] not in (0, 1):
                raise StudioError(ErrorCode.INVALID_INPUT, "Versione database incompatibile.")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
              id TEXT PRIMARY KEY,asset_id TEXT,version TEXT,task TEXT,state TEXT,
              stage TEXT,updated_at INTEGER,result_key TEXT,error_code TEXT,body TEXT);
            CREATE TABLE IF NOT EXISTS artifacts(
              key TEXT PRIMARY KEY,kind TEXT,relative_path TEXT,created_at INTEGER);
            CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY, job_id TEXT, slot INTEGER);
            PRAGMA user_version=1;
            """)
            for body, in db.execute("SELECT body FROM jobs WHERE state IN ('queued','running')").fetchall():
                job = Job.model_validate_json(body)
                job.state, job.stage = State.FAILED, "interrotto"
                job.error = Error(code=ErrorCode.INTERRUPTED, message="Servizio riavviato.", retryable=True)
                self._put(db, job, None)

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            yield db

    def _put(self, db, job, key):
        db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,unixepoch(),?,?,?)",
                   (job.id, job.asset_id, job.version, job.task, job.state, job.stage, key,
                    job.error.code if job.error else None, job.model_dump_json()))
        if key:
            db.execute("INSERT OR REPLACE INTO artifacts VALUES (?,?,?,unixepoch())",
                       (key, job.task, "results/" + key))
            for i, c in enumerate(getattr(job.result, "candidates", [])):
                db.execute("INSERT INTO candidates VALUES (?,?,?)", (c.id, job.id, i))

    def put(self, job, key=None):
        with self.db() as db:
            self._put(db, job, key)

    def get(self, uid):
        with self.db() as db:
            row = db.execute("SELECT body FROM jobs WHERE id=?", (uid,)).fetchone()
        if not row:
            raise StudioError(ErrorCode.NOT_FOUND, "Lavoro non trovato.")
        return Job.model_validate_json(row[0])

    def candidate(self, uid):
        with self.db() as db:
            row = db.execute("""SELECT job_id,result_key,slot FROM candidates
                              JOIN jobs ON candidates.job_id=jobs.id WHERE candidates.id=?""",
                             (uid,)).fetchone()
        if not row:
            raise StudioError(ErrorCode.NOT_FOUND, "Miniatura non trovata.")
        return self.get(row[0]), row[1], row[2]

    def clear(self):
        with self.db() as db:
            for table in ("jobs", "candidates", "artifacts"):
                db.execute(f"DELETE FROM {table}")
