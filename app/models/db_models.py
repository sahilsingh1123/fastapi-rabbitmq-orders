import datetime as dt
import uuid

from sqlalchemy import Column, String, Integer, DateTime, Float, Enum, UniqueConstraint
from sqlalchemy.orm import declarative_base

from app.core.database import Base

import enum


class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"


class Order(Base):  # type: ignore
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(36), unique=True, default=lambda: str(uuid.uuid4()))
    user_email = Column(String(255), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)


class ProcessedMessage(Base):  # type: ignore
    """
    Used by workers to achieve idempotency.
    If message_id is already present, we skip processing.
    """

    __tablename__ = "processed_messages"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String(64), nullable=False, unique=True)
    processed_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)

    __table_args__ = (UniqueConstraint("message_id", name="uq_message_id"),)
