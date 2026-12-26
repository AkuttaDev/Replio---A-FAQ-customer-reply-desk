import pytest

from app import create_app


@pytest.fixture(autouse=True)
def mock_ai(monkeypatch):
    monkeypatch.setenv("AI_MOCK_MODE", "true")


@pytest.fixture()
def client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "JWT_SECRET_KEY": "test-secret-key-that-is-long-enough-123456",
        }
    )
    with app.test_client() as c:
        yield c
