"""Retired.

The original LangGraph flow let the language model decide YES/NO answers and
kept games in memory. Both broke the "CODE OWNS FATE" rule, so the game now
runs on mystery/game.py (deterministic engine + SQLite). This module is kept
only so old imports fail loudly instead of silently using the old logic.
"""
raise ImportError("mystery.graph has been replaced by mystery.game")
