import datetime
import logging
import json
import urllib.request
from typing import Literal

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from src.config import get_llm, N8N_WEBHOOK_URL
from src.database import get_db
from src.state import AgentState, ExtractedTaskData

logger = logging.getLogger(__name__)


# Pydantic schemas for structured output
class IntentClassification(BaseModel):
    intent: Literal["save_task", "chat", "choose_channel"] = Field(
        description=(
            "The primary intent of the user. "
            "'save_task' if the user wants to add a task, reminder, appointment, or make a note of an action item. "
            "'choose_channel' if the user is answering a question about which notification channel they want to use (e.g. saying 'instagram', 'facebook', 'insta', 'fb', or specifying a channel). "
            "'chat' if the user is greeting, asking general questions, or chitchatting."
        )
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


class ChannelParsing(BaseModel):
    channel: Literal["instagram", "facebook"] = Field(
        description="The parsed channel selection. Must be one of: 'instagram', 'facebook'."
    )


# Node 1: Intent Recognition
def intent_recognition_node(state: AgentState):
    llm = get_llm()
    structured_llm = llm.with_structured_output(IntentClassification)

    messages = state["messages"]

    # Context-aware prompting based on state
    is_waiting_for_channel = state.get("pending_task") is not None

    if is_waiting_for_channel:
        prompt_content = (
            "Analyze the user's latest message. "
            "IMPORTANT: We are currently waiting for the user to select their notification channel ('instagram' or 'facebook'). "
            "If their message specifies one of these channels (e.g. saying 'insta', 'facebook', 'fb', 'lưu qua facebook', etc.), "
            "you MUST classify their intent as 'choose_channel'."
        )
    else:
        prompt_content = "Analyze the user's latest message and classify their intent into 'save_task' or 'chat'."

    system_prompt = SystemMessage(content=prompt_content)

    try:
        response = structured_llm.invoke([system_prompt] + messages)
        intent = response.intent
    except Exception as e:
        logger.error(f"Intent classification failed: {e}. Falling back to 'chat'.")
        intent = "chat"

    return {"next_step": intent}


# Conditional edge router after intent recognition
def route_intent(
    state: AgentState,
) -> Literal["task_extraction", "parse_channel", "general_chat"]:
    intent = state.get("next_step")
    if intent == "save_task":
        return "task_extraction"
    elif intent == "choose_channel":
        # Only parse channel if there is actually a pending task waiting
        if state.get("pending_task"):
            return "parse_channel"
        else:
            return "general_chat"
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
        task_data: ExtractedTaskData = {
            "task_name": extraction.task_name,
            "deadline": extraction.deadline if extraction.deadline != "None" else None,
            "priority": extraction.priority,
            "note": extraction.note if extraction.note != "None" else None,
        }
    except Exception as e:
        logger.error(f"Task extraction failed: {e}")
        task_data = {
            "task_name": "Failed to extract task details",
            "deadline": None,
            "priority": "Medium",
            "note": str(e),
        }

    # Check if a channel is already selected
    if state.get("notification_channel"):
        # We already have a channel, proceed directly to save
        return {
            "extracted_data": task_data,
            "pending_task": None,
            "next_step": "save_task",
        }
    else:
        # Save to pending_task and prompt for channel selection
        return {
            "pending_task": task_data,
            "extracted_data": None,
            "next_step": "ask_channel",
        }


# Conditional edge router after task extraction
def route_extraction(state: AgentState) -> Literal["save_task", "ask_channel"]:
    if state.get("next_step") == "save_task":
        return "save_task"
    return "ask_channel"


# Node 3: Ask Channel
def ask_channel_node(state: AgentState):
    question = (
        "✍️ Tôi đã ghi nhận việc cần lưu.\n"
        "Bạn muốn nhận thông báo / nhắc nhở trên kênh nào trong các kênh sau?\n"
        "- **Instagram**\n"
        "- **Facebook**"
    )
    return {
        "messages": [AIMessage(content=question)],
        "next_step": "waiting_for_channel",
    }


# Node 4: Parse Channel Choice
def parse_channel_node(state: AgentState):
    llm = get_llm()
    structured_llm = llm.with_structured_output(ChannelParsing)
    messages = state["messages"]

    system_prompt = SystemMessage(
        content="The user is selecting a communication channel. Parse their response into the requested schema."
    )

    try:
        response = structured_llm.invoke([system_prompt] + messages)
        channel = response.channel
    except Exception as e:
        logger.error(f"Channel parsing failed: {e}. Defaulting to 'instagram'.")
        channel = "instagram"

    # Fetch pending task and prepare to save
    pending = state.get("pending_task") or {}
    return {
        "notification_channel": channel,
        "extracted_data": pending,
        "pending_task": None,
        "next_step": "save_task",
    }


# Node 5: Save Task (Logs and confirms)
def save_task_node(state: AgentState):
    extracted = state.get("extracted_data") or {}
    channel = state.get("notification_channel") or "instagram"

    task_name = extracted.get("task_name", "N/A")
    deadline = extracted.get("deadline", "N/A")
    priority = extracted.get("priority", "Medium")
    note = extracted.get("note", "N/A")

    # Trigger the n8n webhook with the channel parameter
    logger.info(
        f"💾 Triggering n8n webhook. Channel: {channel}. Payload: {extracted}"
    )
    
    if N8N_WEBHOOK_URL:
        payload = {
            "channel": channel,
            "task_name": task_name,
            "deadline": deadline,
            "priority": priority,
            "note": note
        }
        try:
            req = urllib.request.Request(
                N8N_WEBHOOK_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req) as response:
                logger.info(f"n8n webhook triggered successfully: {response.status}")
        except Exception as e:
            logger.error(f"Failed to call n8n webhook: {e}")

    # Persist the task directly into MongoDB tasks collection for dashboard visibility
    try:
        db = get_db()
        # Clean up any potential connection issue on local
        db.tasks.insert_one(
            {
                "source": channel,
                "name": task_name,
                "deadline": deadline,
                "priority": priority,
                "status": "Synced to Sheets",
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
        )
        logger.info("Task successfully saved to MongoDB 'tasks' collection.")
    except Exception as e:
        logger.error(f"Failed to save task to MongoDB: {e}")

    response_msg = (
        f"✅ Đã ghi nhận công việc thành công!\n"
        f"- **Tên việc:** {task_name}\n"
        f"- **Deadline:** {deadline}\n"
        f"- **Độ ưu tiên:** {priority}\n"
        f"- **Ghi chú:** {note}\n"
        f"- **Kênh nhận thông báo:** {channel.capitalize()}\n\n"
        f"(Hệ thống sẽ lưu trữ vào Google Sheets và nhắc lịch tự động qua {channel.capitalize()})"
    )

    return {"messages": [AIMessage(content=response_msg)], "next_step": "done"}


# Node 6: General Chat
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
builder.add_node("ask_channel", ask_channel_node)
builder.add_node("parse_channel", parse_channel_node)
builder.add_node("save_task", save_task_node)
builder.add_node("general_chat", general_chat_node)

builder.add_edge(START, "intent_recognition")
builder.add_conditional_edges(
    "intent_recognition",
    route_intent,
    {
        "task_extraction": "task_extraction",
        "parse_channel": "parse_channel",
        "general_chat": "general_chat",
    },
)
builder.add_conditional_edges(
    "task_extraction",
    route_extraction,
    {"save_task": "save_task", "ask_channel": "ask_channel"},
)
builder.add_edge("ask_channel", END)
builder.add_edge("parse_channel", "save_task")
builder.add_edge("save_task", END)
builder.add_edge("general_chat", END)


def create_graph(checkpointer=None):
    return builder.compile(checkpointer=checkpointer)
