from app.core.config import get_settings

settings = get_settings()

RETRY_HEADER = "x-retry-count"


def get_retry_count(headers: dict | None) -> int:
    if not headers:
        return 0
    value = headers.get(RETRY_HEADER)
    if value is None:
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def next_retry_delay_ms(retry_count: int) -> int:
    """
    Exponential backoff for retry delays.
    In real systems this might be capped.
    """
    return settings.RETRY_BASE_DELAY_MS * (2 ** (retry_count - 1))
