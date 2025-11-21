# FastAPI + RabbitMQ Order Processing System

## Overview

This project is a **production-style backend** that demonstrates:

- A **FastAPI** HTTP API for managing orders.
- **RabbitMQ** as a message broker for asynchronous processing.
- A **worker service** that processes payments in the background.
- Realistic RabbitMQ patterns:
  - Topic exchange (`orders.events`)
  - Durable queues & persistent messages
  - Retry with TTL + DLX
  - Dead-letter queues (DLQ)
  - Idempotent consumers
  - Consumer QoS / prefetch

## High-Level Architecture

1. **FastAPI (`api` service)**  
   - Exposes endpoints:
     - `POST /api/v1/orders/` – create an order
     - `GET /api/v1/orders/{id}` – fetch order status
     - `GET /health` – health check
   - Persists orders in **SQLite**.
   - Publishes `order.created` events to RabbitMQ via `orders.events` topic exchange.

2. **Worker (`worker` service)**  
   - Consumes messages from `payments.process.q` queue.
   - For each `order.created` event:
     - Ensures the message is **idempotently** processed.
     - Simulates payment processing.
     - Updates order status to `PAID` (or would mark `FAILED` in real life).
   - If processing fails:
     - Uses **retry queue** `payments.retry.q` with TTL & DLX back to the main queue.
     - After `MAX_RETRIES` attempts, sends message to **DLQ** `payments.dlq.q`.

3. **RabbitMQ**
   - Topic exchange: `orders.events`.
   - Routing key: `order.created`.
   - Durable queues: `payments.process.q`, `payments.retry.q`, `payments.dlq.q`.
   - Persistent messages for reliability.

## RabbitMQ Patterns Demonstrated

- **Exchanges, Queues, Bindings**
  - Topic exchange `orders.events` with routing key `order.created`.
  - `payments.process.q` bound to `orders.events` using that routing key.

- **Durability & Persistence**
  - Exchange & queues declared with `durable=True`.
  - Messages published with `delivery_mode=PERSISTENT`.

- **Retry Mechanism**
  - `payments.retry.q` has:
    - `x-message-ttl`: base delay (e.g., 5s).
    - `x-dead-letter-exchange`: `""` (default exchange).
    - `x-dead-letter-routing-key`: `payments.process.q`.
  - Worker sets `x-retry-count` header and uses exponential backoff logic.
  - On error:
    - If `retry_count < MAX_RETRIES` → send to retry queue.
    - Else → send to DLQ.

- **Dead-Letter Queue (DLQ)**
  - `payments.dlq.q` stores messages that:
    - Exceeded max retries.
    - Were malformed.
  - You can inspect DLQ via the RabbitMQ management UI (`:15672`).

- **Idempotency**
  - `processed_messages` table stores `message_id`s.
  - On consume:
    - If `message_id` exists → skip processing, ack message.
    - If not → process, then insert into table.

- **Prefetch / QoS**
  - Worker sets `channel.set_qos(prefetch_count=CONSUMER_PREFETCH_COUNT)`.
  - Controls how many unacknowledged messages a worker can hold, preventing overload.

# 🚀 Running Locally (Without Docker)

## 1. Start RabbitMQ

Recommended via Docker:

```bash
docker run -d --name rabbitmq \
  -p 5672:5672 -p 15672:15672 \
  -e RABBITMQ_DEFAULT_USER=guest \
  -e RABBITMQ_DEFAULT_PASS=guest \
  rabbitmq:3-management
 ```
RabbitMQ UI: http://localhost:15672
Credentials: guest / guest

## 2. Create VE

```bash
python -m venv venv
source venv/bin/activate
pip install poetry
poetry install

# Export env
export RABBITMQ_URL=amqp://guest:guest@localhost:5672/
export DATABASE_URL=sqlite:///./orders.db
```

## 3. Run FastAPI Service
```bash
#API URLs:
#    Health: http://localhost:8000/health
#    Create Order: POST http://localhost:8000/api/v1/orders/
#    Get Order: GET http://localhost:8000/api/v1/orders/{id}

uvicorn app.main:app --reload --port 8000
```

## 4. Start Worker

```bash
# Open another terminal
# Worker will:
#    Setup RabbitMQ topology
#    Start consuming
#    Process payments asynchronously

python worker/main.py
```

# 🚀 Running with Docker

## Start All Services

```bash
#This starts:
#    rabbitmq
#    api (FastAPI)
#    worker

docker-compose up --build
```
## Health check
Base URL - http://localhost:800

```bash
curl http://localhost:8000/health
```

## Create Order and Get Order

```bash
# create order
curl -X POST http://localhost:8000/api/v1/orders/ \
  -H "Content-Type: application/json" \
  -d '{"user_email": "customer@example.com", "amount": 99.99}'

# get order
curl http://localhost:8000/api/v1/orders/1
```

## RabbitMQ UI
URL - http://localhost:15672

## Stop All Services
```bash
# stop all services
docker-compose down

# remove DB volumes
docker-compose down -v
```