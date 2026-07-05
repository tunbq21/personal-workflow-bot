import logging
from typing import Literal

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from src.config import get_llm
from src.state import AgentState

logger = logging.getLogger(__name__)


# Pydantic schemas for structured output
class IntentClassification(BaseModel):
    intent: Literal["save_task", "chat"] = Field(
        description="The primary intent of the user message. 'save_task' if the user wants to add a task, reminder, appointment, or make a note of an action item. 'chat' if the user is greeting, asking questions, or chitchatting."
    )


class TaskExtraction(BaseModel):
    task_name: str = Field(
        description="The core description or name of the task/appointment."
    )
    deadline: str = Field(
        description="The date/time or relative day/time mentioned for the task. If not specified, return 'None'."
    )
    priority: Literal["High", "Medium", "Low"] = Field(
        "Medium", description="The priority of the task based on urgency cues."
    )
    note: str = Field(
        description="Any additional notes or contextual information. If not specified, return 'None'."
    )


# Node 1: Intent Recognition
def intent_recognition_node(state: AgentState):
    llm = get_llm()
    structured_llm = llm.with_structured_output(IntentClassification)

    messages = state["messages"]

    system_prompt = SystemMessage(
        content="Analyze the user's latest message and classify their intent into one of the categories."
    )

    try:
        response = structured_llm.invoke([system_prompt] + messages)
        intent = response.intent
    except Exception as e:
        logger.error(f"Intent classification failed: {e}. Falling back to 'chat'.")
        intent = "chat"

    return {"next_step": intent}


# Conditional edge router
def route_intent(state: AgentState) -> Literal["task_extraction", "general_chat"]:
    if state.get("next_step") == "save_task":
        return "task_extraction"
    return "general_chat"


# Node 2: Task Extraction
def task_extraction_node(state: AgentState):
    llm = get_llm()
    structured_llm = llm.with_structured_output(TaskExtraction)
    messages = state["messages"]

    system_prompt = SystemMessage(
        content="You are an expert assistant. Extract the task details (name, deadline, priority, note) from the conversation history."
    )

    try:
        extraction = structured_llm.invoke([system_prompt] + messages)
        extracted_data = {
            "task_name": extraction.task_name,
            "deadline": extraction.deadline if extraction.deadline != "None" else None,
            "priority": extraction.priority,
            "note": extraction.note if extraction.note != "None" else None,
        }
    except Exception as e:
        logger.error(f"Task extraction failed: {e}")
        extracted_data = {
            "task_name": "Failed to extract task details",
            "deadline": None,
            "priority": "Medium",
            "note": str(e),
        }

    return {"extracted_data": extracted_data}


# Node 3: Save Task (Logs and confirms)
def save_task_node(state: AgentState):
    extracted = state.get("extracted_data") or {}
    task_name = extracted.get("task_name", "N/A")
    deadline = extracted.get("deadline", "N/A")
    priority = extracted.get("priority", "Medium")
    note = extracted.get("note", "N/A")

    logger.info(f"💾 Saving task to external workflow: {extracted}")

    response_msg = (
        f"✅ Đã ghi nhận công việc:\n"
        f"- **Tên việc:** {task_name}\n"
        f"- **Deadline:** {deadline}\n"
        f"- **Độ ưu tiên:** {priority}\n"
        f"- **Ghi chú:** {note}\n\n"
        f"(Hệ thống sẽ lưu trữ và nhắc nhở bạn tự động)"
    )

    return {"messages": [AIMessage(content=response_msg)], "next_step": "done"}


# Node 4: General Chat
def general_chat_node(state: AgentState):
    llm = get_llm()
    messages = state["messages"]

    system_prompt = SystemMessage(
        content="You are a helpful and friendly personal assistant. Answer the user's queries or chitchat naturally."
    )

    response = llm.invoke([system_prompt] + messages)
    return {"messages": [response], "next_step": "done"}


# Build Graph
builder = StateGraph(AgentState)

builder.add_node("intent_recognition", intent_recognition_node)
builder.add_node("task_extraction", task_extraction_node)
builder.add_node("save_task", save_task_node)
builder.add_node("general_chat", general_chat_node)

builder.add_edge(START, "intent_recognition")
builder.add_conditional_edges(
    "intent_recognition",
    route_intent,
    {"task_extraction": "task_extraction", "general_chat": "general_chat"},
)
builder.add_edge("task_extraction", "save_task")
builder.add_edge("save_task", END)
builder.add_edge("general_chat", END)


def create_graph(checkpointer=None):
    return builder.compile(checkpointer=checkpointer)
