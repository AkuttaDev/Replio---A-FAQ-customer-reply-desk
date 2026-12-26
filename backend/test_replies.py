import pytest

from ai import AIError, parse_ai_json
from helpers import auth, register


def setup_shop(client):
    headers = auth(register(client))
    client.put("/api/business", json={"hours": "Mon-Sat 8am-5pm", "tone": "friendly"}, headers=headers)
    client.post(
        "/api/faqs",
        json={"question": "Do you offer delivery?", "answer": "Yes, delivery within town costs 15."},
        headers=headers,
    )
    return headers


def ask(client, headers, message):
    return client.post("/api/enquiries", json={"customer_message": message}, headers=headers)


def test_known_question_is_answered_from_the_faq(client):
    headers = setup_shop(client)
    body = ask(client, headers, "Do you offer delivery to my area?").get_json()
    assert body["status"] == "Pending"
    assert "delivery within town costs 15" in body["ai_reply"].lower()


def test_opening_hours_come_from_the_business_profile(client):
    headers = setup_shop(client)
    body = ask(client, headers, "What time do you open?").get_json()
    assert body["status"] == "Pending"
    assert "Mon-Sat 8am-5pm" in body["ai_reply"]


def test_unknown_question_is_flagged_not_guessed(client):
    headers = setup_shop(client)
    body = ask(client, headers, "Can I pay by installment?").get_json()
    assert body["status"] == "Flagged"
    assert "get back to you" in body["ai_reply"].lower()
    assert "15" not in body["ai_reply"]


def test_owner_answer_is_saved_and_reused_for_similar_enquiries(client):
    headers = setup_shop(client)
    flagged = ask(client, headers, "Can I pay by installment?").get_json()

    res = client.post(
        f"/api/enquiries/{flagged['id']}/answer",
        json={"answer": "Yes, you can split payment into two installments.",
              "question": "Do you accept installment payments?"},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.get_json()["status"] == "Pending"  # reply drafted, owner still reviews it
    assert "two installments" in res.get_json()["ai_reply"]

    faqs = client.get("/api/faqs", headers=headers).get_json()
    assert any(f["source"] == "flagged" for f in faqs)

    later = ask(client, headers, "Is paying in installments possible?").get_json()
    assert later["status"] == "Pending"
    assert "two installments" in later["ai_reply"]


def test_owner_can_edit_and_mark_answered(client):
    headers = setup_shop(client)
    enquiry = ask(client, headers, "Do you offer delivery?").get_json()
    url = f"/api/enquiries/{enquiry['id']}"

    edited = client.patch(url, json={"reply": "Edited by the owner.", "status": "Answered"}, headers=headers)
    assert edited.status_code == 200
    body = edited.get_json()
    assert body["ai_reply"] == "Edited by the owner."
    assert body["status"] == "Answered" and body["resolved_at"]

    assert client.patch(url, json={"status": "Flagged"}, headers=headers).status_code == 400
    assert client.post(url + "/regenerate", headers=headers).status_code == 409


def test_owners_cannot_see_each_others_enquiries(client):
    mine = setup_shop(client)
    other = auth(register(client, "b@example.com", "Shop B"))
    enquiry = ask(client, mine, "Do you offer delivery?").get_json()
    url = f"/api/enquiries/{enquiry['id']}"

    assert client.get("/api/enquiries", headers=other).get_json() == []
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, json={"reply": "x"}, headers=other).status_code == 404
    assert client.post(url + "/answer", json={"answer": "x"}, headers=other).status_code == 404
    assert client.post(url + "/regenerate", headers=other).status_code == 404


def test_dashboard_counts_by_status(client):
    headers = setup_shop(client)
    ask(client, headers, "Do you offer delivery?")
    ask(client, headers, "Can I pay by installment?")
    body = client.get("/api/dashboard", headers=headers).get_json()
    assert body == {"total": 2, "by_status": {"Pending": 1, "Answered": 0, "Flagged": 1}}


def test_ai_failure_still_saves_the_enquiry(client, monkeypatch):
    headers = setup_shop(client)

    def boom(*args, **kwargs):
        raise AIError("The AI service is unavailable right now.")

    monkeypatch.setattr("routes.generate_reply", boom)
    res = ask(client, headers, "Do you offer delivery?")
    body = res.get_json()
    assert res.status_code == 201
    assert body["status"] == "Pending" and body["ai_reply"] is None and "warning" in body
    assert len(client.get("/api/enquiries", headers=headers).get_json()) == 1


def test_parse_ai_json():
    ok = parse_ai_json('```json\n{"reply": "Hello!", "needs_owner": false}\n```')
    assert ok == {"reply": "Hello!", "needs_owner": False}
    assert parse_ai_json('Sure: {"reply": "Hi"}')["needs_owner"] is True  # missing flag -> play safe
    with pytest.raises(AIError):
        parse_ai_json("not json at all")
