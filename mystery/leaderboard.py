"""Leaderboards built only from finished games stored in the database.

Only games with status 'won' or 'lost' count (abandoned runs never do).

Tie rules
  * Players with exactly the same score share the same rank (1, 2, 2, 4 ...).
  * Inside a tie, the player who reached that score first is listed first
    (earlier finished_at), then the lower Game ID.
"""
import sqlite3

FINISHED = "('won', 'lost')"


def _rows(conn: sqlite3.Connection, category: str) -> list[sqlite3.Row]:
    if category == "best":
        sql = f"""
        WITH best AS (
            SELECT g.player_id, g.total_score, g.finished_at, g.id AS game_pk,
                   ROW_NUMBER() OVER (PARTITION BY g.player_id ORDER BY g.total_score DESC, g.finished_at ASC) AS rn
            FROM games g WHERE g.status IN {FINISHED}
        ), totals AS (
            SELECT player_id, SUM(total_score) AS cumulative FROM games WHERE status IN {FINISHED} GROUP BY player_id
        )
        SELECT p.id AS player_id, p.username, p.game_id, b.total_score AS score, t.cumulative,
               b.total_score AS best_score, b.finished_at AS reached_at,
               (SELECT COUNT(*) FROM room_progress rp WHERE rp.game_id = b.game_pk AND rp.status = 'completed') AS rooms_completed,
               RANK() OVER (ORDER BY b.total_score DESC) AS rank
        FROM best b JOIN players p ON p.id = b.player_id JOIN totals t ON t.player_id = b.player_id
        WHERE b.rn = 1
        ORDER BY b.total_score DESC, b.finished_at ASC, p.id ASC
        """
    else:
        sql = f"""
        WITH agg AS (
            SELECT player_id, SUM(total_score) AS cumulative, MAX(total_score) AS best_score,
                   MAX(finished_at) AS reached_at, COUNT(*) AS games
            FROM games WHERE status IN {FINISHED} GROUP BY player_id
        )
        SELECT p.id AS player_id, p.username, p.game_id, a.cumulative AS score, a.cumulative, a.best_score, a.reached_at,
               (SELECT COUNT(*) FROM room_progress rp JOIN games g ON g.id = rp.game_id
                 WHERE g.player_id = p.id AND g.status IN {FINISHED} AND rp.status = 'completed') AS rooms_completed,
               RANK() OVER (ORDER BY a.cumulative DESC) AS rank
        FROM agg a JOIN players p ON p.id = a.player_id
        ORDER BY a.cumulative DESC, a.reached_at ASC, p.id ASC
        """
    return conn.execute(sql).fetchall()


def leaderboard(conn: sqlite3.Connection, category: str, me_id: int | None, limit: int = 10) -> dict:
    category = "best" if category == "best" else "total"
    rows = _rows(conn, category)

    def as_dict(r):
        return {
            "rank": r["rank"], "username": r["username"], "game_id": r["game_id"], "score": r["score"],
            "total_score": r["cumulative"], "best_score": r["best_score"], "rooms_completed": r["rooms_completed"],
            "is_me": r["player_id"] == me_id,
        }

    top = [as_dict(r) for r in rows[:limit]]
    me = next((as_dict(r) for r in rows if r["player_id"] == me_id), None)
    return {
        "category": category,
        "entries": top,
        "me": me,
        "me_in_top": any(e["is_me"] for e in top),
        "players_ranked": len(rows),
        "tie_rule": "Equal scores share a rank; within a tie, whoever reached the score first is listed first.",
    }
