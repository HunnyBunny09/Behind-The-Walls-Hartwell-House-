"""Engine tests — cover the required tests that don't need HTTP."""
import threading

import pytest

from twenty import accounts, content, db, game, leaderboard, rules
from twenty.errors import AppError, Conflict, NotFound, Unauthorized

from conftest import make_player


def secret_of(conn, view, room):
    gid = conn.execute("SELECT id FROM games WHERE public_id = ?", (view["id"],)).fetchone()[0]
    sid = conn.execute("SELECT secret_id FROM room_progress WHERE game_id = ? AND room_id = ?", (gid, room)).fetchone()[0]
    return rules.BY_ID[sid]["name"]


def solve(conn, player, view, room):
    if view["current_room"] != room:
        view = game.enter_room(conn, player, view["id"], room)
    return game.guess(conn, player, view["id"], secret_of(conn, view, room))


SOLVE_ORDER = ["foyer", "hallway", "dining_room", "study", "drawing_room", "east_room", "attic", "bedroom"]


# ------------------------------------------------------------------ accounts

def test_register_and_unique_game_ids(conn):
    a = accounts.register(conn, "alice", "a@example.com", "secret123", "secret123")
    b = accounts.register(conn, "bob", "b@example.com", "secret123", "secret123")
    assert a["game_id"] == "SOUL-00001" and b["game_id"] == "SOUL-00002"
    stored = conn.execute("SELECT password_hash FROM players WHERE id = ?", (a["id"],)).fetchone()[0]
    assert "secret123" not in stored and stored.startswith("scrypt$")


def test_duplicate_email_rejected(conn):
    accounts.register(conn, "alice", "a@example.com", "secret123", "secret123")
    with pytest.raises(Conflict):
        accounts.register(conn, "alice2", "A@Example.com", "secret123", "secret123")


def test_validation_messages(conn):
    with pytest.raises(AppError) as exc:
        accounts.register(conn, "x", "bad", "short", "other")
    assert {"username", "email", "password"} <= set(exc.value.fields)


def test_concurrent_registrations_get_distinct_ids(dbfile, clock):
    errors, ids = [], []

    def worker(i):
        c = None
        try:   # the very first connections race to set up the database file too
            c = db.connect(dbfile)
            ids.append(accounts.register(c, f"user{i}", f"u{i}@example.com", "secret123", "secret123")["game_id"])
        except Exception as exc:  # pragma: no cover
            errors.append(exc)
        finally:
            if c:
                c.close()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(15)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors
    assert len(ids) == 15 and len(set(ids)) == 15


def test_login_logout(conn, player):
    with pytest.raises(Unauthorized):
        accounts.authenticate(conn, "alice", "wrongpass1")
    row = accounts.authenticate(conn, "ALICE@example.com", "secret123")
    token, _ = accounts.create_session(conn, row["id"], remember=True)
    assert accounts.player_for_session(conn, token)["id"] == row["id"]
    accounts.destroy_session(conn, token)
    assert accounts.player_for_session(conn, token) is None


def test_password_reset_single_use(conn, player, monkeypatch):
    sent = {}
    monkeypatch.setattr("twenty.mailer.send_mail", lambda to, subj, body: sent.update(body=body))
    accounts.request_password_reset(conn, "nobody@example.com")   # silent for unknown e-mail
    assert not sent
    accounts.request_password_reset(conn, "alice@example.com")
    token = sent["body"].split("token=")[1].split()[0]
    stored = conn.execute("SELECT token_hash FROM password_resets").fetchone()[0]
    assert token not in stored
    accounts.reset_password(conn, token, "newpass123", "newpass123")
    assert accounts.authenticate(conn, "alice", "newpass123")
    with pytest.raises(AppError):
        accounts.reset_password(conn, token, "again12345", "again12345")


def test_reset_token_expires(conn, player, clock, monkeypatch):
    sent = {}
    monkeypatch.setattr("twenty.mailer.send_mail", lambda to, subj, body: sent.update(body=body))
    accounts.request_password_reset(conn, "alice@example.com")
    token = sent["body"].split("token=")[1].split()[0]
    clock.advance(31 * 60)
    with pytest.raises(AppError):
        accounts.reset_password(conn, token, "newpass123", "newpass123")


