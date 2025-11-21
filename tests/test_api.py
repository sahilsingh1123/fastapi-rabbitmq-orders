from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_order_validation_error():
    # amount must be > 0, so this should fail
    resp = client.post(
        "/api/v1/orders/",
        json={"user_email": "user@example.com", "amount": 0},
    )
    assert resp.status_code == 422


def test_create_order_success(monkeypatch):
    # Monkeypatch the event publisher to avoid real RabbitMQ in unit tests
    async def fake_publish_order_created(event):
        return None

    from app.messaging import producer

    monkeypatch.setattr(
        producer.event_publisher, "publish_order_created", fake_publish_order_created
    )

    resp = client.post(
        "/api/v1/orders/",
        json={"user_email": "user@example.com", "amount": 10.0},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user_email"] == "user@example.com"
    assert data["amount"] == 10.0
    assert data["status"] == "PENDING"
