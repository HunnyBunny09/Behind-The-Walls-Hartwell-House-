"""Thin, optional wrapper around the chat model.

Any failure (no key, package missing, timeout, rate limit) raises AIUnavailable
so callers can fall back to scripted dialogue. The game never depends on it.
"""
import logging
from functools import lru_cache

from mystery import settings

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
        temperature=0.9,
        timeout=settings.AI_TIMEOUT_SECONDS,
        max_retries=0,
        max_tokens=120,
    )


def ask(system: str, user: str) -> str:
    try:
        from langchain_core.messages import HumanMessage, SystemMessage

        msg = get_llm().invoke([SystemMessage(system), HumanMessage(user)])
    except AIUnavailable:
        raise
    except Exception as exc:  # network errors, timeouts, quota...
        log.warning("AI call failed: %s", exc)
        raise AIUnavailable(str(exc)) from exc
    content = msg.content if isinstance(msg.content, str) else str(msg.content)
    return content.strip()
