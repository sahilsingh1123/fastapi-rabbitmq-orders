from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.messaging.producer import event_publisher
from app.services.orders_service import (
    create_order_with_event,
    get_order,
    build_order_created_event,
)

order_router = APIRouter(prefix="/orders", tags=["orders"])


class CreateOrderRequest(BaseModel):
    user_email: EmailStr
    amount: float = Field(gt=0, description="Order amount must be positive.")


class OrderResponse(BaseModel):
    id: int
    external_id: str
    user_email: EmailStr
    amount: float
    status: str

    class Config:
        orm_mode = True


@order_router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order_endpoint(
    payload: CreateOrderRequest,
    db: Session = Depends(get_db),
) -> Any:
    """
    Create an order and publish an order.created event to RabbitMQ.
    """
    order = await create_order_with_event(
        db, user_email=payload.user_email, amount=payload.amount
    )

    # Build event and publish asynchronously
    event = build_order_created_event(order)
    await event_publisher.publish_order_created(event)

    return order


@order_router.get("/{order_id}", response_model=OrderResponse)
def get_order_endpoint(
    order_id: int,
    db: Session = Depends(get_db),
) -> Any:
    order = get_order(db, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )
    return order
