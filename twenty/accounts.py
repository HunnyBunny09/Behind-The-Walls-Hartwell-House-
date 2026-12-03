"""Player accounts: registration, login sessions, password reset and profile."""
import re
import sqlite3
import uuid
from datetime import timedelta

from twenty import db, mailer, security, settings
from twenty.errors import AppError, Conflict, Unauthorized

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


# ---------------------------------------------------------------- validation

def validate_username(username: str) -> str:
    username = (username or "").strip()
    if not USERNAME_RE.match(username):
        raise AppError("Invalid username.", fields={"username": "3–20 characters: letters, numbers and underscores only."})
    return username


def validate_email(email: str) -> str:
    email = (email or "").strip().lower()
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise AppError("Invalid e-mail address.", fields={"email": "Enter a valid e-mail address."})
    return email


def validate_password(password: str, confirm: str, field: str = "password") -> str:
    password = password or ""
    problems = []
    if len(password) < 8:
        problems.append("at least 8 characters")
    if len(password) > 128:
        problems.append("at most 128 characters")
    if not re.search(r"[A-Za-z]", password):
        problems.append("a letter")
    if not re.search(r"\d", password):
        problems.append("a number")
    if problems:
        raise AppError("Weak password.", fields={field: "Password needs " + ", ".join(problems) + "."})
    if password != (confirm or ""):
        raise AppError("Passwords do not match.", fields={"confirm_password": "Passwords do not match."})
    return password


def public_player(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "game_id": row["game_id"],
        "username": row["username"],
        "email": row["email"],
        "created_at": row["created_at"],
    }


# ---------------------------------------------------------------- registration

def register(conn: sqlite3.Connection, username: str, email: str, password: str, confirm: str) -> dict:
    fields: dict[str, str] = {}
    for fn, args in ((validate_username, (username,)), (validate_email, (email,))):
        try:
            fn(*args)
        except AppError as exc:
            fields.update(exc.fields)
    try:
        validate_password(password, confirm)
    except AppError as exc:
        fields.update(exc.fields)
    if fields:
        raise AppError("Please fix the highlighted fields.", fields=fields)

    username, email = validate_username(username), validate_email(email)
    pw_hash = security.hash_password(password)
    stamp = db.iso()
    try:
        with db.transaction(conn):
            if conn.execute("SELECT 1 FROM players WHERE email = ?", (email,)).fetchone():
                raise Conflict("That e-mail is already registered.", fields={"email": "That e-mail is already registered."})
            if conn.execute("SELECT 1 FROM players WHERE username = ?", (username,)).fetchone():
                raise Conflict("That username is taken.", fields={"username": "That username is taken."})
            cur = conn.execute(
                "INSERT INTO players (game_id, username, email, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (f"PENDING-{uuid.uuid4().hex}", username, email, pw_hash, stamp, stamp),
            )
            # The Game ID is derived from the AUTOINCREMENT primary key inside the same
            # transaction, so it can never be reused, and the UNIQUE constraint backs it up.
            conn.execute("UPDATE players SET game_id = printf('SOUL-%05d', id) WHERE id = ?", (cur.lastrowid,))
            row = conn.execute("SELECT * FROM players WHERE id = ?", (cur.lastrowid,)).fetchone()
    except sqlite3.IntegrityError:
        # A concurrent registration won the race for the same e-mail/username.
        raise Conflict("That e-mail or username is already registered.")
    return public_player(row)


# ---------------------------------------------------------------- sessions

def authenticate(conn: sqlite3.Connection, identifier: str, password: str) -> sqlite3.Row:
    ident = (identifier or "").strip()
    row = conn.execute("SELECT * FROM players WHERE username = ? OR email = ?", (ident, ident.lower())).fetchone()
    if not row:
        security.verify_password(password or "", security.DUMMY_HASH)
        raise Unauthorized("Invalid username/e-mail or password.")
    if not security.verify_password(password or "", row["password_hash"]):
        raise Unauthorized("Invalid username/e-mail or password.")
    return row


def create_session(conn: sqlite3.Connection, player_id: int, remember: bool) -> tuple[str, int | None]:
    """Returns (token, cookie max-age or None for a browser-session cookie)."""
    token = security.new_token()
    created = db.now()
    lifetime = timedelta(days=settings.REMEMBER_DAYS) if remember else timedelta(hours=settings.SESSION_HOURS)
    with db.transaction(conn):
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (db.iso(created),))
        conn.execute(
            "INSERT INTO sessions (token_hash, player_id, remember, created_at, expires_at, last_seen_at) VALUES (?, ?, ?, ?, ?, ?)",
            (security.token_hash(token), player_id, int(remember), db.iso(created), db.iso(created + lifetime), db.iso(created)),
        )
    return token, (int(lifetime.total_seconds()) if remember else None)


def player_for_session(conn: sqlite3.Connection, token: str | None) -> sqlite3.Row | None:
    if not token:
        return None
    row = conn.execute(
        "SELECT p.*, s.expires_at AS s_expires, s.remember AS s_remember, s.token_hash AS s_hash "
        "FROM sessions s JOIN players p ON p.id = s.player_id WHERE s.token_hash = ?",
        (security.token_hash(token),),
    ).fetchone()
    if not row:
        return None
    if db.parse(row["s_expires"]) < db.now():
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (row["s_hash"],))
        return None
    # Sliding expiry for non-remembered sessions.
    if not row["s_remember"]:
        conn.execute(
            "UPDATE sessions SET last_seen_at = ?, expires_at = ? WHERE token_hash = ?",
            (db.iso(), db.iso(db.now() + timedelta(hours=settings.SESSION_HOURS)), row["s_hash"]),
        )
    return row


