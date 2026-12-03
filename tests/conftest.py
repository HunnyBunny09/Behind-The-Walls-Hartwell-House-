import sys
from datetime import timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mystery import accounts, db, game, settings  # noqa: E402


class Clock:
    def __init__(self):
        self.t = db.utcnow()

    def __call__(self):
        return self.t

    def advance(self, seconds: int):
        self.t += timedelta(seconds=seconds)


@pytest.fixture()
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(db, "clock", c)
    return c


@pytest.fixture()
def dbfile(tmp_path, monkeypatch):
    path = str(tmp_path / "test.sqlite3")
    monkeypatch.setattr(settings, "DATABASE_PATH", path)
    monkeypatch.setattr(settings, "EVENT_CHANCE", 0.0)   # no random events unless a test asks
    monkeypatch.setattr(game, "USE_AI", False)            # tests never call the network
    monkeypatch.setattr(settings, "AI_ENABLED", False)
    return path


@pytest.fixture()
def conn(dbfile, clock):
    c = db.connect(dbfile)
    yield c
    c.close()


def make_player(conn, name="alice"):
    accounts.register(conn, name, f"{name}@example.com", "secret123", "secret123")
    return conn.execute("SELECT * FROM players WHERE username = ?", (name,)).fetchone()


@pytest.fixture()
def player(conn):
    return make_player(conn)
