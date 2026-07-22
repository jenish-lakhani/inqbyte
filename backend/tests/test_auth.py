"""Tests for user registration and login."""


def test_register_new_user_succeeds(client):
    response = client.post("/api/auth/register", json={
        "email": "jane@example.com", "password": "secret123"
    })
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "jane@example.com"
    assert "password" not in body
    assert body["is_admin"] is False


def test_register_duplicate_email_fails(client):
    payload = {"email": "dupe@example.com", "password": "secret123"}
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 400


def test_register_short_password_is_rejected(client):
    response = client.post("/api/auth/register", json={
        "email": "short@example.com", "password": "123"
    })
    assert response.status_code == 422


def test_login_with_correct_credentials_returns_token(client):
    client.post("/api/auth/register", json={"email": "log@example.com", "password": "secret123"})
    response = client.post("/api/auth/login", json={"email": "log@example.com", "password": "secret123"})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) > 0


def test_login_with_wrong_password_fails(client):
    client.post("/api/auth/register", json={"email": "wrong@example.com", "password": "secret123"})
    response = client.post("/api/auth/login", json={"email": "wrong@example.com", "password": "nope"})
    assert response.status_code == 401


def test_login_with_unknown_email_fails(client):
    response = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "secret123"})
    assert response.status_code == 401