# ------------------------------------------------------------------ game state

def test_new_game_starts_in_foyer(conn, player):
    v = game.create_game(conn, player)
    assert v["current_room"] == "foyer" and v["sanity"] == 20 and v["score"] == 0
    states = {r["id"]: r["status"] for r in v["rooms"]}
    assert states["foyer"] == "active" and all(s == "locked" for k, s in states.items() if k != "foyer")


def test_cannot_silently_overwrite_unfinished_run(conn, player):
    v = game.create_game(conn, player)
    with pytest.raises(Conflict):
        game.create_game(conn, player)
    v2 = game.create_game(conn, player, abandon_existing=True)
    assert v2["id"] != v["id"]
    assert game.get_view(conn, player, v["id"])["status"] == "abandoned"


def test_progress_is_saved_and_restored(dbfile, conn, player):
    v = game.create_game(conn, player)
    game.ask(conn, player, v["id"], "Is it alive?")
    other = db.connect(dbfile)           # a fresh connection == refresh / new login
    restored = game.current_game(other, player)
    assert restored["id"] == v["id"]
    assert restored["room"]["questions_used"] == 1
    assert restored["room"]["history"][0]["question"] == "Is it alive?"


def test_completing_room_unlocks_next_and_state_carries(conn, player):
    v = game.create_game(conn, player)
    game.inspect(conn, player, v["id"], "foyer_invitation")          # item + sanity +1 (already 20)
    game.inspect(conn, player, v["id"], "foyer_coat_rack")           # -1 sanity, clue
    v = solve(conn, player, v, "foyer")
    assert v["last"]["correct"] is True and set(v["last"]["unlocked"]) == {"hallway", "dining_room"}
    sanity, score, items = v["sanity"], v["score"], [i["id"] for i in v["inventory"]]
    assert score > 0 and "old_invitation" in items
    v = game.enter_room(conn, player, v["id"], "dining_room")
    assert v["sanity"] == sanity - 1            # only the new-room toll
    assert v["score"] == score                  # score carries over
    assert [i["id"] for i in v["inventory"]] == items
    assert v["room"]["questions_used"] == 0     # but the room investigation is new


def test_locked_room_cannot_be_entered(conn, player):
    v = game.create_game(conn, player)
    with pytest.raises(AppError) as exc:
        game.enter_room(conn, player, v["id"], "bedroom")
    assert exc.value.code == "room_locked"


def test_other_players_cannot_access_game(conn, player):
    v = game.create_game(conn, player)
    mallory = make_player(conn, "mallory")
    with pytest.raises(NotFound):
        game.get_view(conn, mallory, v["id"])
    with pytest.raises(NotFound):
        game.ask(conn, mallory, v["id"], "Is it alive?")


def test_answers_are_deterministic(conn, player):
    v = game.create_game(conn, player)
    a = game.ask(conn, player, v["id"], "Is it made of metal?")["last"]["answer"]
    b = game.ask(conn, player, v["id"], "Is it made of metal?")["last"]["answer"]
    assert a == b == "YES"  # the telephone


def test_unrecognised_question_is_free_and_naming_is_blocked(conn, player):
    v = game.create_game(conn, player)
    v = game.ask(conn, player, v["id"], "Blorp the snorf?")
    assert v["last"]["answer"] == "UNSURE" and v["room"]["questions_used"] == 0
    with pytest.raises(AppError) as exc:
        game.ask(conn, player, v["id"], "Is it a doll?")
    assert exc.value.code == "names_object"


def test_twenty_question_limit_forces_guess(conn, player):
    v = game.create_game(conn, player)
    for _ in range(14):
        v = game.ask(conn, player, v["id"], "Is it alive?")
    for _ in range(6):
        v = game.ask(conn, player, v["id"], "Is it alive?")
    assert v["room"]["questions_used"] == 20 and v["room"]["must_guess"]
    with pytest.raises(AppError):
        game.ask(conn, player, v["id"], "Is it alive?")
    v = game.guess(conn, player, v["id"], "spoon")
    assert v["status"] == "lost" and v["ending"] == "long_stay"


