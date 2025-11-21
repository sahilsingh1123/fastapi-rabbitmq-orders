from functools import lru_cache
from pydantic import BaseSettings, AnyUrl


class Settings(BaseSettings):
    # FastAPI
    APP_NAME: str = "Order Service"
    API_V1_PREFIX: str = "/api/v1"

    # Database (SQLite for simplicity)
    DATABASE_URL: str = "sqlite:///./orders.db"

    # RabbitMQ
    RABBITMQ_URL: AnyUrl = "amqp://guest:guest@rabbitmq:5672/"
    RABBITMQ_EXCHANGE_NAME: str = "orders.events"
    RABBITMQ_EXCHANGE_TYPE: str = "topic"

    # Queues & routing keys
    PAYMENTS_PROCESS_QUEUE: str = "payments.process.q"
    PAYMENTS_RETRY_QUEUE: str = "payments.retry.q"
    PAYMENTS_DLQ: str = "payments.dlq.q"

    ROUTING_KEY_ORDER_CREATED: str = "order.created"

    # Retry / DLQ settings
    MAX_RETRIES: int = 3
    # base delay in ms for retry queue TTL
    RETRY_BASE_DELAY_MS: int = 5000

    # Consumer settings
    CONSUMER_PREFETCH_COUNT: int = 10

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
