import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class OrderCreatedEvent(BaseModel):
    """
    Event payload published when an order is created.
    """

    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    order_id: int
    external_id: str
    user_email: str
    amount: float
    created_at: datetime


class PaymentResultEvent(BaseModel):
    """
    Example of how we could publish additional events (not fully wired here).
    """

    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    order_id: int
    success: bool
    reason: str | None = None
