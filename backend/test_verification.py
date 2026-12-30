from helpers import auth, register, token_for
from mailer import MailError


def capture_mail(monkeypatch):
    sent = []
    monkeypatch.setattr("routes.send_email", lambda to, subject, body: sent.append((to, subject, body)))
    return sent


def test_signup_sends_a_verification_email_and_starts_unverified(client, monkeypatch):
    sent = capture_mail(monkeypatch)
    res = register(client, verify=False)
    assert res.status_code == 201
    assert len(sent) == 1
    to, _subject, body = sent[0]
    assert to == "owner@example.com" and "/verify?token=" in body
    me = client.get("/api/auth/me", headers=auth(res)).get_json()
    assert me == {"email": "owner@example.com", "email_verified": False}


def test_unverified_owner_can_set_up_but_not_draft_replies(client):
    headers = auth(register(client, verify=False))
    assert client.put("/api/business", json={"hours": "9-5"}, headers=headers).status_code == 200
    assert client.post("/api/faqs", json={"question": "Q?", "answer": "A"}, headers=headers).status_code == 201
    blocked = client.post("/api/enquiries", json={"customer_message": "Hello"}, headers=headers)
    assert blocked.status_code == 403
    assert "verify your email" in blocked.get_json()["error"].lower()


def test_verifying_unlocks_replies(client):
    headers = auth(register(client, verify=False))
    ok = client.post("/api/auth/verify-email", json={"token": token_for(client, "owner@example.com")})
    assert ok.status_code == 200
    assert client.get("/api/auth/me", headers=headers).get_json()["email_verified"] is True
    assert client.post("/api/enquiries", json={"customer_message": "Hello"}, headers=headers).status_code == 201


def test_bad_and_expired_tokens_are_rejected(client, monkeypatch):
    register(client, verify=False)
    assert client.post("/api/auth/verify-email", json={"token": "garbage"}).status_code == 400
    assert client.post("/api/auth/verify-email", json={}).status_code == 400
    token = token_for(client, "owner@example.com")
    monkeypatch.setattr("routes.VERIFY_MAX_AGE", -1)
    expired = client.post("/api/auth/verify-email", json={"token": token})
    assert expired.status_code == 400 and "expired" in expired.get_json()["error"].lower()


def test_resend_has_a_cooldown(client, monkeypatch):
    sent = capture_mail(monkeypatch)
    headers = auth(register(client, verify=False))
    assert client.post("/api/auth/resend-verification", headers=headers).status_code == 429  # just sent at signup
    client.application.config["VERIFICATION_COOLDOWN_SECONDS"] = 0
    assert client.post("/api/auth/resend-verification", headers=headers).status_code == 200
    assert len(sent) == 2


def test_resend_for_a_verified_owner_is_rejected(client):
    headers = auth(register(client))
    assert client.post("/api/auth/resend-verification", headers=headers).status_code == 409


def test_signup_still_works_if_the_email_cannot_be_sent(client, monkeypatch):
    def boom(*args, **kwargs):
        raise MailError("Could not send the email right now.")

    monkeypatch.setattr("routes.send_email", boom)
    res = register(client, verify=False)
    assert res.status_code == 201 and "warning" in res.get_json()