def test_wrong_guess_costs_sanity_and_question(conn, player):
    v = game.create_game(conn, player)
    v = game.guess(conn, player, v["id"], "spoon")
    assert v["sanity"] == 17 and v["room"]["questions_used"] == 1 and v["wrong_guesses"] == 1


def test_hint_after_ten_and_ending_agreement(conn, player):
    v = game.create_game(conn, player)
    with pytest.raises(AppError):
        game.hint(conn, player, v["id"], True)
    for _ in range(10):
        v = game.ask(conn, player, v["id"], "Is it alive?")
    assert v["room"]["hint"]["available"]
    v = game.hint(conn, player, v["id"], True)
    assert v["hints_used"] == 1 and "telephone" not in v["room"]["hint"]["text"].lower()
    with pytest.raises(AppError):
        game.hint(conn, player, v["id"], False)


def test_timer_is_server_side_and_survives_refresh(conn, player, clock):
    v = game.create_game(conn, player)
    for _ in range(15):
        v = game.ask(conn, player, v["id"], "Is it alive?")
    assert v["room"]["timer"]["active"] and v["room"]["timer"]["seconds_left"] == 180
    clock.advance(100)
    v = game.get_view(conn, player, v["id"])                 # "refresh"
    assert v["room"]["timer"]["seconds_left"] == 80
    clock.advance(81)
    v = game.get_view(conn, player, v["id"])
    assert v["room"]["timer"]["expired"] and v["room"]["must_guess"] and v["sanity"] == 17
    clock.advance(61)
    v = game.get_view(conn, player, v["id"])
    assert v["status"] == "lost" and v["ending"] == "impatient"


def test_pause_freezes_timer(conn, player, clock):
    v = game.create_game(conn, player)
    for _ in range(15):
        v = game.ask(conn, player, v["id"], "Is it alive?")
    clock.advance(30)
    game.pause_game(conn, player, v["id"])
    clock.advance(1000)
    v = game.resume_game(conn, player, v["id"])
    assert v["room"]["timer"]["seconds_left"] == 150


def test_cannot_leave_while_candle_burns(conn, player):
    v = solve(conn, player, game.create_game(conn, player), "foyer")
    v = game.enter_room(conn, player, v["id"], "hallway")
    for _ in range(15):
        v = game.ask(conn, player, v["id"], "Is it alive?")
    with pytest.raises(AppError) as exc:
        game.enter_room(conn, player, v["id"], "foyer")
    assert exc.value.code == "timer_running"


