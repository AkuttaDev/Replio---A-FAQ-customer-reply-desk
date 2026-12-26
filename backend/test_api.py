from helpers import auth, register


def test_register_and_login(client):
    assert register(client).status_code == 201
    res = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "password123"})
    assert res.status_code == 200 and "token" in res.get_json()


def test_bad_login_and_validation(client):
    register(client)
    bad = client.post("/api/auth/login", json={"email": "owner@example.com", "password": "wrong"})
    assert bad.status_code == 401
    short = client.post("/api/auth/register", json={"email": "a@b.co", "password": "123", "business_name": "X"})
    assert short.status_code == 400
    assert register(client).status_code == 409  # duplicate email


def test_routes_require_login(client):
    assert client.get("/api/faqs").status_code == 401
    assert client.get("/api/business").status_code == 401


def test_faq_crud(client):
    headers = auth(register(client))
    created = client.post("/api/faqs", json={"question": "Open Sunday?", "answer": "No, closed."}, headers=headers)
    assert created.status_code == 201
    faq_id = created.get_json()["id"]
    updated = client.put(f"/api/faqs/{faq_id}", json={"answer": "Open 12-4pm."}, headers=headers)
    assert updated.get_json()["answer"] == "Open 12-4pm."
    assert client.delete(f"/api/faqs/{faq_id}", headers=headers).status_code == 204
    assert client.get("/api/faqs", headers=headers).get_json() == []


def test_owners_cannot_touch_each_others_data(client):
    a = auth(register(client, "a@example.com", "Shop A"))
    b = auth(register(client, "b@example.com", "Shop B"))
    faq_id = client.post("/api/faqs", json={"question": "Q", "answer": "A"}, headers=a).get_json()["id"]

    assert client.get("/api/faqs", headers=b).get_json() == []
    assert client.put(f"/api/faqs/{faq_id}", json={"answer": "hacked"}, headers=b).status_code == 404
    assert client.delete(f"/api/faqs/{faq_id}", headers=b).status_code == 404
    assert client.get("/api/business", headers=b).get_json()["name"] == "Shop B"


def test_business_update_validates_tone(client):
    headers = auth(register(client))
    ok = client.put("/api/business", json={"hours": "Mon-Sat 8-5", "tone": "formal"}, headers=headers)
    assert ok.get_json()["tone"] == "formal"
    assert client.put("/api/business", json={"tone": "rude"}, headers=headers).status_code == 400
