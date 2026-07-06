import logging
from langchain_core.messages import BaseMessage, AIMessageChunk, HumanMessage
from src.database import get_checkpointer
from src.graph import create_graph
from src.queue.redis_stream import RedisStreamPublisher

logger = logging.getLogger(__name__)


async def process_flow(
    task_id: str,
    thread_id: str,
    message_content: str,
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
        input_state = {"messages": [HumanMessage(content=message_content)]}

        # LangGraph's astream in 'messages' mode yields (BaseMessage, dict) tuples
        async for chunk, _metadata in graph.astream(
            input_state, config=config, stream_mode="messages"
        ):
            msg_id = chunk.id

            if isinstance(chunk, AIMessageChunk):
                # Stream incremental tokens
                text = chunk.content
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
                    if isinstance(text, str) and text:
                        await publisher.emit_token(task_id, text, seq)
                        seq += 1
                    seen_message_ids.add(msg_id)

        # Retrieve final state response to emit done event
        final_state = await graph.aget_state(config)
        messages = final_state.values.get("messages")
        final_reply = messages[-1].content if messages else "No response generated."

        # Emit done event
        await publisher.emit_done(task_id, final_reply, seq)
        logger.info(f"Successfully finished process_flow for task_id={task_id}.")

    except Exception as e:
        logger.error(f"Error in process_flow for task_id={task_id}: {e}")
        await publisher.emit_error(task_id, str(e), seq)
