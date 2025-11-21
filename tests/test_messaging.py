import json

from app.messaging.events import OrderCreatedEvent


def test_order_created_event_serialization():
    event = OrderCreatedEvent(
        order_id=1,
        external_id="ext-123",
        user_email="user@example.com",
        amount=10.5,
        created_at="2024-01-01T00:00:00Z",
    )
    payload = event.dict()
    body = json.dumps(payload)
    parsed = json.loads(body)
    assert parsed["order_id"] == 1
    assert parsed["external_id"] == "ext-123"
