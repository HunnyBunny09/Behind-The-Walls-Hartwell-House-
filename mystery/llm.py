"""Thin, optional wrapper around the chat model.

Any failure (no key, package missing, timeout, rate limit) raises AIUnavailable
so callers can fall back to scripted dialogue. The game never depends on it.
"""
import logging
import time
from functools import lru_cache

from mystery import settings
from mystery.meter import meter

log = logging.getLogger("hartwell.ai")


class AIUnavailable(RuntimeError):
    pass


# Kept for backwards compatibility with the original module.
BadReply = AIUnavailable


@lru_cache
def get_llm():
    options = settings.openai_settings()
    if not options:
        raise AIUnavailable("AI disabled or OPENAI_API_KEY not set")
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as exc:  # pragma: no cover - depends on installation
        raise AIUnavailable("langchain-openai is not installed") from exc
    return ChatOpenAI(
        model=options["model"],
        api_key=options["api_key"],
        temperature=1,
        timeout=settings.AI_TIMEOUT_SECONDS,
        max_retries=0,
        max_tokens=120,
    )


def ask(system: str, user: str) -> str:
    """One model call. Time and tokens are recorded in mystery.meter."""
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
        log.warning("AI call failed: %s", exc)
        raise AIUnavailable(str(exc)) from exc
    usage = getattr(msg, "usage_metadata", None) or {}
    meter.record(time.perf_counter() - started, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)))
    content = msg.content if isinstance(msg.content, str) else str(msg.content)
    return content.strip()
