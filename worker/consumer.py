import asyncio
import logging

import aio_pika
from aio_pika import ExchangeType

from app.core.config import get_settings
from app.messaging.connection import rabbitmq_manager
from worker.handlers import handle_order_created

logger = logging.getLogger(__name__)
settings = get_settings()


async def setup_rabbitmq_topology() -> None:
    """
    Declare exchanges and queues with their bindings.

    - Topic exchange: orders.events
    - payments.process.q: bound to 'order.created'
    - payments.retry.q: TTL-based retry queue, DLX back to main process queue
    - payments.dlq.q: dead-letter queue for failed messages
    """
    channel = await rabbitmq_manager.get_channel()

    # Exchange for domain events
    exchange = await channel.declare_exchange(
        settings.RABBITMQ_EXCHANGE_NAME,
        ExchangeType.TOPIC,
        durable=True,
    )

    # Main processing queue
    process_queue = await channel.declare_queue(
        settings.PAYMENTS_PROCESS_QUEUE,
        durable=True,
    )
    await process_queue.bind(exchange, routing_key=settings.ROUTING_KEY_ORDER_CREATED)

    # Retry queue: messages here have TTL and are dead-lettered back to process queue
    retry_delay_ms = (
        settings.RETRY_BASE_DELAY_MS
    )  # initial TTL; we still track retry counts in headers
    await channel.declare_queue(
        settings.PAYMENTS_RETRY_QUEUE,
        durable=True,
        arguments={
            # After TTL expires, message is dead-lettered to default exchange with routing_key=payments.process.q
            "x-message-ttl": retry_delay_ms,
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": settings.PAYMENTS_PROCESS_QUEUE,
        },
    )

    # DLQ for messages that exhausted retries or are malformed
    await channel.declare_queue(
        settings.PAYMENTS_DLQ,
        durable=True,
    )

    logger.info("RabbitMQ topology set up complete.")


async def start_consumers() -> None:
    channel = await rabbitmq_manager.get_channel()

    # QoS: prefetch to control load and avoid overloading workers
    await channel.set_qos(prefetch_count=settings.CONSUMER_PREFETCH_COUNT)

    process_queue = await channel.declare_queue(
        settings.PAYMENTS_PROCESS_QUEUE,
        durable=True,
    )

    await process_queue.consume(handle_order_created)

    logger.info("Consumer started. Listening on %s...", settings.PAYMENTS_PROCESS_QUEUE)

    # Block forever
    await asyncio.Future()
