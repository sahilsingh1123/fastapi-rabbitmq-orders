import json
import logging
from typing import Any

from aio_pika import Message, DeliveryMode, ExchangeType

from app.core.config import get_settings
from app.messaging.connection import rabbitmq_manager
from app.messaging.events import OrderCreatedEvent

logger = logging.getLogger(__name__)
settings = get_settings()


class EventPublisher:
    """
    Produces/publishes events to RabbitMQ.
    """

    async def _get_exchange(self):
        channel = await rabbitmq_manager.get_channel()
        exchange = await channel.declare_exchange(
            settings.RABBITMQ_EXCHANGE_NAME,
            type=ExchangeType.TOPIC,
            durable=True,
        )
        return exchange

    async def publish(
        self,
        routing_key: str,
        payload: dict[str, Any],
        headers: dict[str, Any] | None = None,
    ) -> None:
        exchange = await self._get_exchange()
        body = json.dumps(payload).encode("utf-8")

        message = Message(
            body=body,
            delivery_mode=DeliveryMode.PERSISTENT,  # persistent messages
            headers=headers or {},
            content_type="application/json",
        )

        await exchange.publish(message, routing_key=routing_key)
        logger.info(
            "Published message with routing_key=%s, headers=%s", routing_key, headers
        )

    async def publish_order_created(self, event: OrderCreatedEvent) -> None:
        """
        High-level helper for order.created events.
        """
        await self.publish(
            routing_key=settings.ROUTING_KEY_ORDER_CREATED,
            payload=event.model_dump(),
        )


event_publisher = EventPublisher()
