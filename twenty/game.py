"""The authoritative game engine (CODE OWNS FATE).

Every action:
  1. loads the game *owned by the logged-in player* (anyone else gets 404),
  2. runs inside one BEGIN IMMEDIATE transaction,
  3. applies the server clock to candle timers,
  4. validates the move against persisted state, and
  5. persists every consequence before returning a fresh view.

Nothing the browser sends is trusted except the player's choice of action.
AI calls (dialogue only) are made OUTSIDE transactions so a slow model never
blocks the database, and their result can never change a mechanic.
"""
import math
import secrets
import sqlite3
import uuid
from datetime import timedelta

from twenty import content, db, llm, rules, settings, voice
from twenty.errors import AppError, Conflict, NotFound

rng = secrets.SystemRandom()  # tests may replace this
USE_AI = True                 # tests switch this off

OPEN_STATUSES = ("active", "paused")
FINISHED_STATUSES = ("won", "lost")


# =====================================================================
# small helpers
# =====================================================================

def _owned_game(conn: sqlite3.Connection, public_id: str, player_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM games WHERE public_id = ? AND player_id = ?", (public_id, player_id)).fetchone()
    if not row:
        raise NotFound("No such game in this house.")
    return row


def _reload(conn, game_id: int) -> sqlite3.Row:
    return conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()


def _room(conn, game_id: int, room_id: str) -> sqlite3.Row:
    return conn.execute("SELECT * FROM room_progress WHERE game_id = ? AND room_id = ?", (game_id, room_id)).fetchone()


def _rooms(conn, game_id: int) -> dict[str, sqlite3.Row]:
    return {r["room_id"]: r for r in conn.execute("SELECT * FROM room_progress WHERE game_id = ?", (game_id,))}


def _log(conn, game_id: int, room_id: str | None, who: str, text: str, answer: str | None = None) -> None:
    conn.execute(
        "INSERT INTO game_log (game_id, room_id, who, text, answer, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (game_id, room_id, who, text, answer, db.iso()),
    )


def _touch(conn, game_id: int) -> None:
    conn.execute("UPDATE games SET updated_at = ? WHERE id = ?", (db.iso(), game_id))


def _add_score(conn, game_id: int, room_id: str | None, reason: str, points: int) -> int:
    """The ONLY place the score changes. Total never drops below 0."""
    total = conn.execute("SELECT total_score FROM games WHERE id = ?", (game_id,)).fetchone()[0]
    applied = max(points, -total)
    if applied == 0:
        return 0
    conn.execute("UPDATE games SET total_score = total_score + ? WHERE id = ?", (applied, game_id))
    conn.execute(
        "INSERT INTO score_events (game_id, room_id, reason, points, created_at) VALUES (?, ?, ?, ?, ?)",
        (game_id, room_id, reason, applied, db.iso()),
    )
    if room_id:
        conn.execute("UPDATE room_progress SET room_score = room_score + ? WHERE game_id = ? AND room_id = ?", (applied, game_id, room_id))
    return applied


def _change_sanity(conn, game_id: int, delta: int) -> int:
    """The ONLY place sanity changes. Clamped to 0..20."""
    if delta:
        conn.execute(
            "UPDATE games SET current_sanity = MAX(0, MIN(20, current_sanity + ?)) WHERE id = ?", (delta, game_id)
        )
    return conn.execute("SELECT current_sanity FROM games WHERE id = ?", (game_id,)).fetchone()[0]


def _active_seconds(game: sqlite3.Row) -> int:
    extra = 0
    since = db.parse(game["active_since"])
    if game["status"] == "active" and since:
        extra = max(0, int((db.now() - since).total_seconds()))
    return game["duration_seconds"] + extra


def _finish(conn, game: sqlite3.Row, status: str, lost_reason: str | None = None) -> None:
    game = _reload(conn, game["id"])
    if game["status"] in FINISHED_STATUSES:
        return
    if status == "won":
        hints = game["hint_used"]
        if game["current_sanity"] <= 4:
            ending = "cracked"
        elif hints > 0:
            ending = "agreement"
        else:
            ending = "front_door"
    else:
        ending = "impatient" if lost_reason == "timer" else "long_stay"
    player = conn.execute("SELECT username, game_id FROM players WHERE id = ?", (game["player_id"],)).fetchone()
    words = voice.final_words(ending, player["username"], player["game_id"], "", use_ai=False)
    conn.execute(
        """UPDATE games SET status = ?, ending = ?, lost_reason = ?, final_words = ?, finished_at = ?,
               duration_seconds = ?, active_since = NULL, pending_event = NULL, updated_at = ? WHERE id = ?""",
        (status, ending, lost_reason, words, db.iso(), _active_seconds(game), db.iso(), game["id"]),
    )
    conn.execute(
        "UPDATE room_progress SET sanity_at_exit = ? WHERE game_id = ? AND room_id = ? AND sanity_at_exit IS NULL",
        (game["current_sanity"], game["id"], game["current_room"]),
    )
    _log(conn, game["id"], game["current_room"], "host", words)


def _check_dead(conn, game_id: int, reason: str = "sanity") -> bool:
    game = _reload(conn, game_id)
    if game["status"] == "active" and game["current_sanity"] <= 0:
        _log(conn, game_id, game["current_room"], "system", "Your mind gives way. The house closes around you like a hand.")
        _finish(conn, game, "lost", reason)
        return True
    return False


def _tick(conn, game: sqlite3.Row) -> sqlite3.Row:
    """Apply the server clock to candle timers. Paused or finished games are frozen."""
    if game["status"] != "active":
        return game
    now = db.now()
    for rp in conn.execute(
        "SELECT * FROM room_progress WHERE game_id = ? AND status = 'active' AND timer_deadline IS NOT NULL",
        (game["id"],),
    ).fetchall():
        if not rp["timer_expired"] and now >= db.parse(rp["timer_deadline"]):
            forced = db.parse(rp["timer_deadline"]) + timedelta(seconds=rules.FORCED_GUESS_SECONDS)
            conn.execute(
                "UPDATE room_progress SET timer_expired = 1, forced_deadline = ? WHERE id = ?", (db.iso(forced), rp["id"])
            )
            _change_sanity(conn, game["id"], content.SANITY["timer_expired"])
            _log(conn, game["id"], rp["room_id"], "host",
                 "The candle is out, dear. No more questions. One guess — before your heart stops counting. (−3 sanity)")
            if _check_dead(conn, game["id"], "timer"):
                return _reload(conn, game["id"])
            rp = _room(conn, game["id"], rp["room_id"])
        if rp["timer_expired"] and rp["forced_deadline"] and now >= db.parse(rp["forced_deadline"]):
            _log(conn, game["id"], rp["room_id"], "host", "Too slow. You were always going to be too slow.")
            _finish(conn, _reload(conn, game["id"]), "lost", "timer")
            break
    return _reload(conn, game["id"])


def _require_playing(conn, game: sqlite3.Row, allow_pending_event: bool = False) -> None:
    if game["status"] == "paused":
        raise AppError("The game is paused. Resume it first.", 409, code="paused")
    if game["status"] != "active":
        raise AppError("This game is over.", 409, code="game_over")
    if game["pending_event"] and not allow_pending_event:
        raise AppError("Something in the house demands your attention first.", 409, code="pending_event")


def _forced(rp: sqlite3.Row) -> bool:
    return rp["questions_used"] >= rules.MAX_QUESTIONS or bool(rp["timer_expired"])


def _trigger_event(conn, game: sqlite3.Row, event_id: str) -> bool:
    if game["pending_event"]:
        return False
    if conn.execute("SELECT 1 FROM game_events WHERE game_id = ? AND event_id = ?", (game["id"], event_id)).fetchone():
        return False
    conn.execute(
        "INSERT INTO game_events (game_id, room_id, event_id, created_at) VALUES (?, ?, ?, ?)",
        (game["id"], game["current_room"], event_id, db.iso()),
    )
    conn.execute("UPDATE games SET pending_event = ? WHERE id = ?", (event_id, game["id"]))
    _log(conn, game["id"], game["current_room"], "system", f"The house stirs — {content.EVENTS[event_id]['title']}.")
    return True


def _maybe_random_event(conn, game: sqlite3.Row, questions_used: int) -> None:
    if not (3 <= questions_used <= 17) or game["pending_event"]:
        return
    seen = {r[0] for r in conn.execute("SELECT event_id FROM game_events WHERE game_id = ?", (game["id"],))}
    eligible = [
        eid for eid, ev in content.EVENTS.items()
        if ev["random"] and eid not in seen and (ev["rooms"] is None or game["current_room"] in ev["rooms"])
    ]
    if eligible and rng.random() < settings.EVENT_CHANCE:
        _trigger_event(conn, game, rng.choice(eligible))


def _after_question_counted(conn, game: sqlite3.Row, rp: sqlite3.Row) -> None:
    used = rp["questions_used"]
    if used == rules.HINT_AFTER and rp["hint_state"] is None:
        _log(conn, game["id"], rp["room_id"], "host",
             "Ten questions, dear... I could whisper something in your ear. Every favour has a price.")
    if used >= rules.TIMER_AFTER and rp["timer_deadline"] is None:
        deadline = db.now() + timedelta(seconds=rules.TIMER_SECONDS)
        conn.execute("UPDATE room_progress SET timer_deadline = ? WHERE id = ?", (db.iso(deadline), rp["id"]))
        _log(conn, game["id"], rp["room_id"], "host",
             "I've lit a candle for you. When it burns down, so does your patience — and mine. (3:00)")
    if used >= rules.MAX_QUESTIONS:
        _log(conn, game["id"], rp["room_id"], "host", "That was your twentieth question. Now you guess. Now.")


def _all_completed(conn, game_id: int) -> bool:
    return conn.execute(
        "SELECT COUNT(*) FROM room_progress WHERE game_id = ? AND status = 'completed'", (game_id,)
    ).fetchone()[0] == len(content.ROOM_ORDER)


def _player(conn, player_id: int) -> sqlite3.Row:
    return conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()


def _post_finish_voice(conn, game_id: int) -> None:
    """Replace the scripted final words with a personalised AI line (optional)."""
    if not USE_AI:
        return
    game = _reload(conn, game_id)
    if game["status"] not in FINISHED_STATUSES:
        return
    player = _player(conn, game["player_id"])
    done = conn.execute("SELECT COUNT(*) FROM room_progress WHERE game_id = ? AND status = 'completed'", (game_id,)).fetchone()[0]
    items = [r[0] for r in conn.execute("SELECT item_id FROM inventory WHERE game_id = ?", (game_id,))]
    summary = (
        f"Solved {done} of 8 rooms, asked {game['total_questions']} questions, made {game['wrong_guesses']} wrong guesses, "
        f"accepted {game['hint_used']} whispers, finished with sanity {game['current_sanity']}/20 in the "
        f"{content.ROOMS[game['current_room']]['name']}. Carried: {', '.join(content.ITEMS[i]['name'] for i in items) or 'nothing'}."
    )
    words = voice.final_words(game["ending"], player["username"], player["game_id"], summary, use_ai=True)
    if words != game["final_words"]:
        with db.transaction(conn):
            conn.execute("UPDATE games SET final_words = ? WHERE id = ?", (words, game_id))
            conn.execute(
                "UPDATE game_log SET text = ? WHERE id = (SELECT MAX(id) FROM game_log WHERE game_id = ? AND who = 'host')",
                (words, game_id),
            )


# =====================================================================
# lifecycle
# =====================================================================

def current_game(conn, player: sqlite3.Row) -> dict | None:
    row = conn.execute(
        "SELECT public_id FROM games WHERE player_id = ? AND status IN ('active', 'paused')", (player["id"],)
    ).fetchone()
    return get_view(conn, player, row["public_id"]) if row else None


def create_game(conn, player: sqlite3.Row, abandon_existing: bool = False) -> dict:
    with db.transaction(conn):
        existing = conn.execute(
            "SELECT * FROM games WHERE player_id = ? AND status IN ('active', 'paused')", (player["id"],)
        ).fetchone()
        if existing:
            if not abandon_existing:
                raise Conflict(
                    "You already have an unfinished stay at Hartwell House. Resume it, or abandon it first.",
                    code="unfinished_game",
                )
            _abandon(conn, existing)
        stamp = db.iso()
        cur = conn.execute(
            """INSERT INTO games (public_id, player_id, status, current_room, current_sanity, started_at, updated_at, active_since)
               VALUES (?, ?, 'active', 'foyer', ?, ?, ?, ?)""",
            (uuid.uuid4().hex, player["id"], content.SANITY["start"], stamp, stamp, stamp),
        )
        gid = cur.lastrowid
        for room_id in content.ROOM_ORDER:
            first = room_id == "foyer"
            conn.execute(
                """INSERT INTO room_progress (game_id, room_id, secret_id, status, sanity_at_entry, entered_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (gid, room_id, rng.choice(rules.ROOM_SECRETS[room_id]), "active" if first else "locked",
                 content.SANITY["start"] if first else None, stamp if first else None),
            )
        _log(conn, gid, None, "host",
             f"Do come in, {player['username']}. Or should I say {player['game_id']}? The door has locked behind you — "
             "it does that. Eight rooms, eight little secrets. Find each one, and perhaps you may leave.")
        _log(conn, gid, "foyer", "system", content.ROOMS["foyer"]["description"])
        public_id = conn.execute("SELECT public_id FROM games WHERE id = ?", (gid,)).fetchone()[0]
    return get_view(conn, player, public_id)


def _abandon(conn, game: sqlite3.Row) -> None:
    conn.execute(
        """UPDATE games SET status = 'abandoned', finished_at = ?, duration_seconds = ?, active_since = NULL,
               pending_event = NULL, updated_at = ? WHERE id = ?""",
        (db.iso(), _active_seconds(game), db.iso(), game["id"]),
    )


def abandon_game(conn, player: sqlite3.Row, public_id: str) -> dict:
    with db.transaction(conn):
        game = _owned_game(conn, public_id, player["id"])
        if game["status"] not in OPEN_STATUSES:
            raise AppError("This game is already over.", 409, code="game_over")
        _abandon(conn, game)
    return get_view(conn, player, public_id)


def pause_game(conn, player, public_id: str) -> dict:
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        if game["status"] == "active":
            conn.execute(
                "UPDATE games SET status = 'paused', paused_at = ?, duration_seconds = ?, active_since = NULL, updated_at = ? WHERE id = ?",
                (db.iso(), _active_seconds(game), db.iso(), game["id"]),
            )
        elif game["status"] != "paused":
            raise AppError("This game is over.", 409, code="game_over")
    return get_view(conn, player, public_id)


def resume_game(conn, player, public_id: str) -> dict:
    with db.transaction(conn):
        game = _owned_game(conn, public_id, player["id"])
        if game["status"] == "paused":
            paused_for = db.now() - (db.parse(game["paused_at"]) or db.now())
            # Freeze candle timers during the pause by shifting their deadlines.
            for rp in conn.execute("SELECT * FROM room_progress WHERE game_id = ? AND status = 'active'", (game["id"],)).fetchall():
                for col in ("timer_deadline", "forced_deadline"):
                    if rp[col]:
                        conn.execute(f"UPDATE room_progress SET {col} = ? WHERE id = ?",
                                     (db.iso(db.parse(rp[col]) + paused_for), rp["id"]))
            conn.execute(
                "UPDATE games SET status = 'active', paused_at = NULL, active_since = ?, updated_at = ? WHERE id = ?",
                (db.iso(), db.iso(), game["id"]),
            )
        elif game["status"] != "active":
            raise AppError("This game is over.", 409, code="game_over")
    return get_view(conn, player, public_id)


def pause_open_game_for(conn, player_id: int) -> None:
    """Called on logout so the candle does not burn while the player is away."""
    row = conn.execute("SELECT public_id FROM games WHERE player_id = ? AND status = 'active'", (player_id,)).fetchone()
    if row:
        pause_game(conn, _player(conn, player_id), row["public_id"])


# =====================================================================
# actions
# =====================================================================

def enter_room(conn, player, public_id: str, room_id: str) -> dict:
    if room_id not in content.ROOMS:
        raise NotFound("There is no such room.")
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game)
        target = _room(conn, game["id"], room_id)
        if target["status"] == "locked":
            raise AppError("That door is locked. Solve the rooms that lead to it first.", 403, code="room_locked")
        here = _room(conn, game["id"], game["current_room"])
        if room_id != game["current_room"] and here["status"] == "active":
            if here["timer_deadline"]:
                raise AppError("The door will not open while the candle burns. Finish this room first.", 409, code="timer_running")
            if _forced(here):
                raise AppError("You have no questions left here. Make your final guess first.", 409, code="must_guess")
        result = {"type": "enter", "room": room_id, "first_visit": False, "sanity_delta": 0}
        if room_id != game["current_room"]:
            if here["status"] != "completed":
                conn.execute("UPDATE room_progress SET sanity_at_exit = ? WHERE id = ?", (game["current_sanity"], here["id"]))
            conn.execute("UPDATE games SET current_room = ? WHERE id = ?", (room_id, game["id"]))
            if target["status"] == "unlocked":
                toll = content.SANITY["new_room_toll"]
                sanity = _change_sanity(conn, game["id"], toll)
                conn.execute(
                    "UPDATE room_progress SET status = 'active', sanity_at_entry = ?, entered_at = ? WHERE id = ?",
                    (sanity, db.iso(), target["id"]),
                )
                result.update(first_visit=True, sanity_delta=toll)
                _log(conn, game["id"], room_id, "system",
                     f"{content.ROOMS[room_id]['description']} (The house tastes you: {toll} sanity)")
                _check_dead(conn, game["id"])
            else:
                _log(conn, game["id"], room_id, "system", content.ROOMS[room_id]["atmosphere"])
        _touch(conn, game["id"])
    return get_view(conn, player, public_id, result)


def ask(conn, player, public_id: str, question: str) -> dict:
    try:
        question = rules.clean_line(question)
    except rules.BadMove as exc:
        raise AppError(str(exc), fields={"question": str(exc)})
    if rules.names_an_object(question):
        raise AppError("That sounds like a guess, dear. Name it with your final guess instead — that question was not counted.",
                       code="names_object")

    # Pre-compute the deterministic answer and the AI voice OUTSIDE the transaction.
    game = _owned_game(conn, public_id, player["id"])
    rp = _room(conn, game["id"], game["current_room"])
    answer = rules.answer_question(rp["secret_id"], question)
    dialogue = voice.answer_line(
        question, answer.answer, game["current_sanity"], player["username"], player["game_id"],
        content.ROOMS[game["current_room"]]["name"], use_ai=USE_AI,
    )

    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game)
        rp = _room(conn, game["id"], game["current_room"])
        if rp["status"] != "active":
            raise AppError("You have already solved this room.", 409, code="room_completed")
        if _forced(rp):
            raise AppError("No more questions. You must make your final guess.", 409, code="must_guess")
        # Recompute against the locked row (the secret never changes, but never trust stale reads).
        answer = rules.answer_question(rp["secret_id"], question)
        conn.execute(
            "INSERT INTO question_history (game_id, room_id, kind, question, answer, counted, dialogue, created_at) VALUES (?, ?, 'question', ?, ?, ?, ?, ?)",
            (game["id"], rp["room_id"], question, answer.answer, int(answer.counted), dialogue, db.iso()),
        )
        _log(conn, game["id"], rp["room_id"], "you", question)
        _log(conn, game["id"], rp["room_id"], "host", dialogue, answer.answer)
        if answer.counted:
            conn.execute("UPDATE room_progress SET questions_used = questions_used + 1 WHERE id = ?", (rp["id"],))
            conn.execute("UPDATE games SET total_questions = total_questions + 1 WHERE id = ?", (game["id"],))
            rp = _room(conn, game["id"], rp["room_id"])
            _after_question_counted(conn, game, rp)
            _maybe_random_event(conn, _reload(conn, game["id"]), rp["questions_used"])
        _touch(conn, game["id"])
    return get_view(conn, player, public_id, {"type": "answer", "answer": answer.answer, "counted": answer.counted, "dialogue": dialogue})


def guess(conn, player, public_id: str, text: str) -> dict:
    try:
        text = rules.clean_line(text)
    except rules.BadMove as exc:
        raise AppError(str(exc), fields={"guess": str(exc)})
    result: dict = {"type": "guess"}
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game)
        rp = _room(conn, game["id"], game["current_room"])
        if rp["status"] != "active":
            raise AppError("You have already solved this room.", 409, code="room_completed")
        forced = _forced(rp)
        correct = rules.is_correct(rp["secret_id"], text)
        line = voice.guess_line(correct, game["current_sanity"], player["username"], player["game_id"])
        conn.execute(
            "INSERT INTO question_history (game_id, room_id, kind, question, answer, counted, dialogue, created_at) VALUES (?, ?, 'guess', ?, ?, 1, ?, ?)",
            (game["id"], rp["room_id"], text, "CORRECT" if correct else "WRONG", line, db.iso()),
        )
        _log(conn, game["id"], rp["room_id"], "you", f"Is it {text}?")

        if correct:
            claimed = conn.execute(
                "UPDATE room_progress SET status = 'completed', completed_at = ?, sanity_at_exit = ? WHERE id = ? AND status = 'active'",
                (db.iso(), game["current_sanity"], rp["id"]),
            ).rowcount
            if claimed != 1:  # a concurrent request already completed it
                raise AppError("You have already solved this room.", 409, code="room_completed")
            breakdown = [
                ("Identified the hidden object", content.SCORE["identify"]),
                ("Questions left unused", (rules.MAX_QUESTIONS - rp["questions_used"]) // 2 * content.SCORE["efficiency_per_2"]),
            ]
            if rp["hint_state"] != "accepted":
                breakdown.append(("No whisper taken", content.SCORE["no_hint"]))
            if rp["wrong_guesses"] == 0:
                breakdown.append(("First guess correct", content.SCORE["first_try"]))
            gained = sum(_add_score(conn, game["id"], rp["room_id"], reason, pts) for reason, pts in breakdown if pts)
            unlocked = []
            for nxt in content.UNLOCKS[rp["room_id"]]:
                if conn.execute(
                    "UPDATE room_progress SET status = 'unlocked' WHERE game_id = ? AND room_id = ? AND status = 'locked'",
                    (game["id"], nxt),
                ).rowcount:
                    unlocked.append(nxt)
            secret = rules.BY_ID[rp["secret_id"]]
            _log(conn, game["id"], rp["room_id"], "host", line, "CORRECT")
            _log(conn, game["id"], rp["room_id"], "system",
                 f"It was the {secret['name']}. +{gained} points."
                 + (f" Unlocked: {', '.join(content.ROOMS[r]['name'] for r in unlocked)}." if unlocked else ""))
            if _all_completed(conn, game["id"]):
                _log(conn, game["id"], None, "host",
                     "Every room has given up its secret. The front door is... listening. Go to it, if you dare.")
            result.update(correct=True, secret=secret["name"], points=gained,
                          breakdown=[{"reason": r, "points": p} for r, p in breakdown if p],
                          unlocked=unlocked, lodger=rules.lodger_for(secret["id"]))
        else:
            if rp["questions_used"] < rules.MAX_QUESTIONS:
                conn.execute("UPDATE room_progress SET questions_used = questions_used + 1 WHERE id = ?", (rp["id"],))
                conn.execute("UPDATE games SET total_questions = total_questions + 1 WHERE id = ?", (game["id"],))
            conn.execute("UPDATE room_progress SET wrong_guesses = wrong_guesses + 1 WHERE id = ?", (rp["id"],))
            conn.execute("UPDATE games SET wrong_guesses = wrong_guesses + 1 WHERE id = ?", (game["id"],))
            _change_sanity(conn, game["id"], content.SANITY["wrong_guess"])
            lost_points = _add_score(conn, game["id"], rp["room_id"], "Wrong guess", content.SCORE["wrong_guess"])
            _log(conn, game["id"], rp["room_id"], "host", f"{line} ({content.SANITY['wrong_guess']} sanity, {lost_points} points)", "WRONG")
            result.update(correct=False, sanity_delta=content.SANITY["wrong_guess"], points=lost_points)
            if forced:
                reason = "timer" if rp["timer_expired"] else "questions"
                _finish(conn, _reload(conn, game["id"]), "lost", reason)
            elif not _check_dead(conn, game["id"]):
                rp = _room(conn, game["id"], rp["room_id"])
                _after_question_counted(conn, game, rp)
        _touch(conn, game["id"])
    _post_finish_voice(conn, game["id"])
    return get_view(conn, player, public_id, result)


def hint(conn, player, public_id: str, accept: bool) -> dict:
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game)
        rp = _room(conn, game["id"], game["current_room"])
        if rp["status"] != "active":
            raise AppError("This room is already solved.", 409, code="room_completed")
        if rp["questions_used"] < rules.HINT_AFTER:
            raise AppError(f"The Landlady only whispers after {rules.HINT_AFTER} questions.", 409, code="hint_not_ready")
        if rp["hint_state"] is not None:
            raise AppError("You have already answered her whisper in this room.", 409, code="hint_used")
        if accept:
            conn.execute("UPDATE room_progress SET hint_state = 'accepted' WHERE id = ?", (rp["id"],))
            conn.execute("UPDATE games SET hint_used = hint_used + 1 WHERE id = ?", (game["id"],))
            text = rules.BY_ID[rp["secret_id"]]["hint"]
            _log(conn, game["id"], rp["room_id"], "host", f"*leans close* {text}")
            result = {"type": "hint", "accepted": True, "text": text}
        else:
            conn.execute("UPDATE room_progress SET hint_state = 'declined' WHERE id = ?", (rp["id"],))
            pts = _add_score(conn, game["id"], rp["room_id"], "Refused the whisper", content.SCORE["refuse_whisper"])
            _log(conn, game["id"], rp["room_id"], "host", f"Stubborn little guest. Keep your pride, then. (+{pts} points)")
            result = {"type": "hint", "accepted": False, "points": pts}
        _touch(conn, game["id"])
    return get_view(conn, player, public_id, result)


def inspect(conn, player, public_id: str, object_id: str) -> dict:
    found = content.INSPECTABLE_BY_ID.get(object_id)
    if not found:
        raise NotFound("There is nothing like that here.")
    room_id, obj = found
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game)
        if game["current_room"] != room_id:
            raise AppError("That is not in this room.", 409, code="wrong_room")
        rp = _room(conn, game["id"], room_id)
        if conn.execute("SELECT 1 FROM discoveries WHERE game_id = ? AND discovery_id = ?", (game["id"], object_id)).fetchone():
            raise AppError("You have already searched that.", 409, code="already_inspected")
        result = {"type": "inspect", "object": object_id, "label": obj["label"], "sound": obj["sound"],
                  "text": obj["text"], "clue": None, "item": None, "sanity_delta": 0, "points": 0, "locked": False}
        if obj.get("requires") and not conn.execute(
            "SELECT 1 FROM inventory WHERE game_id = ? AND item_id = ?", (game["id"], obj["requires"])
        ).fetchone():
            result.update(locked=True, text=obj["locked_text"])
            _log(conn, game["id"], room_id, "system", obj["locked_text"])
        else:
            _apply_inspection(conn, game, rp, room_id, object_id, obj, result)
        _touch(conn, game["id"])
    _post_finish_voice(conn, game["id"])
    return get_view(conn, player, public_id, result)


def _apply_inspection(conn, game, rp, room_id, object_id, obj, result) -> None:
    conn.execute("UPDATE games SET inspections_used = inspections_used + 1 WHERE id = ?", (game["id"],))
    clue = None
    if obj.get("gives") == "clue" and rp["status"] == "active":
        clues = rules.BY_ID[rp["secret_id"]]["clues"]
        if rp["clues_found"] < len(clues):
            clue = clues[rp["clues_found"]]
            conn.execute("UPDATE room_progress SET clues_found = clues_found + 1 WHERE id = ?", (rp["id"],))
    item = obj.get("item")
    if item:
        conn.execute(
            "INSERT OR IGNORE INTO inventory (game_id, item_id, room_id, discovered_at) VALUES (?, ?, ?, ?)",
            (game["id"], item, room_id, db.iso()),
        )
    conn.execute(
        "INSERT INTO discoveries (game_id, room_id, discovery_id, text, clue, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (game["id"], room_id, object_id, obj["text"], clue, db.iso()),
    )
    if clue or item:
        result["points"] = _add_score(conn, game["id"], room_id, f"Discovery: {obj['label']}", content.SCORE["discovery"])
    delta = obj.get("sanity", 0)
    if delta:
        _change_sanity(conn, game["id"], delta)
    result.update(clue=clue, item=item and {"id": item, **content.ITEMS[item]}, sanity_delta=delta)
    log_text = obj["text"]
    if clue:
        log_text += f" Clue: {clue}"
    if item:
        log_text += f" [Found: {content.ITEMS[item]['name']}]"
    if delta:
        log_text += f" ({'+' if delta > 0 else ''}{delta} sanity)"
    _log(conn, game["id"], room_id, "system", log_text)
    if not _check_dead(conn, game["id"]) and obj.get("event"):
        _trigger_event(conn, _reload(conn, game["id"]), obj["event"])


def resolve_event(conn, player, public_id: str, choice_id: str) -> dict:
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game, allow_pending_event=True)
        event_id = game["pending_event"]
        if not event_id:
            raise AppError("Nothing is waiting for you. Yet.", 409, code="no_event")
        event = content.EVENTS[event_id]
        choice = next((c for c in event["choices"] if c["id"] == choice_id), None)
        if not choice:
            raise AppError("That is not one of the choices.", fields={"choice_id": "Invalid choice."})
        claimed = conn.execute(
            "UPDATE game_events SET choice_id = ?, resolved_at = ? WHERE game_id = ? AND event_id = ? AND choice_id IS NULL",
            (choice_id, db.iso(), game["id"], event_id),
        ).rowcount
        if claimed != 1:
            raise AppError("You have already made that choice.", 409, code="event_resolved")
        conn.execute("UPDATE games SET pending_event = NULL WHERE id = ?", (game["id"],))
        _change_sanity(conn, game["id"], choice["sanity"])
        pts = _add_score(conn, game["id"], game["current_room"], f"Encounter: {event['title']}", choice["score"]) if choice["score"] else 0
        effects = []
        if choice["sanity"]:
            effects.append(f"{'+' if choice['sanity'] > 0 else ''}{choice['sanity']} sanity")
        if pts:
            effects.append(f"{'+' if pts > 0 else ''}{pts} points")
        _log(conn, game["id"], game["current_room"], "system", choice["result"] + (f" ({', '.join(effects)})" if effects else ""))
        _check_dead(conn, game["id"])
        _touch(conn, game["id"])
    _post_finish_voice(conn, game["id"])
    return get_view(conn, player, public_id, {"type": "event", "event": event_id, "choice": choice_id,
                                               "text": choice["result"], "sanity_delta": choice["sanity"], "points": pts})


def escape(conn, player, public_id: str) -> dict:
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
        _require_playing(conn, game)
        if not _all_completed(conn, game["id"]):
            raise AppError("The front door will not open until every room has given up its secret.", 403, code="not_ready")
        has_lease = bool(conn.execute(
            "SELECT 1 FROM inventory WHERE game_id = ? AND item_id = 'hartwell_lease'", (game["id"],)
        ).fetchone())
        conn.execute("UPDATE games SET current_room = 'foyer' WHERE id = ?", (game["id"],))
        if has_lease:
            _log(conn, game["id"], "foyer", "system",
                 "You tear the Hartwell Lease in half. Every lock in the house lets go at once.")
            _add_score(conn, game["id"], None, "Escaped with the Hartwell Lease", content.SCORE["lease_bonus"])
        else:
            _change_sanity(conn, game["id"], content.SANITY["escape_without_lease"])
            _log(conn, game["id"], "foyer", "system",
                 f"Her hand closes on your coat as you reach the door. You tear free. ({content.SANITY['escape_without_lease']} sanity)")
        if not _check_dead(conn, game["id"]):
            sanity = _reload(conn, game["id"])["current_sanity"]
            _add_score(conn, game["id"], None, "Escaped through the front door", content.SCORE["escape"])
            _add_score(conn, game["id"], None, "Sanity remaining", sanity * content.SCORE["sanity_bonus_per_point"])
            _finish(conn, _reload(conn, game["id"]), "won")
    _post_finish_voice(conn, game["id"])
    return get_view(conn, player, public_id, {"type": "escape", "lease": has_lease})


# =====================================================================
# read models
# =====================================================================

def get_view(conn, player, public_id: str, last: dict | None = None) -> dict:
    with db.transaction(conn):
        game = _tick(conn, _owned_game(conn, public_id, player["id"]))
    rooms = _rooms(conn, game["id"])
    current = rooms[game["current_room"]]
    now = db.now()
    finished = game["status"] in FINISHED_STATUSES or game["status"] == "abandoned"

    inspected = {r["discovery_id"]: r for r in conn.execute("SELECT * FROM discoveries WHERE game_id = ?", (game["id"],))}
    items = conn.execute("SELECT * FROM inventory WHERE game_id = ? ORDER BY discovered_at, id", (game["id"],)).fetchall()
    owned_items = {r["item_id"] for r in items}

    def timer_for(rp):
        if rp["status"] != "active" or not rp["timer_deadline"]:
            return {"active": False, "seconds_left": None, "expired": False, "forced_seconds_left": None}
        ref = db.parse(game["paused_at"]) if game["status"] == "paused" else now
        left = max(0, math.ceil((db.parse(rp["timer_deadline"]) - ref).total_seconds()))
        forced_left = None
        if rp["forced_deadline"]:
            forced_left = max(0, math.ceil((db.parse(rp["forced_deadline"]) - ref).total_seconds()))
        return {"active": not rp["timer_expired"], "seconds_left": left, "expired": bool(rp["timer_expired"]),
                "forced_seconds_left": forced_left}

    history = [
        {"id": r["id"], "kind": r["kind"], "question": r["question"], "answer": r["answer"], "counted": bool(r["counted"]),
         "dialogue": r["dialogue"], "created_at": r["created_at"]}
        for r in conn.execute(
            "SELECT * FROM question_history WHERE game_id = ? AND room_id = ? ORDER BY id", (game["id"], current["room_id"])
        )
    ]
    secret_name = lambda rp: rules.BY_ID[rp["secret_id"]]["name"] if (rp["status"] == "completed" or finished) else None

    room_detail = {
        "id": current["room_id"],
        "name": content.ROOMS[current["room_id"]]["name"],
        "description": content.ROOMS[current["room_id"]]["description"],
        "atmosphere": content.ROOMS[current["room_id"]]["atmosphere"],
        "status": current["status"],
        "questions_used": current["questions_used"],
        "max_questions": rules.MAX_QUESTIONS,
        "questions_left": rules.MAX_QUESTIONS - current["questions_used"],
        "wrong_guesses": current["wrong_guesses"],
        "must_guess": current["status"] == "active" and _forced(current),
        "room_score": current["room_score"],
        "answer": secret_name(current),
        "lodger": rules.lodger_for(current["secret_id"]) if secret_name(current) else None,
        "history": history,
        "timer": timer_for(current),
        "hint": {
            "available": current["status"] == "active" and current["questions_used"] >= rules.HINT_AFTER and current["hint_state"] is None,
            "state": current["hint_state"],
            "text": rules.BY_ID[current["secret_id"]]["hint"] if current["hint_state"] == "accepted" else None,
            "after": rules.HINT_AFTER,
        },
        "clues": [r["clue"] for r in inspected.values() if r["room_id"] == current["room_id"] and r["clue"]],
        "inspectables": [
            {
                "id": o["id"], "label": o["label"], "inspected": o["id"] in inspected,
                "locked": bool(o.get("requires")) and o["requires"] not in owned_items and o["id"] not in inspected,
                "result": inspected[o["id"]]["text"] if o["id"] in inspected else None,
                "cost": o.get("sanity", 0) if o["id"] not in inspected else None,
            }
            for o in content.INSPECTABLES[current["room_id"]]
        ],
    }

    pending = None
    if game["pending_event"]:
        ev = content.EVENTS[game["pending_event"]]
        pending = {"id": game["pending_event"], "title": ev["title"], "description": ev["description"], "sound": ev["sound"],
                   "choices": [{"id": c["id"], "label": c["label"], "subtext": c["subtext"]} for c in ev["choices"]]}

    log_rows = conn.execute(
        "SELECT * FROM (SELECT * FROM game_log WHERE game_id = ? ORDER BY id DESC LIMIT 150) ORDER BY id", (game["id"],)
    ).fetchall()
    sanity = game["current_sanity"]
    completed = [r for r in rooms.values() if r["status"] == "completed"]
    return {
        "id": game["public_id"],
        "status": game["status"],
        "ending": game["ending"],
        "lost_reason": game["lost_reason"],
        "final_words": game["final_words"],
        "player": {"username": player["username"], "game_id": player["game_id"]},
        "sanity": sanity,
        "sanity_tier": "dead" if sanity <= 0 else voice.tier_for(sanity),
        "score": game["total_score"],
        "total_questions": game["total_questions"],
        "hints_used": game["hint_used"],
        "wrong_guesses": game["wrong_guesses"],
        "inspections_used": game["inspections_used"],
        "started_at": game["started_at"],
        "finished_at": game["finished_at"],
        "duration_seconds": _active_seconds(game),
        "current_room": game["current_room"],
        "rooms_completed": len(completed),
        "escape_ready": game["status"] == "active" and len(completed) == len(content.ROOM_ORDER),
        "rooms": [
            {
                "id": rid, "name": content.ROOMS[rid]["name"], "status": rooms[rid]["status"],
                "is_current": rid == game["current_room"], "questions_used": rooms[rid]["questions_used"],
                "room_score": rooms[rid]["room_score"], "answer": secret_name(rooms[rid]),
                "completed_at": rooms[rid]["completed_at"], "unlocks": content.UNLOCKS[rid],
            }
            for rid in content.ROOM_ORDER
        ],
        "room": room_detail,
        "inventory": [
            {"id": r["item_id"], "room": r["room_id"], "room_name": content.ROOMS[r["room_id"]]["name"],
             "discovered_at": r["discovered_at"], **content.ITEMS[r["item_id"]]}
            for r in items
        ],
        "discoveries": [
            {"id": r["discovery_id"], "room": r["room_id"], "text": r["text"], "clue": r["clue"], "created_at": r["created_at"]}
            for r in sorted(inspected.values(), key=lambda x: x["id"])
        ],
        "pending_event": pending,
        "log": [{"id": r["id"], "room": r["room_id"], "who": r["who"], "text": r["text"], "answer": r["answer"],
                 "created_at": r["created_at"]} for r in log_rows],
        "server_time": db.iso(now),
        "ai_problem": llm.problem(),   # e.g. key revoked: the page re-opens Settings
        "last": last,
    }


def history_list(conn, player) -> list[dict]:
    rows = conn.execute(
        """SELECT g.*, (SELECT COUNT(*) FROM room_progress rp WHERE rp.game_id = g.id AND rp.status = 'completed') AS rooms_done
           FROM games g WHERE g.player_id = ? ORDER BY g.id DESC LIMIT 100""",
        (player["id"],),
    ).fetchall()
    return [
        {"id": r["public_id"], "status": r["status"], "ending": r["ending"], "score": r["total_score"],
         "sanity": r["current_sanity"], "questions": r["total_questions"], "hints": r["hint_used"],
         "rooms_completed": r["rooms_done"], "started_at": r["started_at"], "finished_at": r["finished_at"],
         "duration_seconds": _active_seconds(r)}
        for r in rows
    ]


def certificate(conn, player, public_id: str) -> dict:
    game = _owned_game(conn, public_id, player["id"])
    if game["status"] not in FINISHED_STATUSES:
        raise AppError("The certificate is only issued once your stay has ended.", 409, code="not_finished")
    rooms = _rooms(conn, game["id"])
    position = conn.execute(
        "SELECT 1 + COUNT(*) FROM games WHERE status IN ('won', 'lost') AND total_score > ?", (game["total_score"],)
    ).fetchone()[0]
    total_runs = conn.execute("SELECT COUNT(*) FROM games WHERE status IN ('won', 'lost')").fetchone()[0]
    visited = [rid for rid in content.ROOM_ORDER if rooms[rid]["status"] in ("active", "completed")]
    return {
        "id": game["public_id"],
        "username": player["username"],
        "game_id": player["game_id"],
        "status": game["status"],
        "ending": game["ending"],
        "final_words": game["final_words"],
        "score": game["total_score"],
        "questions": game["total_questions"],
        "hints": game["hint_used"],
        "wrong_guesses": game["wrong_guesses"],
        "sanity": game["current_sanity"],
        "duration_seconds": game["duration_seconds"],
        "rooms_visited": [content.ROOMS[r]["name"] for r in visited],
        "rooms_completed": [
            {"name": content.ROOMS[r]["name"], "answer": rules.BY_ID[rooms[r]["secret_id"]]["name"], "score": rooms[r]["room_score"]}
            for r in content.ROOM_ORDER if rooms[r]["status"] == "completed"
        ],
        "items": [content.ITEMS[r[0]]["name"] for r in conn.execute("SELECT item_id FROM inventory WHERE game_id = ?", (game["id"],))],
        "score_breakdown": [
            {"reason": r["reason"], "points": r["points"], "room": r["room_id"]}
            for r in conn.execute("SELECT * FROM score_events WHERE game_id = ? ORDER BY id", (game["id"],))
        ],
        "leaderboard_position": position,
        "total_runs": total_runs,
        "lodger": rules.lodger_for(rooms[game["current_room"]]["secret_id"]) if game["status"] == "lost" else None,
        "finished_at": game["finished_at"],
    }
