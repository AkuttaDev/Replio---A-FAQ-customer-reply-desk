def token_for(client, email):
    """A valid verification token for an existing user (what the email link carries)."""
    from models import User
    from routes import verification_token

    with client.application.app_context():
        return verification_token(User.query.filter_by(email=email).first())


def register(client, email="owner@example.com", name="Ama's Shop", verify=True):
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "business_name": name},
    )
    if verify and res.status_code == 201:
        client.post("/api/auth/verify-email", json={"token": token_for(client, email)})
    return res


def auth(res):
    return {"Authorization": "Bearer " + res.get_json()["token"]}
