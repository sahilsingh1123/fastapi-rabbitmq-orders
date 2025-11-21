from fastapi import APIRouter

health_router = APIRouter(tags=["health"])


@health_router.get("/health")
async def health_check() -> dict:
    # In a more advanced setup, we might ping DB and RabbitMQ here.
    return {"status": "ok"}
