import datetime
import logging
from langchain_core.messages import BaseMessage, AIMessageChunk, HumanMessage
from src.database import get_checkpointer
from src.graph import create_graph
from src.queue.redis_stream import RedisStreamPublisher

logger = logging.getLogger(__name__)


async def _save_chat_history(
    thread_id: str,
    user_message: str,
    agent_reply: str,
    checkpointer,
) -> None:
    """Persists a user/agent message pair to MongoDB chat_messages collection."""
    try:
        # The checkpointer's client exposes the underlying MongoClient
        if not hasattr(checkpointer, "client") or checkpointer.client is None:
            logger.warning("Checkpointer has no MongoDB client — skipping history save.")
            return

        from src.config import MONGODB_DB_NAME
        db = checkpointer.client[MONGODB_DB_NAME]
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        db.chat_messages.insert_many([
            {
                "thread_id": thread_id,
                "role": "user",
                "content": user_message,
                "timestamp": now,
            },
            {
                "thread_id": thread_id,
                "role": "agent",
                "content": agent_reply,
                "timestamp": now,
            },
        ])
        logger.info(f"Chat history saved to MongoDB for thread '{thread_id}'.")
    except Exception as e:
        logger.warning(f"Failed to save readable chat history: {e}")


async def process_flow(
    task_id: str,
    thread_id: str,
    message_content: str,
    settings: dict = None,
    publisher: RedisStreamPublisher | None = None,
) -> None:
    """Invokes the LangGraph brain and streams its replies to Redis in real time."""
    logger.info(f"Starting process_flow for task_id={task_id}, thread_id={thread_id}")
    publisher = publisher or RedisStreamPublisher()

    # 1. Initialize checkpointer (use memory fallback if MongoDB fails)
    checkpointer = None
    try:
        checkpointer = get_checkpointer()
    except Exception as e:
        from langgraph.checkpoint.memory import MemorySaver

        logger.warning(
            f"MongoDB checkpointer not available. Falling back to MemorySaver. Error: {e}"
        )
        checkpointer = MemorySaver()

    # 2. Compile Graph
    graph = create_graph(checkpointer=checkpointer)
    config = {"configurable": {"thread_id": thread_id}}

    seq = 0
    seen_message_ids = set()

    try:
        # Create input message
        input_state = {
            "messages": [HumanMessage(content=message_content)],
            "user_settings": settings or {}
        }

        # LangGraph's astream in 'messages' mode yields (BaseMessage, dict) tuples
        async for chunk, metadata in graph.astream(
            input_state, config=config, stream_mode="messages"
        ):
            node_name = metadata.get("langgraph_node")
            if node_name not in ["general_chat", "ask_channel", "ask_missing_info", "save_task"]:
                continue
                
            msg_id = chunk.id

            if isinstance(chunk, AIMessageChunk):
                # Stream incremental tokens
                text = chunk.content
                if isinstance(text, list):
                    str_parts = []
                    for part in text:
                        if isinstance(part, dict) and "text" in part:
                            str_parts.append(part["text"])
                        elif isinstance(part, str):
                            str_parts.append(part)
                    text = "".join(str_parts)

                if isinstance(text, str) and text:
                    await publisher.emit_token(task_id, text, seq)
                    seq += 1
                    seen_message_ids.add(msg_id)
            elif isinstance(chunk, BaseMessage) and not isinstance(
                chunk, AIMessageChunk
            ):
                # Emit full message at once for non-streaming nodes (e.g., save_task, ask_channel)
                if msg_id not in seen_message_ids:
                    text = chunk.content
                    if isinstance(text, list):
                        str_parts = []
                        for part in text:
                            if isinstance(part, dict) and "text" in part:
                                str_parts.append(part["text"])
                            elif isinstance(part, str):
                                str_parts.append(part)
                        text = "".join(str_parts)
                        
                    if isinstance(text, str) and text:
                        await publisher.emit_token(task_id, text, seq)
                        seq += 1
                    seen_message_ids.add(msg_id)

        # Retrieve final state response to emit done event
        final_state = await graph.aget_state(config)
        messages = final_state.values.get("messages", [])
        final_reply = messages[-1].content if messages else "No response generated."
        
        # Extract text if final_reply is a list from Gemini
        if isinstance(final_reply, list):
            str_parts = []
            for part in final_reply:
                if isinstance(part, dict) and "text" in part:
                    str_parts.append(part["text"])
                elif isinstance(part, str):
                    str_parts.append(part)
            final_reply = "".join(str_parts)

        if not isinstance(final_reply, str):
            import json
            try:
                final_reply = json.dumps(final_reply, ensure_ascii=False)
            except Exception:
                final_reply = str(final_reply)

        # Emit done event
        await publisher.emit_done(task_id, final_reply, seq)

        # Save conversation to a readable collection for the backend chat history API
        await _save_chat_history(
            thread_id=thread_id,
            user_message=message_content,
            agent_reply=final_reply,
            checkpointer=checkpointer,
        )

        logger.info(f"Successfully finished process_flow for task_id={task_id}.")

    except Exception as e:
        logger.error(f"Error in process_flow for task_id={task_id}: {e}")
        await publisher.emit_error(task_id, str(e), seq)

