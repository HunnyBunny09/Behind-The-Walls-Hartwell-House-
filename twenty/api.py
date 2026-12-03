"""HTTP API for Hartwell House.

Developers (from the project root):
    python -m twenty.api            # http://127.0.0.1:8401, the Nuxt dev page proxies /api/** here

Installed game: twenty/launcher.py starts this same app, which then also serves
the built page (frontend/.output/public) from the same local address.

All routes live under /api. Only localhost / 127.0.0.1 are answered.
"""
import hashlib
import logging
import sqlite3
import sys
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from twenty import accounts, content, db, game, leaderboard, llm, mailer, rules, settings
from twenty.errors import AppError, Unauthorized

log = logging.getLogger("hartwell.api")

app = FastAPI(title="Hartwell House API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Requested-With"],
)
# The game only answers requests addressed to this computer.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)


# ---------------------------------------------------------------- errors

@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message, "code": exc.code, "fields": exc.fields})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    fields = {}
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path")]
        if loc:
            fields[loc[-1]] = err.get("msg", "Invalid value.")
    return JSONResponse(status_code=422, content={"detail": "Some fields are invalid.", "code": "validation", "fields": fields})


@app.exception_handler(sqlite3.OperationalError)
async def db_busy(_: Request, exc: sqlite3.OperationalError):
    log.exception("Database error")
    return JSONResponse(status_code=503, content={"detail": "The house is busy. Try again in a moment.", "code": "db_busy", "fields": {}})


# ---------------------------------------------------------------- security helpers

LOCAL_NAMES = {"localhost", "127.0.0.1", "::1"}


def _origin_is_local(request: Request) -> bool:
    origin = request.headers.get("origin")
    if not origin:
        return True  # same-origin GET/fetch without an Origin header, or a non-browser client
    return (urlparse(origin).hostname or "") in LOCAL_NAMES


def csrf_guard(request: Request) -> None:
    """Only the game's own page may write: state-changing requests need a custom header
    (impossible cross-site without a CORS pre-flight) and a local Origin."""
    if request.method in ("POST", "PATCH", "DELETE", "PUT"):
        if request.headers.get("x-requested-with") != "hartwell" or not _origin_is_local(request):
            raise AppError("This request is not allowed.", 403, code="csrf")


def local_only(request: Request) -> None:
    """The settings endpoints answer only this computer and the game's own page."""
    client = request.client.host if request.client else ""
    if client not in LOCAL_NAMES | {"testclient"} or not _origin_is_local(request):
        raise AppError("Settings can only be changed on this computer.", 403, code="not_local")


class RateLimiter:
    def __init__(self, limit: int, window_seconds: int):
        self.limit, self.window = limit, window_seconds
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                raise AppError("Too many attempts. Wait a minute and try again.", 429, code="rate_limited")
            q.append(now)


login_limiter = RateLimiter(10, 60)
mail_limiter = RateLimiter(5, 300)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def session_token(request: Request) -> str | None:
    return request.cookies.get(settings.SESSION_COOKIE)


def optional_player(request: Request, conn: sqlite3.Connection = Depends(db.get_db)) -> sqlite3.Row | None:
    return accounts.player_for_session(conn, session_token(request))


def current_player(player: sqlite3.Row | None = Depends(optional_player)) -> sqlite3.Row:
    if not player:
        raise Unauthorized()
    return player


def set_session_cookie(response: Response, token: str, max_age: int | None) -> None:
    response.set_cookie(
        settings.SESSION_COOKIE, token, max_age=max_age, httponly=True, secure=settings.COOKIE_SECURE,
        samesite="lax", path="/",
    )


# ---------------------------------------------------------------- schemas

class RegisterIn(BaseModel):
    username: str = Field(max_length=64)
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)
    confirm_password: str = Field(max_length=256)


class LoginIn(BaseModel):
    identifier: str = Field(max_length=254)
    password: str = Field(max_length=256)
    remember: bool = False


class ForgotIn(BaseModel):
    email: str = Field(max_length=254)


class ResetIn(BaseModel):
    token: str = Field(max_length=256)
    password: str = Field(max_length=256)
    confirm_password: str = Field(max_length=256)


class UsernameIn(BaseModel):
    username: str = Field(max_length=64)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(max_length=256)
    new_password: str = Field(max_length=256)
    confirm_password: str = Field(max_length=256)


class NewGameIn(BaseModel):
    abandon_existing: bool = False


class TextIn(BaseModel):
    text: str = Field(max_length=400)


