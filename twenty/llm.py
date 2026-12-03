"""Thin, optional wrapper around the chat model (AI OWNS VOICE only).

Any failure (no key, package missing, timeout, rejected key) raises
AIUnavailable so callers fall back to scripted dialogue; the game never
depends on the model. When OpenAI rejects the key itself (revoked, no credit,
unknown model), `problem()` returns a player-friendly message and the page
re-opens the settings pop-up.
"""
import logging
import threading
import time
from functools import lru_cache

from twenty import settings
from twenty.meter import meter

log = logging.getLogger("hartwell.ai")


class AIUnavailable(RuntimeError):
    pass


BadReply = AIUnavailable  # name kept from the original module

_problem_lock = threading.Lock()
_problem: str | None = None


def make_llm(api_key: str, model: str):
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:  # pragma: no cover - depends on installation
        raise AIUnavailable("langchain-openai is not installed") from exc
    return ChatOpenAI(
        model=model,
        api_key=api_key,
        temperature=1,
        timeout=settings.AI_TIMEOUT_SECONDS,
        max_retries=0,
        max_tokens=120,
    )


@lru_cache
def get_llm():
    options = settings.openai_settings()
    if not options:
        raise AIUnavailable("AI disabled or OPENAI_API_KEY not set")
    return make_llm(options["api_key"], options["model"])


def reset() -> None:
    """Forget the cached client and any key problem (called after Settings are saved)."""
    global _problem
    if hasattr(get_llm, "cache_clear"):
        get_llm.cache_clear()
    with _problem_lock:
        _problem = None


def problem() -> str | None:
    with _problem_lock:
        return _problem


def explain(exc: Exception) -> tuple[str, bool]:
    """(message for the player, is it a problem with the key/account?)"""
    status = getattr(exc, "status_code", None) or getattr(getattr(exc, "response", None), "status_code", None)
    text = str(exc).lower()
    if status == 401 or "invalid_api_key" in text or "incorrect api key" in text:
        return "OpenAI rejected this API key. Check it, or create a new one.", True
    if "insufficient_quota" in text or "billing" in text:
        return "This OpenAI key has no credit left. Add credit or use another key.", True
    if status == 403:
        return "This OpenAI key is not allowed to use this model.", True
    if status == 404 or "model_not_found" in text or "does not exist" in text:
        return "That model name was not found for this key. Check the model under Advanced.", True
    if status == 429:
        return "OpenAI is rate-limiting this key. Wait a moment and try again.", False
    if "timeout" in text or "timed out" in text:
        return "OpenAI did not answer in time. Check your internet connection.", False
    return "Could not reach OpenAI. Check your internet connection.", False


def ask(system: str, user: str) -> str:
    """One model call. Time and tokens are recorded in twenty.meter."""
    global _problem
    try:
        llm = get_llm()
    except AIUnavailable:
        meter.fail()
        raise
    started = time.perf_counter()
    try:
        # Plain (role, text) tuples are accepted by every LangChain chat model.
        msg = llm.invoke([("system", system), ("human", user)])
    except Exception as exc:  # network errors, timeouts, invalid key, quota...
        meter.fail()
        message, key_problem = explain(exc)
        if key_problem:
            with _problem_lock:
                _problem = message
        log.warning("AI call failed: %s", type(exc).__name__)   # never log the key or the request
        raise AIUnavailable(message) from exc
    with _problem_lock:
        _problem = None
    usage = getattr(msg, "usage_metadata", None) or {}
    meter.record(time.perf_counter() - started, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)))
    content = msg.content if isinstance(msg.content, str) else str(msg.content)
    return content.strip()


def test_key(api_key: str, model: str) -> tuple[bool, str]:
    """One tiny request with the given key. Used by the first-run pop-up."""
    try:
        reply = make_llm(api_key, model).invoke([("human", "Reply with the single word OK.")])
    except AIUnavailable as exc:
        return False, str(exc)
    except Exception as exc:
        return False, explain(exc)[0]
    return True, f"The key works. {model} answered: {str(reply.content).strip()[:40] or '(empty reply)'}"