def destroy_session(conn: sqlite3.Connection, token: str | None) -> None:
    if token:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (security.token_hash(token),))


# ---------------------------------------------------------------- password reset

def request_password_reset(conn: sqlite3.Connection, email: str) -> None:
    """Succeeds silently so the response never reveals whether the e-mail exists.
    Refuses (for everyone) when no e-mail has been set up in Settings."""
    if not mailer.reset_enabled():
        raise AppError("Password reset is off. Add an email in Settings.", 409, code="reset_off")
    try:
        email = validate_email(email)
    except AppError:
        return
    row = conn.execute("SELECT id, username, email FROM players WHERE email = ?", (email,)).fetchone()
    if not row:
        return
    token = security.new_token()
    expires = db.now() + timedelta(minutes=settings.RESET_TOKEN_MINUTES)
    with db.transaction(conn):
        # Only the newest link is valid.
        conn.execute("UPDATE password_resets SET used = 1 WHERE player_id = ? AND used = 0", (row["id"],))
        conn.execute(
            "INSERT INTO password_resets (token_hash, player_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (security.token_hash(token), row["id"], db.iso(), db.iso(expires)),
        )
    link = f"{settings.app_url()}/reset-password?token={token}"
    mailer.send_mail(
        row["email"],
        "Hartwell House — reset your password",
        f"Dear {row['username']},\n\nSomeone asked to reset your Hartwell House password.\n"
        f"Open this link within {settings.RESET_TOKEN_MINUTES} minutes:\n\n{link}\n\n"
        "If it was not you, ignore this letter. The house will keep your key safe.\n",
    )


def reset_password(conn: sqlite3.Connection, token: str, password: str, confirm: str) -> None:
    validate_password(password, confirm)
    bad = AppError("This reset link is invalid or has expired. Request a new one.", code="invalid_token")
    if not token:
        raise bad
    new_hash = security.hash_password(password)
    with db.transaction(conn):
        row = conn.execute(
            "SELECT * FROM password_resets WHERE token_hash = ?", (security.token_hash(token),)
        ).fetchone()
        if not row or row["used"] or db.parse(row["expires_at"]) < db.now():
            raise bad
        # Single use: the conditional update guarantees only one request wins.
        claimed = conn.execute("UPDATE password_resets SET used = 1 WHERE id = ? AND used = 0", (row["id"],)).rowcount
        if claimed != 1:
            raise bad
        conn.execute("UPDATE players SET password_hash = ?, updated_at = ? WHERE id = ?", (new_hash, db.iso(), row["player_id"]))
        conn.execute("DELETE FROM sessions WHERE player_id = ?", (row["player_id"],))


# ---------------------------------------------------------------- profile

def change_username(conn: sqlite3.Connection, player_id: int, username: str) -> dict:
    username = validate_username(username)
    try:
        with db.transaction(conn):
            clash = conn.execute("SELECT 1 FROM players WHERE username = ? AND id != ?", (username, player_id)).fetchone()
            if clash:
                raise Conflict("That username is taken.", fields={"username": "That username is taken."})
            conn.execute("UPDATE players SET username = ?, updated_at = ? WHERE id = ?", (username, db.iso(), player_id))
    except sqlite3.IntegrityError:
        raise Conflict("That username is taken.", fields={"username": "That username is taken."})
    return public_player(conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone())


def change_password(conn: sqlite3.Connection, player_id: int, current: str, new: str, confirm: str, keep_token: str | None) -> None:
    row = conn.execute("SELECT password_hash FROM players WHERE id = ?", (player_id,)).fetchone()
    if not security.verify_password(current or "", row["password_hash"]):
        raise AppError("Current password is wrong.", fields={"current_password": "Current password is wrong."})
    validate_password(new, confirm, field="new_password")
    with db.transaction(conn):
        conn.execute("UPDATE players SET password_hash = ?, updated_at = ? WHERE id = ?", (security.hash_password(new), db.iso(), player_id))
        # Sign out every other device.
        conn.execute(
            "DELETE FROM sessions WHERE player_id = ? AND token_hash != ?",
            (player_id, security.token_hash(keep_token or "")),
        )


def profile_stats(conn: sqlite3.Connection, player_id: int) -> dict:
    row = conn.execute(
        """
        SELECT COUNT(*) AS games_finished,
               COALESCE(SUM(total_score), 0) AS total_score,
               COALESCE(MAX(total_score), 0) AS best_score,
               SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END) AS escapes
        FROM games WHERE player_id = ? AND status IN ('won', 'lost')
        """,
        (player_id,),
    ).fetchone()
    rooms = conn.execute(
        """
        SELECT COUNT(*) FROM room_progress rp JOIN games g ON g.id = rp.game_id
        WHERE g.player_id = ? AND rp.status = 'completed'
        """,
        (player_id,),
    ).fetchone()[0]
    return {
        "games_finished": row["games_finished"],
        "total_score": row["total_score"],
        "best_score": row["best_score"],
        "escapes": row["escapes"] or 0,
        "rooms_completed": rooms,
    }
