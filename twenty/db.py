"""SQLite access: connections, migrations and transactions.

SQLite serialises writers. Every state-changing operation runs inside
`transaction()` which issues BEGIN IMMEDIATE, so two concurrent requests for
the same game can never both read "room not completed" and both award the
completion reward.
"""
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from twenty import settings

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
_migrate_lock = threading.Lock()
_migrated: set[str] = set()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Tests replace this to move the clock forward.
clock = utcnow


def now() -> datetime:
    return clock()


def iso(dt: datetime | None = None) -> str:
    return (dt or now()).astimezone(timezone.utc).isoformat(timespec="milliseconds")


def parse(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def connect(path: str | None = None) -> sqlite3.Connection:
    path = path or settings.DATABASE_PATH
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000")
    conn.execute("PRAGMA foreign_keys = ON")
    if path != ":memory:":
        conn.execute("PRAGMA synchronous = NORMAL")
    _initialize(conn, path)
    return conn


def _initialize(conn: sqlite3.Connection, path: str) -> None:
    """Switch the file to WAL mode and apply migrations ONCE per database file.

    Both steps need an exclusive lock; when many first requests arrive together
    (or many players register at once) they must not race each other, so they
    run under a process-wide lock and are skipped afterwards. WAL mode is stored
    in the database file itself, so it only has to be set once.
    """
    memory = path == ":memory:"
    if not memory and path in _migrated:
        return
    with _migrate_lock:
        if not memory and path in _migrated:
            return
        if not memory:
            for attempt in range(50):
                try:
                    conn.execute("PRAGMA journal_mode = WAL")
                    break
                except sqlite3.OperationalError:   # another process holds the file for a moment
                    if attempt == 49:
                        raise
                    time.sleep(0.1)
        migrate(conn)
        if not memory:
            _migrated.add(path)


def migrate(conn: sqlite3.Connection) -> None:
    """Apply every migrations/NNN_*.sql file that has not been applied yet.
    Each file runs in its own BEGIN IMMEDIATE transaction and is re-checked inside
    it, so two processes starting at the same time cannot apply a file twice."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
    for file in sorted(MIGRATIONS_DIR.glob("*.sql")):
        conn.execute("BEGIN IMMEDIATE")
        try:
            if conn.execute("SELECT 1 FROM schema_migrations WHERE version = ?", (file.stem,)).fetchone():
                conn.execute("COMMIT")
                continue
            for statement in _split_sql(file.read_text(encoding="utf-8")):
                conn.execute(statement)
            conn.execute("INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)", (file.stem, iso()))
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise


def _split_sql(script: str) -> list[str]:
    """Split a script into statements; triggers (BEGIN ... END;) stay whole."""
    statements, buffer = [], ""
    for line in script.splitlines():
        if line.strip().startswith("--"):
            continue
        buffer += line + "\n"
        if sqlite3.complete_statement(buffer):
            statements.append(buffer.strip().rstrip(";").strip())
            buffer = ""
    if buffer.strip():
        statements.append(buffer.strip())
    return [s for s in statements if s]


@contextmanager
def transaction(conn: sqlite3.Connection):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def get_db():
    """FastAPI dependency: one connection per request."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