class HintIn(BaseModel):
    accept: bool


class InspectIn(BaseModel):
    object_id: str = Field(max_length=64)


class ChoiceIn(BaseModel):
    choice_id: str = Field(max_length=64)


# ---------------------------------------------------------------- auth routes

auth = APIRouter(prefix="/api/auth", tags=["auth"], dependencies=[Depends(csrf_guard)])


@auth.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, response: Response, conn=Depends(db.get_db)):
    login_limiter.check(f"register:{client_ip(request)}")
    player = accounts.register(conn, body.username, body.email, body.password, body.confirm_password)
    token, max_age = accounts.create_session(conn, player["id"], remember=False)
    set_session_cookie(response, token, max_age)
    return {"player": player}


@auth.post("/login")
def login(body: LoginIn, request: Request, response: Response, conn=Depends(db.get_db)):
    login_limiter.check(f"login:{client_ip(request)}:{body.identifier.lower()}")
    row = accounts.authenticate(conn, body.identifier, body.password)
    token, max_age = accounts.create_session(conn, row["id"], body.remember)
    set_session_cookie(response, token, max_age)
    return {"player": accounts.public_player(row)}


@auth.post("/logout")
def logout(request: Request, response: Response, conn=Depends(db.get_db), player=Depends(optional_player)):
    if player:
        game.pause_open_game_for(conn, player["id"])
    accounts.destroy_session(conn, session_token(request))
    response.delete_cookie(settings.SESSION_COOKIE, path="/")
    return {"ok": True}


@auth.get("/me")
def me(player=Depends(optional_player)):
    return {"player": accounts.public_player(player) if player else None}


@auth.post("/forgot-password")
def forgot(body: ForgotIn, request: Request, conn=Depends(db.get_db)):
    mail_limiter.check(f"forgot:{client_ip(request)}")
    accounts.request_password_reset(conn, body.email)
    return {"ok": True, "message": "If that e-mail is registered, a reset link is on its way. It expires in "
                                   f"{settings.RESET_TOKEN_MINUTES} minutes."}


@auth.post("/reset-password")
def reset(body: ResetIn, conn=Depends(db.get_db)):
    accounts.reset_password(conn, body.token, body.password, body.confirm_password)
    return {"ok": True, "message": "Password changed. Please log in again."}


# ---------------------------------------------------------------- profile

profile = APIRouter(prefix="/api/profile", tags=["profile"], dependencies=[Depends(csrf_guard)])


@profile.get("")
def get_profile(player=Depends(current_player), conn=Depends(db.get_db)):
    return {
        "player": accounts.public_player(player),
        "stats": accounts.profile_stats(conn, player["id"]),
        "history": game.history_list(conn, player)[:10],
    }


@profile.patch("/username")
def update_username(body: UsernameIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"player": accounts.change_username(conn, player["id"], body.username)}


@profile.post("/password")
def update_password(body: PasswordChangeIn, request: Request, player=Depends(current_player), conn=Depends(db.get_db)):
    accounts.change_password(conn, player["id"], body.current_password, body.new_password, body.confirm_password,
                             session_token(request))
    return {"ok": True, "message": "Password changed. Other devices were signed out."}


# ---------------------------------------------------------------- games

games = APIRouter(prefix="/api/games", tags=["games"], dependencies=[Depends(csrf_guard)])


@games.get("/current")
def get_current(player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.current_game(conn, player)}


@games.get("")
def list_games(player=Depends(current_player), conn=Depends(db.get_db)):
    return {"games": game.history_list(conn, player)}


@games.post("", status_code=201)
def new_game(body: NewGameIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.create_game(conn, player, body.abandon_existing)}


@games.get("/{public_id}")
def get_game(public_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.get_view(conn, player, public_id)}


@games.post("/{public_id}/rooms/{room_id}/enter")
def enter(public_id: str, room_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.enter_room(conn, player, public_id, room_id)}


@games.post("/{public_id}/ask")
def ask(public_id: str, body: TextIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.ask(conn, player, public_id, body.text)}


@games.post("/{public_id}/guess")
def guess(public_id: str, body: TextIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.guess(conn, player, public_id, body.text)}


@games.post("/{public_id}/hint")
def hint(public_id: str, body: HintIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.hint(conn, player, public_id, body.accept)}


@games.post("/{public_id}/inspect")
def inspect(public_id: str, body: InspectIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.inspect(conn, player, public_id, body.object_id)}


