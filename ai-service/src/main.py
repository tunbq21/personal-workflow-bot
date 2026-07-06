import logging
import sys

# Reconfigure stdout to support UTF-8 Vietnamese characters on Windows
if sys.platform.startswith("win"):
    sys.stdout.reconfigure(encoding="utf-8")

from langchain_core.messages import HumanMessage

from src.database import get_checkpointer
from src.graph import create_graph

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("main")


def main():
    print("====================================================")
    print("   PERSONAL ASSISTANT AGENT (Core Brain CLI)        ")
    print("====================================================")

    # 1. Initialize MongoDB checkpointer
    from langgraph.checkpoint.memory import MemorySaver

    try:
        checkpointer = get_checkpointer()
    except Exception as e:
        logger.warning(
            "⚠️  MongoDB connection failed. Falling back to MemorySaver. "
            "Conversational history will be saved in memory for this session, but lost upon exit. "
            f"Error details: {e}"
        )
        checkpointer = MemorySaver()
        print(
            "\n[WARNING] Chạy ở chế độ bộ nhớ tạm thời (MemorySaver). Trạng thái sẽ mất khi tắt chương trình.\n"
        )

    # 2. Compile Graph
    graph = create_graph(checkpointer=checkpointer)

    # 3. Request Session Thread ID
    thread_id = input(
        "Nhập Thread ID (ấn Enter để dùng mặc định 'session-123'): "
    ).strip()
    if not thread_id:
        thread_id = "session-123"

    config = {"configurable": {"thread_id": thread_id}}
    print(f"\n--- Bắt đầu hội thoại [Session ID: {thread_id}] ---")
    print("Gõ 'exit' hoặc 'quit' để thoát.\n")

    while True:
        try:
            user_input = input("User 👤: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit"]:
                print("Tạm biệt!")
                break

            # Invoke graph
            input_state = {"messages": [HumanMessage(content=user_input)]}
            output = graph.invoke(input_state, config=config)

            # Print the last message from the assistant
            messages = output.get("messages")
            if messages:
                last_message = messages[-1]
                print(f"Agent 🤖: {last_message.content}\n")
            else:
                print("Agent 🤖: (Không có phản hồi)\n")

        except KeyboardInterrupt:
            print("\nTạm biệt!")
            break
        except Exception as e:
            logger.error(f"Error during execution: {e}")
            print(f"Lỗi: {e}\n")


if __name__ == "__main__":
    main()