def test_duplicate_completion_rewards_not_awarded(dbfile, conn, player):
    v = game.create_game(conn, player)
    answer = secret_of(conn, v, "foyer")
    results = []

    def worker():
        c = db.connect(dbfile)
        try:
            results.append(game.guess(c, player, v["id"], answer)["score"])
        except AppError as exc:
            results.append(exc.code)
        finally:
            c.close()

    threads = [threading.Thread(target=worker) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    final = game.get_view(conn, player, v["id"])
    identify = conn.execute(
        "SELECT COUNT(*) FROM score_events WHERE reason = 'Identified the hidden object'"
    ).fetchone()[0]
    assert identify == 1
    assert results.count("room_completed") == 5
    total = conn.execute("SELECT SUM(points) FROM score_events").fetchone()[0]
    assert final["score"] == total


def test_events_have_predefined_consequences(conn, player, monkeypatch):
    v = game.create_game(conn, player)
    v = game.inspect(conn, player, v["id"], "foyer_telephone")        # triggers the telephone event
    assert v["pending_event"]["id"] == "telephone"
    with pytest.raises(AppError):
        game.ask(conn, player, v["id"], "Is it alive?")              # blocked until resolved
    before_s, before_p = v["sanity"], v["score"]
    v = game.resolve_event(conn, player, v["id"], "answer")
    assert v["sanity"] == before_s - 2 and v["score"] == before_p + 5 and v["pending_event"] is None
    with pytest.raises(AppError):
        game.resolve_event(conn, player, v["id"], "answer")


def test_sanity_zero_ends_game(conn, player):
    v = game.create_game(conn, player)
    for _ in range(7):
        v = game.guess(conn, player, v["id"], "spoon")
        if v["status"] != "active":
            break
    assert v["status"] == "lost" and v["sanity"] == 0 and v["ending"] == "long_stay"


def full_run(conn, player, hint=False, take_lease=True):
    v = game.create_game(conn, player)
    for room in SOLVE_ORDER:
        if v["current_room"] != room:
            v = game.enter_room(conn, player, v["id"], room)
        if hint and room == "foyer":
            for _ in range(10):
                v = game.ask(conn, player, v["id"], "Is it alive?")
            v = game.hint(conn, player, v["id"], True)
        if room == "bedroom" and take_lease:
            v = game.inspect(conn, player, v["id"], "bed_vanity")       # rusty key
        v = solve(conn, player, v, room)
    if take_lease:
        v = game.enter_room(conn, player, v["id"], "attic")
        v = game.inspect(conn, player, v["id"], "attic_chest")
        assert any(i["id"] == "hartwell_lease" for i in v["inventory"])
    assert v["escape_ready"]
    return game.escape(conn, player, v["id"])


def test_front_door_ending(conn, player):
    v = full_run(conn, player)
    assert v["status"] == "won" and v["ending"] == "front_door"
    assert v["final_words"]


def test_agreement_ending(conn, player):
    v = full_run(conn, player, hint=True)
    assert v["ending"] == "agreement"


def test_cracked_ending(conn, player):
    v = game.create_game(conn, player)
    gid = conn.execute("SELECT id FROM games WHERE public_id = ?", (v["id"],)).fetchone()[0]
    for room in SOLVE_ORDER:
        v = solve(conn, player, v, room)
    with db.transaction(conn):
        conn.execute("UPDATE games SET current_sanity = 5 WHERE id = ?", (gid,))
    v = game.escape(conn, player, v["id"])   # no lease: -2 -> 3
    assert v["ending"] == "cracked" and v["sanity"] == 3


def test_escape_requires_all_rooms(conn, player):
    v = game.create_game(conn, player)
    with pytest.raises(AppError):
        game.escape(conn, player, v["id"])


def test_locked_chest_needs_key(conn, player):
    v = game.create_game(conn, player)
    for room in ["foyer", "hallway"]:
        v = solve(conn, player, v, room)
    v = game.enter_room(conn, player, v["id"], "attic")
    v = game.inspect(conn, player, v["id"], "attic_chest")
    assert v["last"]["locked"] and not v["inventory"]


def test_leaderboard_from_real_records(conn, player):
    assert leaderboard.leaderboard(conn, "total", player["id"])["entries"] == []
    v = full_run(conn, player)
    bob = make_player(conn, "bob")
    vb = game.create_game(conn, bob)
    vb = game.guess(conn, bob, vb["id"], "spoon")
    game.abandon_game(conn, bob, vb["id"])        # abandoned runs never count
    board = leaderboard.leaderboard(conn, "total", player["id"])
    assert [e["username"] for e in board["entries"]] == ["alice"]
    assert board["entries"][0]["score"] == v["score"] and board["entries"][0]["is_me"]
    best = leaderboard.leaderboard(conn, "best", bob["id"])
    assert best["me"] is None


def test_certificate(conn, player):
    v = full_run(conn, player)
    cert = game.certificate(conn, player, v["id"])
    assert cert["game_id"] == "SOUL-00001" and cert["leaderboard_position"] == 1
    assert len(cert["rooms_completed"]) == 8
    assert sum(r["points"] for r in cert["score_breakdown"]) == cert["score"]


def test_ai_cannot_leak_or_change_answer(monkeypatch):
    from twenty import llm, voice
    monkeypatch.setattr(llm, "ask", lambda s, u: "No, dear. It is the telephone.")
    line = voice.answer_line("Is it metal?", "YES", 20, "alice", "SOUL-00001", "Foyer")
    assert "telephone" not in line.lower() and line in [t.format(name="alice", soul="SOUL-00001") for t in voice.ANSWER_LINES["high"]["YES"]]
    monkeypatch.setattr(llm, "ask", lambda s, u: "Yes, my sweet. Such lovely hands.")
    assert voice.answer_line("Is it metal?", "YES", 20, "alice", "SOUL-00001", "Foyer").startswith("Yes, my sweet")
