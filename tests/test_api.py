"""HTTP-level tests (require fastapi + httpx: pip install -r twenty/requirements.txt)."""
import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from twenty import rules  # noqa: E402
from twenty.api import app, login_limiter, setup_limiter  # noqa: E402

H = {"X-Requested-With": "hartwell"}


@pytest.fixture()
def client(dbfile, clock):
    login_limiter.hits.clear()
    setup_limiter.hits.clear()
    return TestClient(app)


def register(client, name="alice"):
    r = client.post("/api/auth/register", headers=H, json={
        "username": name, "email": f"{name}@example.com", "password": "secret123", "confirm_password": "secret123"})
    assert r.status_code == 201, r.text
    return r.json()["player"]


def test_auth_flow(client):
    p = register(client)
    assert p["game_id"].startswith("SOUL-")
    assert client.get("/api/auth/me").json()["player"]["username"] == "alice"
    assert client.post("/api/auth/logout", headers=H).status_code == 200
    assert client.get("/api/auth/me").json()["player"] is None
    bad = client.post("/api/auth/login", headers=H, json={"identifier": "alice", "password": "nope12345"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/login", headers=H, json={"identifier": "alice@example.com", "password": "secret123", "remember": True})
    assert ok.status_code == 200
    assert "max-age" in ok.headers["set-cookie"].lower()


def test_duplicate_email_http(client):
    register(client)
    client.post("/api/auth/logout", headers=H)
    r = client.post("/api/auth/register", headers=H, json={
        "username": "other", "email": "ALICE@example.com", "password": "secret123", "confirm_password": "secret123"})
    assert r.status_code == 409 and "email" in r.json()["fields"]


def test_csrf_header_required(client):
    r = client.post("/api/auth/login", json={"identifier": "x", "password": "y"})
    assert r.status_code == 403


def test_game_requires_login_and_ownership(client):
    assert client.get("/api/games/current").status_code == 401
    register(client, "alice")
    gid = client.post("/api/games", headers=H, json={}).json()["game"]["id"]
    client.post("/api/auth/logout", headers=H)
    register(client, "mallory")
    assert client.get(f"/api/games/{gid}").status_code == 404
    assert client.post(f"/api/games/{gid}/ask", headers=H, json={"text": "Is it alive?"}).status_code == 404


def test_locked_room_and_score_tampering(client):
    register(client)
    g = client.post("/api/games", headers=H, json={}).json()["game"]
    r = client.post(f"/api/games/{g['id']}/rooms/bedroom/enter", headers=H)
    assert r.status_code == 403
    # Extra fields are ignored: the client cannot set score or sanity.
    r = client.post(f"/api/games/{g['id']}/ask", headers=H, json={"text": "Is it alive?", "score": 9999, "sanity": 20})
    assert r.status_code == 200 and r.json()["game"]["score"] == 0


def test_logout_pauses_and_login_resumes(client):
    register(client)
    g = client.post("/api/games", headers=H, json={}).json()["game"]
    client.post(f"/api/games/{g['id']}/ask", headers=H, json={"text": "Is it alive?"})
    client.post("/api/auth/logout", headers=H)
    client.post("/api/auth/login", headers=H, json={"identifier": "alice", "password": "secret123"})
    cur = client.get("/api/games/current").json()["game"]
    assert cur["id"] == g["id"] and cur["status"] == "paused" and cur["room"]["questions_used"] == 1
    assert client.post(f"/api/games/{g['id']}/resume", headers=H).json()["game"]["status"] == "active"


def test_leaderboard_endpoint(client):
    r = client.get("/api/leaderboard?category=best")
    assert r.status_code == 200 and r.json()["entries"] == []


def test_game_works_without_ai(client, monkeypatch):
    from twenty import game, llm

    monkeypatch.setattr(game, "USE_AI", True)
    monkeypatch.setattr(llm, "ask", lambda *a, **k: (_ for _ in ()).throw(llm.AIUnavailable("down")))
    register(client)
    g = client.post("/api/games", headers=H, json={}).json()["game"]
    r = client.post(f"/api/games/{g['id']}/ask", headers=H, json={"text": "Is it made of metal?"})
    assert r.status_code == 200
    assert r.json()["game"]["last"]["answer"] == "YES" and r.json()["game"]["last"]["dialogue"]


# ---------------------------------------------------------------- first-run settings pop-up

def test_setup_flow_never_returns_the_key(client, monkeypatch):
    from twenty import llm, settings

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    assert client.get("/api/setup/status").json()["configured"] is False

    monkeypatch.setattr(llm, "test_key", lambda key, model: (key == "sk-good-key-0000wxyz", "checked"))
    bad = client.post("/api/setup/test-key", headers=H, json={"api_key": "sk-bad", "model": "m"}).json()
    assert bad["ok"] is False
    # Saving an untested bad key is refused.
    assert client.post("/api/setup/save", headers=H, json={"api_key": "sk-bad", "skip_email": True}).status_code == 400
    assert client.post("/api/setup/test-key", headers=H, json={"api_key": "sk-good-key-0000wxyz", "model": "m"}).json()["ok"]
    saved = client.post("/api/setup/save", headers=H, json={"api_key": "sk-good-key-0000wxyz", "model": "m", "skip_email": True})
    assert saved.status_code == 200
    body = saved.text
    assert "sk-good-key" not in body and saved.json()["key_hint"] == "••••wxyz"
    assert saved.json()["reset_enabled"] in (True, False)
    assert settings.get("OPENAI_API_KEY") == "sk-good-key-0000wxyz"


def test_setup_is_local_only(client):
    r = client.get("/api/setup/status", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    r = client.post("/api/setup/save", headers={**H, "Origin": "https://evil.example"}, json={"api_key": "x"})
    assert r.status_code == 403


def test_unknown_host_is_refused(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400
