from helpers import auth, register


def change(client, headers, current, new):
    return client.post(
        "/api/auth/change-password",
        json={"current_password": current, "new_password": new},
        headers=headers,
    )


def test_change_password(client):
    headers = auth(register(client))
    assert change(client, headers, "password123", "newpassword456").status_code == 200
    old = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "password123"})
    new = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "newpassword456"})
    assert old.status_code == 401 and new.status_code == 200


def test_change_password_rejects_bad_input(client):
    headers = auth(register(client))
    assert change(client, headers, "wrong-password", "newpassword456").status_code == 400  # not 401
    assert change(client, headers, "password123", "short").status_code == 400
    assert change(client, headers, "password123", "password123").status_code == 400


def test_change_password_requires_login(client):
    assert client.post("/api/auth/change-password", json={}).status_code == 401
