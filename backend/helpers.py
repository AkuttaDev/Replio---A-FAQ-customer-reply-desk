def register(client, email="owner@example.com", name="Ama's Shop"):
    return client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "business_name": name},
    )


def auth(res):
    return {"Authorization": "Bearer " + res.get_json()["token"]}
