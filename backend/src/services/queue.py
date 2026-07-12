import asyncio
import json
import logging
import aio_pika
from redis.asyncio import Redis

from src.core.config import (
    RABBITMQ_EXCHANGE,
    RABBITMQ_QUEUE,
    RABBITMQ_ROUTING_KEY,
    RABBITMQ_URL,
    REDIS_STREAM_PREFIX,
    REDIS_URL,
)

logger = logging.getLogger(__name__)


async def publish_task(thread_id: str, message: str, task_id: str, settings: dict = None) -> None:
    """Publishes a task job to RabbitMQ queue for the AI Worker to process."""
    logger.info(f"Publishing task {task_id} to RabbitMQ...")
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()

        # Declare exchange and queue
        exchange = await channel.declare_exchange(
            RABBITMQ_EXCHANGE,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        queue = await channel.declare_queue(
            RABBITMQ_QUEUE,
            durable=True,
        )
        await queue.bind(exchange, routing_key=RABBITMQ_ROUTING_KEY)

        # Prepare message body
        payload = {"task_id": task_id, "thread_id": thread_id, "message": message, "settings": settings or {}}
        body = json.dumps(payload).encode("utf-8")

        # Publish
        await exchange.publish(
            aio_pika.Message(
                body=body,
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=RABBITMQ_ROUTING_KEY,
        )
        logger.info(f"Task {task_id} successfully published.")


async def stream_response(task_id: str, max_wait_seconds: int = 120):
    """Asynchronously reads from Redis Stream for task_id and yields events for SSE.
    
    Args:
        task_id: The unique task identifier to subscribe to.
        max_wait_seconds: Maximum seconds to wait for the first/next token before timeout.
    """
    redis_client = Redis.from_url(REDIS_URL)
    stream_key = f"{REDIS_STREAM_PREFIX}{task_id}"
    logger.info(f"Subscribing to Redis Stream: {stream_key}")

    last_id = "0-0"
    active = True
    # Each poll waits 2000ms; calculate how many empty polls before timeout
    empty_poll_limit = (max_wait_seconds * 1000) // 2000

    empty_poll_count = 0

    try:
        while active:
            # Read from stream. We wait up to 2000ms for new items
            streams = await redis_client.xread(
                {stream_key: last_id}, count=10, block=2000
            )
            if not streams:
                empty_poll_count += 1
                if empty_poll_count >= empty_poll_limit:
                    logger.warning(
                        f"Stream {stream_key} timed out after {max_wait_seconds}s. "
                        "Worker may have crashed."
                    )
                    yield {
                        "event": "error",
                        "data": json.dumps({
                            "data": "Request timed out. The AI worker did not respond in time.",
                            "seq": "0"
                        }),
                    }
                    break
                await asyncio.sleep(0.1)
                continue

            # Reset timeout counter whenever we receive data
            empty_poll_count = 0

            for _, messages in streams:
                for msg_id, fields in messages:
                    last_id = msg_id

                    # Fields are returned as binary dict, decode it
                    msg_type = fields.get(b"type", b"").decode("utf-8")
                    msg_data = fields.get(b"data", b"").decode("utf-8")
                    msg_seq = fields.get(b"seq", b"").decode("utf-8")

                    logger.debug(
                        f"Stream event: type={msg_type}, seq={msg_seq}"
                    )

                    # Yield structured SSE payload
                    yield {
                        "event": msg_type,
                        "data": json.dumps({"data": msg_data, "seq": msg_seq}),
                    }

                    if msg_type in ("done", "error"):
                        active = False
                        break

    except Exception as e:
        logger.error(f"Error reading stream {stream_key}: {e}")
        yield {
            "event": "error",
            "data": json.dumps(
                {"data": f"Internal stream error: {str(e)}", "seq": "0"}
            ),
        }
    finally:
        await redis_client.aclose()
        logger.info(f"Cleaned up Redis connection for stream: {stream_key}")