@games.post("/{public_id}/event")
def event(public_id: str, body: ChoiceIn, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.resolve_event(conn, player, public_id, body.choice_id)}


@games.post("/{public_id}/pause")
def pause(public_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.pause_game(conn, player, public_id)}


@games.post("/{public_id}/resume")
def resume(public_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.resume_game(conn, player, public_id)}


@games.post("/{public_id}/abandon")
def abandon(public_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.abandon_game(conn, player, public_id)}


@games.post("/{public_id}/escape")
def do_escape(public_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"game": game.escape(conn, player, public_id)}


@games.get("/{public_id}/certificate")
def get_certificate(public_id: str, player=Depends(current_player), conn=Depends(db.get_db)):
    return {"certificate": game.certificate(conn, player, public_id)}


# ---------------------------------------------------------------- public

public = APIRouter(prefix="/api", tags=["public"])


@public.get("/leaderboard")
def get_leaderboard(category: str = "total", player=Depends(optional_player), conn=Depends(db.get_db)):
    return leaderboard.leaderboard(conn, category, player["id"] if player else None)


@public.get("/rules")
def get_rules():
    return {
        "scoring": content.SCORING_RULES_TEXT,
        "sanity": content.SANITY_RULES_TEXT,
        "questions": {"max": rules.MAX_QUESTIONS, "hint_after": rules.HINT_AFTER, "timer_after": rules.TIMER_AFTER,
                      "timer_seconds": rules.TIMER_SECONDS, "forced_guess_seconds": rules.FORCED_GUESS_SECONDS},
    }


@public.get("/health")
def health(conn=Depends(db.get_db)):
    conn.execute("SELECT 1").fetchone()
    return {"ok": True, "ai": bool(settings.openai_settings())}


# ---------------------------------------------------------------- first-run settings (local only)

setup = APIRouter(prefix="/api/setup", tags=["setup"], dependencies=[Depends(local_only), Depends(csrf_guard)])
_tested_keys: set[str] = set()   # hashes of key+model pairs that passed "Test key" in this run
_tested_lock = threading.Lock()
setup_limiter = RateLimiter(20, 60)


def _fingerprint(key: str, model: str) -> str:
    return hashlib.sha256(f"{model}\n{key}".encode()).hexdigest()


class KeyIn(BaseModel):
    api_key: str = Field("", max_length=300)   # empty = test the key that is already saved
    model: str = Field("", max_length=100)


class EmailIn(BaseModel):
    email: str = Field(max_length=254)
    app_password: str = Field("", max_length=200)   # empty = use the saved one
    smtp_host: str = Field("", max_length=200)
    smtp_port: int | None = Field(None, ge=1, le=65535)


class SaveIn(BaseModel):
    api_key: str = Field("", max_length=300)   # empty = keep the saved key
    model: str = Field("", max_length=100)
    skip_email: bool = False
    email: str = Field("", max_length=254)
    app_password: str = Field("", max_length=200)
    smtp_host: str = Field("", max_length=200)
    smtp_port: int | None = Field(None, ge=1, le=65535)


def _status() -> dict:
    key = settings.get("OPENAI_API_KEY")
    smtp = settings.smtp_settings()
    return {
        "configured": bool(key),
        "key_hint": settings.masked(key),             # never the full key
        "key_source": settings.source("OPENAI_API_KEY"),
        "model": settings.get("OPENAI_MODEL", "gpt-4o-mini"),
        "email": smtp["user"] if smtp else None,
        "email_source": settings.source("SMTP_HOST"),
        "reset_enabled": mailer.reset_enabled(),
        "problem": llm.problem(),
        "settings_file": str(settings.settings_file()) if settings.FROZEN else None,
    }


def _smtp_from(body, password: str) -> dict:
    email = accounts.validate_email(body.email)
    guess = mailer.guess_provider(email)
    host = (body.smtp_host or "").strip() or (guess or {}).get("host")
    port = body.smtp_port or (guess or {}).get("port") or 587
    if not host:
        raise AppError("We could not guess the mail server for this address. Use 'Other provider'.",
                       fields={"smtp_host": "Enter your mail server."})
    if not password:
        raise AppError("Enter the app password.", fields={"app_password": "Enter the app password."})
    return {"host": host, "port": int(port), "user": email, "password": password, "from": email,
            "starttls": int(port) != 465, "ssl": int(port) == 465}


@setup.get("/status")
def setup_status():
    return _status()


