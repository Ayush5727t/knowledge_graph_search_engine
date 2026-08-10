import uuid

import pytest

pytestmark = pytest.mark.asyncio


async def test_register_and_login(client):
    r = await client.post(
        "/api/v1/auth/register",
        json={"name": "Ayush", "email": "ayush@example.com", "password": "secret123"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "ayush@example.com"
    assert "id" in body
    assert "password" not in body and "hashed_password" not in body

    r = await client.post(
        "/api/v1/auth/login", data={"username": "ayush@example.com", "password": "secret123"}
    )
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


async def test_duplicate_email_rejected(client):
    payload = {"name": "A", "email": "dup@example.com", "password": "secret123"}
    r1 = await client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201
    r2 = await client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409


async def test_wrong_password_rejected(client):
    await client.post(
        "/api/v1/auth/register",
        json={"name": "A", "email": "wrongpw@example.com", "password": "correct123"},
    )
    r = await client.post(
        "/api/v1/auth/login", data={"username": "wrongpw@example.com", "password": "incorrect"}
    )
    assert r.status_code == 401


async def test_protected_route_requires_token(authed_client):
    client, user_id, _headers = authed_client
    r = await client.get(f"/api/v1/users/{user_id}")
    assert r.status_code == 401


async def test_protected_route_with_valid_token(authed_client):
    client, user_id, headers = authed_client
    r = await client.get(f"/api/v1/users/{user_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["id"] == user_id


async def test_cannot_access_other_users_data(authed_client):
    client, _user_id, headers = authed_client
    other_id = str(uuid.uuid4())
    r = await client.get(f"/api/v1/users/{other_id}", headers=headers)
    assert r.status_code == 403


async def test_invalid_token_rejected(authed_client):
    client, user_id, _headers = authed_client
    r = await client.get(f"/api/v1/users/{user_id}", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


async def test_login_rate_limited_after_repeated_attempts(client):
    await client.post(
        "/api/v1/auth/register",
        json={"name": "RateTest", "email": "ratelimit@example.com", "password": "correct-password"},
    )

    # Login route is limited to 5/minute (see app/api/routes/auth.py).
    # Fire wrong-password attempts — the first 5 should 401, the 6th
    # should be blocked with 429 before even reaching the auth logic.
    statuses = []
    for _ in range(6):
        r = await client.post(
            "/api/v1/auth/login",
            data={"username": "ratelimit@example.com", "password": "wrong-password"},
        )
        statuses.append(r.status_code)

    assert statuses[:5] == [401] * 5
    assert statuses[5] == 429


async def test_register_rate_limited_after_repeated_attempts(client):
    # Register route is limited to 10/minute.
    statuses = []
    for i in range(11):
        r = await client.post(
            "/api/v1/auth/register",
            json={"name": "Bot", "email": f"bot{i}@example.com", "password": "password123"},
        )
        statuses.append(r.status_code)

    assert statuses[:10] == [201] * 10
    assert statuses[10] == 429
