import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes_health import health_router as health_router
from app.api.routes_orders import order_router as orders_router
from app.core.config import get_settings
from app.core.database import init_db
from app.core.logging import configure_logging
from app.messaging.connection import rabbitmq_manager

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger = logging.getLogger(__name__)
    logger.info("Application startup: initializing DB and RabbitMQ connection.")
    init_db()
    # Warm-up connection & channel
    await rabbitmq_manager.get_channel()
    
    yield  # The application runs here
    
    # Shutdown
    logger.info("Application shutdown: closing RabbitMQ connection.")
    await rabbitmq_manager.close()


def create_app() -> FastAPI:
    configure_logging()
    logger = logging.getLogger(__name__)

    app = FastAPI(
        title=settings.APP_NAME,
        lifespan=lifespan
    )

    # Routers
    app.include_router(health_router)
    app.include_router(orders_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
