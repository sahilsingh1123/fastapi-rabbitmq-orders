from typing import Optional

from sqlalchemy.orm import Session

from app.models.db_models import Order, OrderStatus


def create_order(db: Session, *, user_email: str, amount: float) -> Order:
    order = Order(user_email=user_email, amount=amount, status=OrderStatus.PENDING)
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_order_by_id(db: Session, order_id: int) -> Optional[Order]:
    return db.query(Order).filter(Order.id == order_id).first()


def update_order_status(
    db: Session, order_id: int, status: OrderStatus
) -> Optional[Order]:
    order = get_order_by_id(db, order_id)
    if not order:
        return None

    order.status = status
    db.commit()
    db.refresh(order)
    return order
