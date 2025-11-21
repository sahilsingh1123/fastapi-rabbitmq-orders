import json
import logging
from typing import Any

from aio_pika.abc import AbstractIncomingMessage
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.messaging.events import OrderCreatedEvent
from app.messaging.retry import get_retry_count, RETRY_HEADER, next_retry_delay_ms
from app.models.db_models import ProcessedMessage, OrderStatus
from app.repositories.orders_repo import update_order_status

logger = logging.getLogger(__name__)
settings = get_settings()


def _get_db() -> Session:
    return SessionLocal()


def mark_message_processed(db: Session, message_id: str) -> bool:
    """
    Returns True if message_id was not seen before.
    Returns False if it's a duplicate.
    """
    existing = (
        db.query(ProcessedMessage)
        .filter(ProcessedMessage.message_id == message_id)
        .one_or_none()
    )
    if existing:
        return False

    pm = ProcessedMessage(message_id=message_id)
    db.add(pm)
    db.commit()
    return True


async def handle_order_created(message: AbstractIncomingMessage) -> None:
    """
    Core business logic for order.created messages.
    This function:
    - Ensures idempotency via ProcessedMessage.
    - Simulates payment.
    - Updates order status.
    - Applies retry & DLQ behavior depending on outcome.
    """
    async with message.process(requeue=False):
        try:
            payload: dict[str, Any] = json.loads(message.body)
            event = OrderCreatedEvent(**payload)
        except Exception as exc:  # malformed message
            logger.exception(
                "Failed to parse message, sending to DLQ directly: %s", exc
            )
            await _send_to_dlq(message)
            return

        headers = dict(message.headers or {})
        retry_count = get_retry_count(headers)
        logger.info(
            "Handling order.created message_id=%s retry_count=%s",
            event.message_id,
            retry_count,
        )

        db = _get_db()
        try:
            # Idempotency check
            if not mark_message_processed(db, event.message_id):
                logger.info(
                    "Duplicate message_id=%s, skipping processing.", event.message_id
                )
                return

            # Simulate payment (here we always succeed; in real life call payment gateway)
            payment_success = True

            if payment_success:
                order = update_order_status(
                    db, order_id=event.order_id, status=OrderStatus.PAID
                )
                logger.info(
                    "Payment processed. Order id=%s marked as PAID.", event.order_id
                )
                return

            # If failure, we trigger retry logic below
        except Exception as exc:
            logger.exception("Error during payment processing: %s", exc)

        # Something went wrong (business or technical error)
        if retry_count >= settings.MAX_RETRIES:
            logger.error(
                "Max retries reached for message_id=%s. Sending to DLQ.",
                event.message_id,
            )
            await _send_to_dlq(message)
        else:
            await _retry_message(message, retry_count + 1)


async def _retry_message(
    message: AbstractIncomingMessage, new_retry_count: int
) -> None:
    """
    Send message to retry queue with incremented retry count and appropriate delay (TTL).
    """
    from app.messaging.connection import (
        rabbitmq_manager,
    )  # lazy import to reuse connection

    channel = await rabbitmq_manager.get_channel()

    # Re-publish to retry queue, which has a TTL and DLX back to the main process queue
    payload = message.body
    headers = dict(message.headers or {})
    headers[RETRY_HEADER] = new_retry_count

    delay_ms = next_retry_delay_ms(new_retry_count)
    logger.info(
        "Scheduling retry #%s in %s ms for headers=%s",
        new_retry_count,
        delay_ms,
        headers,
    )

    await channel.default_exchange.publish(
        message.message.__class__(
            body=payload,
            headers=headers,
            delivery_mode=message.delivery_mode,
            content_type=message.content_type,
        ),
        routing_key=settings.PAYMENTS_RETRY_QUEUE,
    )


async def _send_to_dlq(message: AbstractIncomingMessage) -> None:
    """
    Send message to DLQ for later inspection.
    """
    from app.messaging.connection import rabbitmq_manager  # lazy import

    channel = await rabbitmq_manager.get_channel()
    await channel.default_exchange.publish(
        message.message.__class__(
            body=message.body,
            headers=message.headers,
            delivery_mode=message.delivery_mode,
            content_type=message.content_type,
        ),
        routing_key=settings.PAYMENTS_DLQ,
    )
    logger.info("Message sent to DLQ.")
