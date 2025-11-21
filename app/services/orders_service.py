from sqlalchemy.orm import Session

from app.messaging.events import OrderCreatedEvent
from app.models.db_models import Order
from app.repositories.orders_repo import create_order, get_order_by_id


async def create_order_with_event(
    db: Session,
    *,
    user_email: str,
    amount: float,
) -> Order:
    """
    Create an order in DB and return it.
    The caller is responsible for publishing the event.
    """
    order = create_order(db, user_email=user_email, amount=amount)
    return order


def get_order(db: Session, order_id: int) -> Order | None:
    return get_order_by_id(db, order_id)


def build_order_created_event(order: Order) -> OrderCreatedEvent:
    return OrderCreatedEvent(
        order_id=order.id,
        external_id=order.external_id,
        user_email=order.user_email,
        amount=order.amount,
        created_at=order.created_at,
    )
