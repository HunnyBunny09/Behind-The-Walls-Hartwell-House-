"""HTTP API for Hartwell House.

Run from the project root:
    uvicorn mystery.server:app --reload --port 8000

All routes live under /api. The Nuxt app proxies /api/** to this server, so the
browser talks to a single origin and the session cookie stays HttpOnly.
"""
import logging
import sqlite3
import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from mystery import accounts, content, db, game, leaderboard, rules, settings
from mystery.errors import AppError, Unauthorized

log = logging.getLogger("hartwell.api")

app = FastAPI(title="Hartwell House API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Requested-With"],
)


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

def csrf_guard(request: Request) -> None:
    """State-changing requests must carry a custom header. Browsers cannot add it
    cross-site without a CORS pre-flight, which we only allow for our own origins."""
    if request.method in ("POST", "PATCH", "DELETE", "PUT") and request.headers.get("x-requested-with") != "hartwell":
        raise AppError("Missing request header.", 403, code="csrf")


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


for router in (auth, profile, games, public):
    app.include_router(router)
