"""Registration, login and token checks, including negative cases."""
import jwt

from app.config import JWT_ALGORITHM


def test_register_returns_user_without_password(client):
    r = client.post("/auth/register", json={"email": "new@example.com", "password": "password123"})
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "new@example.com"
    assert body["role"] == "user"
    assert "password" not in body and "hashed_password" not in body


def test_register_duplicate_email_is_409(client):
    payload = {"email": "dup@example.com", "password": "password123"}
    client.post("/auth/register", json=payload)
    r = client.post("/auth/register", json={**payload, "email": "DUP@example.com"})
    assert r.status_code == 409


def test_register_rejects_bad_email_and_short_password(client):
    assert client.post("/auth/register", json={"email": "not-an-email", "password": "password123"}).status_code == 422
    assert client.post("/auth/register", json={"email": "a@example.com", "password": "short"}).status_code == 422


def test_admin_email_gets_admin_role(client):
    r = client.post("/auth/register", json={"email": "admin@example.com", "password": "password123"})
    assert r.json()["role"] == "admin"


def test_login_success_and_me(client, alice):
    r = client.get("/auth/me", headers=alice)
    assert r.status_code == 200
    assert r.json()["email"] == "alice@example.com"


def test_login_wrong_password_and_unknown_user_give_same_error(client, alice):
    wrong_pw = client.post("/auth/login", data={"username": "alice@example.com", "password": "wrongpass1"})
    no_user = client.post("/auth/login", data={"username": "ghost@example.com", "password": "wrongpass1"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json()


def test_protected_route_needs_token(client):
    assert client.get("/tasks").status_code == 401


def test_tampered_or_forged_token_is_rejected(client, alice):
    forged = jwt.encode({"sub": "1"}, "an-attacker-guessed-secret-of-decent-length-000", algorithm=JWT_ALGORITHM)
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
