import asyncio
import json
import sys
import uuid
import aio_pika
from redis.asyncio import Redis

# Reconfigure stdout to support UTF-8 Vietnamese characters on Windows
if sys.platform.startswith("win"):
    sys.stdout.reconfigure(encoding="utf-8")

from src.config import (
    RABBITMQ_EXCHANGE,
    RABBITMQ_ROUTING_KEY,
    RABBITMQ_URL,
    REDIS_STREAM_PREFIX,
    REDIS_URL,
)


async def send_and_stream(thread_id: str, message: str):
    task_id = str(uuid.uuid4())
    print(f"\n[Client] Sending task {task_id} to RabbitMQ...")

    # 1. Publish to RabbitMQ
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        exchange = await channel.declare_exchange(
            RABBITMQ_EXCHANGE,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        payload = {"task_id": task_id, "thread_id": thread_id, "message": message}
        body = json.dumps(payload).encode("utf-8")
        await exchange.publish(
            aio_pika.Message(body=body),
            routing_key=RABBITMQ_ROUTING_KEY,
        )

    print("[Client] Task published. Subscribing to Redis Stream to read reply...")

    # 2. Listen to Redis Stream
    redis_client = Redis.from_url(REDIS_URL)
    stream_key = f"{REDIS_STREAM_PREFIX}{task_id}"

    last_id = "0-0"
    active = True
    print("\nAgent 🤖: ", end="", flush=True)

    try:
        while active:
            streams = await redis_client.xread(
                {stream_key: last_id}, count=10, block=2000
            )
            if not streams:
                await asyncio.sleep(0.05)
                continue

            for _, messages in streams:
                for msg_id, fields in messages:
                    last_id = msg_id

                    msg_type = fields.get(b"type", b"").decode("utf-8")
                    msg_data = fields.get(b"data", b"").decode("utf-8")

                    if msg_type == "token":
                        print(msg_data, end="", flush=True)
                    elif msg_type == "done":
                        print("\n\n[Client] Stream finished successfully.")
                        active = False
                        break
                    elif msg_type == "error":
                        print(f"\n\n[Client] Error in stream: {msg_data}")
                        active = False
                        break
    except Exception as e:
        print(f"\n[Client] Error reading stream: {e}")
    finally:
        await redis_client.aclose()


async def main():
    print("====================================================")
    print("   ASYNCHRONOUS CLI CLIENT (RabbitMQ + Redis Stream)")
    print("====================================================")

    thread_id = input(
        "Nhập Thread ID (ấn Enter để dùng mặc định 'async-session-123'): "
    ).strip()
    if not thread_id:
        thread_id = "async-session-123"

    print("\nGõ 'exit' hoặc 'quit' để thoát.\n")
    while True:
        try:
            user_input = input("User 👤: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit"]:
                break

            await send_and_stream(thread_id, user_input)
            print()
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
