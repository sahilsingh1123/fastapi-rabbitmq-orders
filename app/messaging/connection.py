import asyncio
from typing import Optional

import aio_pika

from app.core.config import get_settings

settings = get_settings()


class RabbitMQConnectionManager:
    """
    Manages a single aio-pika connection and channel per process.
    Used by FastAPI app and can be reused by worker if needed.
    """

    def __init__(self) -> None:
        self._connection: Optional[aio_pika.RobustConnection] = None
        self._channel: Optional[aio_pika.RobustChannel] = None
        self._lock = asyncio.Lock()

    async def get_connection(self) -> aio_pika.RobustConnection:
        async with self._lock:
            if self._connection is None or self._connection.is_closed:
                self._connection = await aio_pika.connect_robust(
                    str(settings.RABBITMQ_URL)
                )
            return self._connection

    async def get_channel(self) -> aio_pika.RobustChannel:
        if self._channel and not self._channel.is_closed:
            return self._channel

        connection = await self.get_connection()
        self._channel = await connection.channel()
        return self._channel

    async def close(self) -> None:
        if self._channel and not self._channel.is_closed:
            await self._channel.close()
        if self._connection and not self._connection.is_closed:
            await self._connection.close()
        self._channel = None
        self._connection = None


rabbitmq_manager = RabbitMQConnectionManager()