@setup.post("/test-key")
def setup_test_key(body: KeyIn, request: Request):
    setup_limiter.check(f"setup:{client_ip(request)}")
    key = body.api_key.strip() or settings.get("OPENAI_API_KEY")
    model = body.model.strip() or settings.get("OPENAI_MODEL", "gpt-4o-mini")
    if not key:
        raise AppError("Paste your OpenAI API key first.", fields={"api_key": "Paste your OpenAI API key."})
    ok, message = llm.test_key(key, model)
    if ok:
        with _tested_lock:
            _tested_keys.add(_fingerprint(key, model))
    return {"ok": ok, "message": message}


@setup.post("/test-email")
def setup_test_email(body: EmailIn, request: Request):
    setup_limiter.check(f"setup:{client_ip(request)}")
    config = _smtp_from(body, body.app_password or settings.get("SMTP_PASSWORD"))
    try:
        mailer.send_with(config, config["user"], "Hartwell House — test letter",
                         "If you can read this, Forgot password will work. The house thanks you.")
    except Exception as exc:  # smtplib errors, DNS, TLS...
        hint = "Check the address and the app password." if "auth" in type(exc).__name__.lower() or "535" in str(exc) else \
               "Check the mail server and port, and your internet connection."
        return {"ok": False, "message": f"The test letter could not be sent. {hint}"}
    return {"ok": True, "message": f"A test letter was sent to {config['user']}."}


@setup.post("/save")
def setup_save(body: SaveIn, request: Request):
    setup_limiter.check(f"setup:{client_ip(request)}")
    key = body.api_key.strip() or settings.get("OPENAI_API_KEY")
    model = body.model.strip() or settings.get("OPENAI_MODEL", "gpt-4o-mini")
    if not key:
        raise AppError("An OpenAI API key is required.", fields={"api_key": "Paste your OpenAI API key."})
    with _tested_lock:
        tested = _fingerprint(key, model) in _tested_keys
    if not tested:   # "Save and play" only works once the key has passed the test
        ok, message = llm.test_key(key, model)
        if not ok:
            raise AppError(message, fields={"api_key": message}, code="key_rejected")
    updates: dict = {"OPENAI_MODEL": model}
    if body.api_key.strip():
        updates["OPENAI_API_KEY"] = body.api_key.strip()
    if body.skip_email:
        updates.update({n: None for n in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM",
                                          "SMTP_STARTTLS", "SMTP_SSL")})
    elif body.email.strip():
        config = _smtp_from(body, body.app_password or settings.get("SMTP_PASSWORD"))
        updates.update({"SMTP_HOST": config["host"], "SMTP_PORT": config["port"], "SMTP_USER": config["user"],
                        "SMTP_PASSWORD": config["password"], "SMTP_FROM": config["from"],
                        "SMTP_STARTTLS": "1" if config["starttls"] else "0", "SMTP_SSL": "1" if config["ssl"] else "0"})
    settings.save_file(updates)
    llm.reset()
    return _status()


# ---------------------------------------------------------------- register routers

for router in (auth, profile, games, public, setup):
    app.include_router(router)


# ---------------------------------------------------------------- the built page (installed game)

def frontend_dir() -> Path | None:
    """Where `nuxt generate` output lives: bundled by PyInstaller, or frontend/.output/public."""
    candidates = []
    if settings.get("FRONTEND_DIST"):
        candidates.append(Path(settings.get("FRONTEND_DIST")))
    if getattr(sys, "_MEIPASS", None):
        candidates.append(Path(sys._MEIPASS) / "frontend")
    candidates.append(settings.PROJECT_ROOT / "frontend" / ".output" / "public")
    return next((c.resolve() for c in candidates if (c / "index.html").is_file()), None)


DIST = frontend_dir()

if DIST:
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_page(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise AppError("Not found.", 404, code="not_found")
        target = (DIST / full_path).resolve()
        if target != DIST and DIST not in target.parents:
            raise AppError("Not found.", 404, code="not_found")
        if target.is_file():
            return FileResponse(target)
        if (target / "index.html").is_file():
            return FileResponse(target / "index.html")
        # Client-side routes such as /room/foyer fall back to the SPA shell.
        return FileResponse(DIST / "200.html" if (DIST / "200.html").is_file() else DIST / "index.html")


def main() -> None:
    import uvicorn

    print(f"Hartwell House API on http://{settings.API_HOST}:{settings.API_PORT}"
          + (f" (also serving the page from {DIST})" if DIST else " (start the page with: cd frontend && npm run dev)"))
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT, log_level="warning")


if __name__ == "__main__":
    main()
