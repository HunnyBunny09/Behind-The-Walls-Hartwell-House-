"""Settings loader, settings.json and the Game ID trigger."""
import os
import sqlite3
import stat
import sys

import pytest

from twenty import accounts, llm, mailer, settings
from twenty.errors import AppError


def test_environment_wins_over_settings_file(dbfile, monkeypatch):
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    settings.save_file({"OPENAI_MODEL": "from-file"})
    assert settings.get("OPENAI_MODEL") == "from-file" and settings.source("OPENAI_MODEL") == "settings"
    monkeypatch.setenv("OPENAI_MODEL", "from-env")
    assert settings.get("OPENAI_MODEL") == "from-env" and settings.source("OPENAI_MODEL") == "environment"


def test_settings_file_is_private_and_only_known_names(dbfile, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings.save_file({"OPENAI_API_KEY": "sk-test-1234567890abcd"})
    path = settings.settings_file()
    assert path.parent == settings.data_dir()
    if sys.platform != "win32":
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    assert settings.masked(settings.get("OPENAI_API_KEY")) == "••••abcd"
    with pytest.raises(ValueError):
        settings.save_file({"DATABASE_PATH": "/etc/passwd"})


def test_game_id_cannot_change(conn):
    p = accounts.register(conn, "alice", "a@example.com", "secret123", "secret123")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE players SET game_id = 'SOUL-99999' WHERE id = ?", (p["id"],))
    conn.execute("UPDATE players SET username = 'alice2' WHERE id = ?", (p["id"],))   # other columns still change


def test_case_insensitive_unique_username(conn):
    accounts.register(conn, "Alice", "a@example.com", "secret123", "secret123")
    with pytest.raises(AppError):
        accounts.register(conn, "ALICE", "b@example.com", "secret123", "secret123")


def test_password_reset_off_without_email(conn, monkeypatch):
    accounts.register(conn, "alice", "a@example.com", "secret123", "secret123")
    monkeypatch.setattr(settings, "MAIL_TO_CONSOLE", False)
    for name in ("SMTP_HOST", "SMTP_USER"):
        monkeypatch.delenv(name, raising=False)
    assert not mailer.reset_enabled()
    with pytest.raises(AppError) as exc:
        accounts.request_password_reset(conn, "a@example.com")
    assert exc.value.code == "reset_off"


def test_provider_guess():
    assert mailer.guess_provider("me@gmail.com")["host"] == "smtp.gmail.com"
    assert mailer.guess_provider("me@outlook.com")["host"] == "smtp-mail.outlook.com"
    assert mailer.guess_provider("me@example.org") is None


def test_rejected_key_is_reported(dbfile, monkeypatch):
    class Rejected(Exception):
        status_code = 401

    class Model:
        def invoke(self, _):
            raise Rejected("Incorrect API key provided: sk-...abcd")

    monkeypatch.setattr(llm, "get_llm", lambda: Model())
    with pytest.raises(llm.AIUnavailable):
        llm.ask("system", "user")
    assert "rejected" in llm.problem()
    llm.reset()
    assert llm.problem() is None
