from sqlalchemy import select

from app.db import SessionLocal
from app.models import Entry
from tests.conftest import PASSWORD, new_client, register_and_login


ENTRY = {
    "site_name": "GitHub",
    "site_url": "https://github.com",
    "username": "alice@example.com",
    "password": "Tr0ub4dor&3-unique-value",
    "notes": "Work account, 2FA on",
}


# ---------- auth ----------

def test_register_login_and_me(client):
    resp = client.post("/api/auth/register", json={"username": "Alice", "password": PASSWORD})
    assert resp.status_code == 201
    assert resp.json()["username"] == "alice"  # usernames are normalized to lowercase

    resp = client.post("/api/auth/login", json={"username": "alice", "password": PASSWORD})
    assert resp.status_code == 200
    assert "vault_session" in resp.cookies or "vault_session" in client.cookies
    assert client.get("/api/auth/me").json()["username"] == "alice"


def test_duplicate_username_is_rejected(client):
    register_and_login(client, "alice")
    resp = client.post("/api/auth/register", json={"username": "alice", "password": PASSWORD})
    assert resp.status_code == 409


def test_wrong_password_gives_generic_error(client):
    register_and_login(client, "alice")
    resp = client.post("/api/auth/login", json={"username": "alice", "password": "wrong-password-value"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid username or password"


def test_unknown_user_gives_same_error_as_wrong_password(client):
    resp = client.post("/api/auth/login", json={"username": "nobody", "password": "whatever-value-1"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Invalid username or password"


def test_protected_routes_require_session(client):
    assert client.get("/api/entries").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_logout_invalidates_the_session_token(client):
    register_and_login(client, "alice")
    old_token = client.cookies.get("vault_session")
    assert old_token
    assert client.post("/api/auth/logout").status_code == 204

    replay = new_client()
    replay.cookies.set("vault_session", old_token)
    assert replay.get("/api/entries").status_code == 401


def test_login_is_rate_limited_after_repeated_failures(client):
    register_and_login(client, "alice")
    client.post("/api/auth/logout")
    for _ in range(5):
        client.post("/api/auth/login", json={"username": "alice", "password": "bad-password-value"})
    resp = client.post("/api/auth/login", json={"username": "alice", "password": PASSWORD})
    assert resp.status_code == 429


def test_validation_errors_do_not_echo_the_password(client):
    secret = "x-short"
    resp = client.post("/api/auth/register", json={"username": "alice", "password": secret})
    assert resp.status_code == 422
    assert secret not in resp.text
    assert "input" not in resp.text


# ---------- entries CRUD ----------

def test_entry_crud_round_trip(client):
    register_and_login(client, "alice")

    created = client.post("/api/entries", json=ENTRY)
    assert created.status_code == 201
    body = created.json()
    entry_id = body["id"]
    assert body["site_name"] == "GitHub"
    assert body["notes"] == ENTRY["notes"]
    assert "password" not in body  # passwords are never in the detail or list payloads

    listing = client.get("/api/entries").json()
    assert [e["id"] for e in listing] == [entry_id]
    assert "password" not in listing[0]

    assert client.get(f"/api/entries/{entry_id}").json()["username"] == "alice@example.com"
    assert client.get(f"/api/entries/{entry_id}/password").json()["password"] == ENTRY["password"]

    updated = client.put(
        f"/api/entries/{entry_id}",
        json={"password": "New-Passw0rd!-longer-value", "notes": None, "username": "alice2"},
    )
    assert updated.status_code == 200
    assert updated.json()["username"] == "alice2"
    assert updated.json()["notes"] is None
    assert client.get(f"/api/entries/{entry_id}/password").json()["password"] == "New-Passw0rd!-longer-value"
    assert client.get(f"/api/entries/{entry_id}").json()["site_name"] == "GitHub"  # untouched field kept

    assert client.delete(f"/api/entries/{entry_id}").status_code == 204
    assert client.get(f"/api/entries/{entry_id}").status_code == 404
    assert client.get("/api/entries").json() == []


def test_password_is_encrypted_at_rest(client):
    register_and_login(client, "alice")
    entry_id = client.post("/api/entries", json=ENTRY).json()["id"]

    with SessionLocal() as db:
        row = db.scalar(select(Entry).where(Entry.id == entry_id))
        assert row is not None
        assert ENTRY["password"].encode() not in row.password_ciphertext
        assert ENTRY["notes"].encode() not in row.notes_ciphertext


def test_search_filters_by_site_or_username(client):
    register_and_login(client, "alice")
    client.post("/api/entries", json={**ENTRY, "site_name": "GitHub"})
    client.post("/api/entries", json={**ENTRY, "site_name": "Bank", "username": "savings-user"})

    by_site = client.get("/api/entries", params={"q": "git"}).json()
    assert [e["site_name"] for e in by_site] == ["GitHub"]
    by_user = client.get("/api/entries", params={"q": "savings"}).json()
    assert [e["site_name"] for e in by_user] == ["Bank"]


def test_site_url_must_be_http_or_https(client):
    register_and_login(client, "alice")
    resp = client.post("/api/entries", json={**ENTRY, "site_url": "javascript:alert(1)"})
    assert resp.status_code == 422


# ---------- authorization (IDOR) ----------

def test_users_cannot_access_each_others_entries(client):
    register_and_login(client, "alice")
    entry_id = client.post("/api/entries", json=ENTRY).json()["id"]

    mallory = new_client()
    register_and_login(mallory, "mallory", password="another-strong-password-9")

    assert mallory.get("/api/entries").json() == []
    assert mallory.get(f"/api/entries/{entry_id}").status_code == 404
    assert mallory.get(f"/api/entries/{entry_id}/password").status_code == 404
    assert mallory.put(f"/api/entries/{entry_id}", json={"site_name": "pwned"}).status_code == 404
    assert mallory.delete(f"/api/entries/{entry_id}").status_code == 404

    # Owner's entry is untouched.
    assert client.get(f"/api/entries/{entry_id}").json()["site_name"] == "GitHub"


# ---------- transport and misc hardening ----------

def test_cross_origin_state_changing_request_is_blocked(client):
    register_and_login(client, "alice")
    resp = client.post(
        "/api/entries", json=ENTRY, headers={"Origin": "https://evil.example"}
    )
    assert resp.status_code == 403


def test_security_headers_are_present(client):
    resp = client.get("/api/health")
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["Cache-Control"] == "no-store"


def test_generator_endpoint(client):
    register_and_login(client, "alice")
    resp = client.get("/api/generate-password", params={"length": 32})
    assert resp.status_code == 200
    assert len(resp.json()["password"]) == 32
    assert client.get("/api/generate-password", params={"length": 2}).status_code == 422
