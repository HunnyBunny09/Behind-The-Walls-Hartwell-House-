"""One settings loader for developers and for the installed game.

Every setting has the same name as in .env.example. A value is looked up in
this order:

  1. environment variables  (developers: the project's .env is loaded into them)
  2. settings.json           (installed game: written by the first-run pop-up)
  3. the built-in default

settings.json lives in the player's own data folder, never in the install
folder or the repository:
  Windows  %APPDATA%\\HartwellHouse\\settings.json
  Linux    ~/.config/hartwell-house/settings.json   (permissions 600)

Secrets (OPENAI_API_KEY, SMTP_PASSWORD) are never logged and never returned to
the browser; see masked() and the /api/setup endpoints.
"""
import json
import logging
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "HartwellHouse"
LINUX_NAME = "hartwell-house"
ROOT = Path(__file__).resolve().parent          # the twenty/ package
PROJECT_ROOT = ROOT.parent
FROZEN = bool(getattr(sys, "frozen", False))      # True inside the PyInstaller build

if not FROZEN:
    load_dotenv(PROJECT_ROOT / ".env")            # developers
    load_dotenv(ROOT / ".env")                    # older layout, still honoured

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "WARNING").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

SECRET_NAMES = {"OPENAI_API_KEY", "SMTP_PASSWORD"}
# Only these names may be written by the first-run pop-up.
WRITABLE = {"OPENAI_API_KEY", "OPENAI_MODEL", "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD",
            "SMTP_FROM", "SMTP_STARTTLS", "SMTP_SSL"}

_lock = threading.Lock()
_file_cache: dict | None = None


# ------------------------------------------------------------------ data folder

def data_dir() -> Path:
    override = os.environ.get("HARTWELL_DATA_DIR", "").strip()
    if override:
        path = Path(override)
    elif sys.platform == "win32":
        path = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP_NAME
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        path = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / LINUX_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_file() -> Path:
    return data_dir() / "settings.json"


# ------------------------------------------------------------------ settings.json

def _file() -> dict:
    global _file_cache
    with _lock:
        if _file_cache is None:
            try:
                _file_cache = json.loads(settings_file().read_text(encoding="utf-8"))
                if not isinstance(_file_cache, dict):
                    _file_cache = {}
            except (FileNotFoundError, ValueError, OSError):
                _file_cache = {}
        return dict(_file_cache)


def reload_file() -> None:
    global _file_cache
    with _lock:
        _file_cache = None


def save_file(updates: dict) -> None:
    """Merge `updates` into settings.json (None removes a value). Owner-only permissions,
    atomic replace, and only the names in WRITABLE are accepted."""
    unknown = set(updates) - WRITABLE
    if unknown:
        raise ValueError(f"Not a writable setting: {', '.join(sorted(unknown))}")
    current = _file()
    for name, value in updates.items():
        if value is None or value == "":
            current.pop(name, None)
        else:
            current[name] = str(value)
    target = settings_file()
    fd, tmp = tempfile.mkstemp(prefix=".settings-", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(current, handle, indent=2)
        os.chmod(tmp, 0o600)
        os.replace(tmp, target)
        os.chmod(target, 0o600)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    reload_file()


# ------------------------------------------------------------------ lookups

def get(name: str, default: str = "") -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value
    value = str(_file().get(name, "")).strip()
    return value or default


def source(name: str) -> str | None:
    """Where a value comes from: 'environment', 'settings' or None."""
    if os.environ.get(name, "").strip():
        return "environment"
    if str(_file().get(name, "")).strip():
        return "settings"
    return None


def env(name: str, default: str = "") -> str:
    return get(name, default)


def env_int(name: str, default: int) -> int:
    try:
        return int(get(name, str(default)))
    except ValueError:
        return default


def env_bool(name: str, default: bool) -> bool:
    return get(name, "1" if default else "0").lower() in ("1", "true", "yes", "on")


def masked(secret: str) -> str | None:
    return f"••••{secret[-4:]}" if secret else None


# ------------------------------------------------------------------ fixed settings (read once)

DATABASE_PATH = get("DATABASE_PATH") or str(
    data_dir() / "hartwell.sqlite3" if FROZEN else ROOT / "data" / "hartwell.sqlite3"
)
API_HOST = get("API_HOST", "127.0.0.1")
API_PORT = env_int("API_PORT", 8401)
CORS_ORIGINS = [o.strip() for o in get("CORS_ORIGINS", "http://localhost:3010,http://127.0.0.1:3010").split(",") if o.strip()]
ALLOWED_HOSTS = ["localhost", "127.0.0.1"] + [h.strip() for h in get("ALLOWED_HOSTS").split(",") if h.strip()]
SESSION_COOKIE = get("SESSION_COOKIE_NAME", "hh_session")
COOKIE_SECURE = env_bool("COOKIE_SECURE", False)
SESSION_HOURS = env_int("SESSION_HOURS", 12)
REMEMBER_DAYS = env_int("REMEMBER_DAYS", 30)
RESET_TOKEN_MINUTES = env_int("RESET_TOKEN_MINUTES", 30)
AI_ENABLED = env_bool("AI_ENABLED", True)
AI_TIMEOUT_SECONDS = float(get("AI_TIMEOUT_SECONDS", "8") or 8)
EVENT_CHANCE = float(get("EVENT_CHANCE", "0.18") or 0.18)
MAIL_TO_CONSOLE = env_bool("MAIL_TO_CONSOLE", False)   # developers only: print reset mails instead of sending


# ------------------------------------------------------------------ settings that the pop-up can change

def app_url() -> str:
    return get("APP_URL", "http://localhost:3010").rstrip("/")


def openai_settings():
    """None when the AI is not configured — callers fall back to scripted lines."""
    key, model = get("OPENAI_API_KEY"), get("OPENAI_MODEL", "gpt-4o-mini")
    if not AI_ENABLED or not key:
        return None
    return {"api_key": key, "model": model}


def smtp_settings() -> dict | None:
    """None when e-mail is not configured (password reset is then off)."""
    host, user = get("SMTP_HOST"), get("SMTP_USER")
    if not host:
        return None
    return {
        "host": host,
        "port": env_int("SMTP_PORT", 587),
        "user": user,
        "password": get("SMTP_PASSWORD"),
        "from": get("SMTP_FROM", user or "no-reply@localhost"),
        "starttls": env_bool("SMTP_STARTTLS", True),
        "ssl": env_bool("SMTP_SSL", False),
    }


def prices():
    """Dollars per MILLION tokens, used only by the cost report. None when not set."""
    try:
        return {"input": float(get("OPENAI_PRICE_INPUT_PER_M")), "output": float(get("OPENAI_PRICE_OUTPUT_PER_M"))}
    except ValueError:
        return None


def clean_text(text: str):
    no_ctrl = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text or "")
    return re.sub(r"\s+", " ", no_ctrl).strip()
