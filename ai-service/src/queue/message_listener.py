import asyncio
import json
import logging
import aio_pika
from aio_pika.abc import AbstractIncomingMessage
from src.config import (
    RABBITMQ_EXCHANGE,
    RABBITMQ_QUEUE,
    RABBITMQ_ROUTING_KEY,
    RABBITMQ_URL,
)
from src.queue.main_process import process_flow
from src.queue.redis_stream import RedisStreamPublisher

logger = logging.getLogger(__name__)


class RabbitMQConsumer:
    """Consumes tasks from RabbitMQ and handles LangGraph brain execution."""

    def __init__(self) -> None:
        self._publisher = None

    async def _handle(self, message: AbstractIncomingMessage) -> None:
        # requeue=False ensures that if processing fails, it won't loop forever
        async with message.process(requeue=False):
            body = message.body.decode("utf-8")
            logger.info(f"Received message body: {body}")

            try:
                data = json.loads(body)
                task_id = data.get("task_id")
                thread_id = data.get("thread_id")
                msg_content = data.get("message")
                user_settings = data.get("settings", {})

                if not task_id or not thread_id or not msg_content:
                    raise ValueError(
                        "Missing required fields (task_id, thread_id, message)"
                    )

                await process_flow(
                    task_id=task_id,
                    thread_id=thread_id,
                    message_content=msg_content,
                    settings=user_settings,
                    publisher=self._publisher,
                )
            except Exception as e:
                logger.error(f"Error handling message: {e}")

    async def on_message(self, message: AbstractIncomingMessage) -> None:
        try:
            await self._handle(message)
        except Exception as e:
            logger.error(f"Unexpected error in on_message: {e}")

    async def run(self) -> None:
        self._publisher = RedisStreamPublisher()

        # Mask password in log
        safe_url = RABBITMQ_URL
        if "@" in RABBITMQ_URL:
            parts = RABBITMQ_URL.split("@")
            safe_url = "amqp://*****@" + parts[-1]

        logger.info(f"Connecting to RabbitMQ at {safe_url}...")
        connection = await aio_pika.connect_robust(RABBITMQ_URL)

        async with connection:
            channel = await connection.channel()
            # Prefetch count ensures worker only takes 1 task at a time
            await channel.set_qos(prefetch_count=1)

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

            logger.info(f"[*] Worker listening on queue: {RABBITMQ_QUEUE}")
            await queue.consume(self.on_message)

            # Keep running indefinitely
            await asyncio.Future()
