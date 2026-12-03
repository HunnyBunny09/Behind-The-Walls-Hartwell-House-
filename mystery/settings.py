"""Runtime configuration for the Hartwell House API.

Every value is read from environment variables (loaded from mystery/.env).
Only SESSION_SECRET-style values are security relevant; nothing here is
required for the game to run locally — the AI and SMTP are optional.
"""
import logging
import os
import re
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "WARNING").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def env_int(name: str, default: int) -> int:
    try:
        return int(env(name, str(default)))
    except ValueError:
        return default


def env_bool(name: str, default: bool) -> bool:
    raw = env(name, "1" if default else "0").lower()
    return raw in ("1", "true", "yes", "on")


# ---------- Database ----------
DATABASE_PATH = env("DATABASE_PATH", str(ROOT / "data" / "hartwell.sqlite3"))

# ---------- Web / sessions ----------
APP_URL = env("APP_URL", "http://localhost:3000").rstrip("/")
CORS_ORIGINS = [o.strip() for o in env("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()]
SESSION_COOKIE = env("SESSION_COOKIE_NAME", "hh_session")
COOKIE_SECURE = env_bool("COOKIE_SECURE", False)  # set to 1 behind HTTPS
SESSION_HOURS = env_int("SESSION_HOURS", 12)
REMEMBER_DAYS = env_int("REMEMBER_DAYS", 30)
RESET_TOKEN_MINUTES = env_int("RESET_TOKEN_MINUTES", 30)

# ---------- E-mail (optional: without SMTP_HOST the reset link is logged) ----------
SMTP_HOST = env("SMTP_HOST")
SMTP_PORT = env_int("SMTP_PORT", 587)
SMTP_USER = env("SMTP_USER")
SMTP_PASSWORD = env("SMTP_PASSWORD")
SMTP_FROM = env("SMTP_FROM", "Hartwell House <no-reply@hartwell.house>")
SMTP_STARTTLS = env_bool("SMTP_STARTTLS", True)
SMTP_SSL = env_bool("SMTP_SSL", False)

# ---------- AI voice (optional) ----------
AI_ENABLED = env_bool("AI_ENABLED", True)
AI_TIMEOUT_SECONDS = float(env("AI_TIMEOUT_SECONDS", "6") or 6)

# ---------- Gameplay tuning ----------
EVENT_CHANCE = float(env("EVENT_CHANCE", "0.18") or 0.18)


def openai_settings():
    """Returns None when the AI is not configured — callers fall back to scripted lines."""
    key, model = env("OPENAI_API_KEY"), env("OPENAI_MODEL", "gpt-4o-mini")
    if not AI_ENABLED or not key:
        return None
    return {"api_key": key, "model": model}


def prices():
    """Dollars per MILLION tokens, used only by the cost report. None when not set."""
    try:
        return {"input": float(env("OPENAI_PRICE_INPUT_PER_M")), "output": float(env("OPENAI_PRICE_OUTPUT_PER_M"))}
    except ValueError:
        return None


def clean_text(text: str):
    no_ctrl = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text or "")
    return re.sub(r"\s+", " ", no_ctrl).strip()
