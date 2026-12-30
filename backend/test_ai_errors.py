import logging

import pytest
import requests

from ai import AIError, _call_openrouter


class FakeResponse:
    def __init__(self, status=200, body=None):
        self.status_code = status
        self.ok = status < 400
        self._body = body
        self.text = str(body)

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


@pytest.fixture(autouse=True)
def real_ai_settings(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-secret-key-123")
    monkeypatch.setenv("OPENROUTER_MODEL", "some/model")


def call_with(monkeypatch, caplog, response=None, error=None):
    def fake_post(*args, **kwargs):
        if error:
            raise error
        return response

    monkeypatch.setattr("ai.requests.post", fake_post)
    with caplog.at_level(logging.WARNING, logger="replio.ai"):
        with pytest.raises(AIError) as exc:
            _call_openrouter("system", "hello")
    assert "unavailable" in str(exc.value)  # generic message for the customer
    assert "sk-or-secret-key-123" not in caplog.text  # the key is never logged
    return caplog.text


def test_http_errors_are_logged_with_the_providers_reason(monkeypatch, caplog):
    log = call_with(monkeypatch, caplog, FakeResponse(401, {"error": {"message": "No auth credentials found"}}))
    assert "401" in log and "No auth credentials found" in log and "some/model" in log


def test_network_failures_are_logged(monkeypatch, caplog):
    log = call_with(monkeypatch, caplog, error=requests.Timeout("timed out"))
    assert "Timeout" in log


def test_a_200_with_an_error_body_is_logged(monkeypatch, caplog):
    log = call_with(monkeypatch, caplog, FakeResponse(200, {"error": {"message": "Provider returned error"}}))
    assert "unexpected reply" in log and "Provider returned error" in log


def test_a_good_reply_is_parsed(monkeypatch):
    body = {"choices": [{"message": {"content": '{"reply": "Hi!", "needs_owner": false}'}}]}
    monkeypatch.setattr("ai.requests.post", lambda *a, **k: FakeResponse(200, body))
    assert _call_openrouter("system", "hello") == {"reply": "Hi!", "needs_owner": False}
