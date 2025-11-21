import asyncio
import logging

from app.core.database import init_db
from app.core.logging import configure_logging
from worker.consumer import setup_rabbitmq_topology, start_consumers


async def main() -> None:
    configure_logging()
    logger = logging.getLogger(__name__)
    logger.info("Worker starting up. Initializing DB and RabbitMQ topology.")
    init_db()
    await setup_rabbitmq_topology()
    await start_consumers()


if __name__ == "__main__":
    asyncio.run(main())
