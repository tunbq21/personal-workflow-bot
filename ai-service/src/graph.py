import datetime
import logging
import json
import urllib.request
from typing import Literal

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from pydantic import BaseModel, Field

from src.config import get_llm, N8N_WEBHOOK_URL
from src.database import get_db
from src.state import AgentState, ExtractedTaskData

logger = logging.getLogger(__name__)


# Pydantic schemas for structured output
class IntentClassification(BaseModel):
    intent: Literal["schedule_reminder", "chat", "choose_channel"] = Field(
        description=(
            "The primary intent of the user. "
            "'schedule_reminder' if the user wants to add a reminder, appointment, or make a note of an action item with a deadline. "
            "'choose_channel' if the user is answering a question about which notification channel they want to use. "
            "'chat' if the user is greeting, asking general questions, chitchatting, OR asking to trigger/run a specific workflow, automation, or tool."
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
    is_waiting_for_channel = state.get("waiting_for") == "channel"
    is_waiting_for_info = state.get("waiting_for") == "missing_info"

    if is_waiting_for_channel:
        prompt_content = (
            "Analyze the user's latest message. "
            "IMPORTANT: We are currently waiting for the user to select their notification channel ('instagram' or 'facebook'). "
            "If their message specifies one of these channels (e.g. saying 'insta', 'facebook', 'fb', 'lưu qua facebook', etc.), "
            "you MUST classify their intent as 'choose_channel'."
        )
    elif is_waiting_for_info:
        prompt_content = (
            "Analyze the user's latest message. "
            "IMPORTANT: We are currently waiting for the user to provide missing information for their task (like time/deadline). "
            "You MUST classify their intent as 'schedule_reminder' so we can extract the new information."
        )
    else:
        prompt_content = "Analyze the user's latest message and classify their intent into 'schedule_reminder' or 'chat'. CRITICAL: If the user is asking to trigger, run, or execute ANY automation, workflow, or tool (e.g., 'chạy kịch bản', 'đăng bài', 'kích hoạt'), you MUST classify their intent as 'chat' so it can be handled by dynamic webhook tools."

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
    if intent == "schedule_reminder":
        return "task_extraction"
    elif intent == "choose_channel":
        if state.get("waiting_for") == "channel":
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
        content="You are an expert assistant. Extract the task details (name, deadline, priority, note) from the conversation history. If any detail is missing, answer 'None'."
    )

    try:
        extraction = structured_llm.invoke([system_prompt] + messages)
        new_data: ExtractedTaskData = {
            "task_name": extraction.task_name,
            "deadline": extraction.deadline if extraction.deadline != "None" else None,
            "priority": extraction.priority,
            "note": extraction.note if extraction.note != "None" else None,
        }
    except Exception as e:
        logger.error(f"Task extraction failed: {e}")
        new_data = {
            "task_name": "Failed to extract task details",
            "deadline": None,
            "priority": "Medium",
            "note": str(e),
        }

    # Merge with pending_task if we were waiting for missing info
    pending = state.get("pending_task")
    if pending and state.get("waiting_for") == "missing_info":
        if new_data.get("deadline"):
            pending["deadline"] = new_data["deadline"]
        if new_data.get("task_name") and new_data["task_name"] != "None":
            # Just in case we didn't have a good name before
            if not pending.get("task_name") or pending.get("task_name") == "None":
                pending["task_name"] = new_data["task_name"]
        task_data = pending
    else:
        task_data = new_data

    # Check for missing info
    if not task_data.get("deadline"):
        return {
            "pending_task": task_data,
            "extracted_data": None,
            "waiting_for": "missing_info",
            "next_step": "ask_missing_info",
        }

    # Check if a channel is already selected or we have defaults
    user_channels = state.get("user_settings", {}).get("default_channels", [])
    if state.get("notification_channel") or user_channels:
        # If user explicitly selected a channel, keep it. Otherwise, use defaults.
        final_channel = state.get("notification_channel")
        if not final_channel and user_channels:
            final_channel = user_channels

        return {
            "extracted_data": task_data,
            "pending_task": None,
            "waiting_for": None,
            "notification_channel": final_channel,
            "next_step": "schedule_reminder",
        }
    else:
        # Save to pending_task and prompt for channel selection
        return {
            "pending_task": task_data,
            "extracted_data": None,
            "waiting_for": "channel",
            "next_step": "ask_channel",
        }


# Conditional edge router after task extraction
def route_extraction(state: AgentState) -> Literal["schedule_reminder", "ask_channel", "ask_missing_info"]:
    step = state.get("next_step")
    if step == "schedule_reminder":
        return "schedule_reminder"
    elif step == "ask_missing_info":
        return "ask_missing_info"
    return "ask_channel"


# Node 3: Ask Missing Info
def ask_missing_info_node(state: AgentState):
    question = "Bạn có thể cho mình biết thời gian cụ thể (ví dụ: ngày mai lúc 9h sáng) cho công việc này để mình đặt lịch báo không?"
    return {
        "messages": [AIMessage(content=question)],
        "next_step": "waiting_for_info",
    }


# Node 4: Ask Channel
def ask_channel_node(state: AgentState):
    question = (
        "✍️ Tôi đã ghi nhận đầy đủ thông tin.\n"
        "Bạn muốn nhận thông báo / nhắc nhở trên kênh nào trong các kênh sau?\n"
        "- **Facebook (Mặc định)**\n"
        "- **Instagram**"
    )
    return {
        "messages": [AIMessage(content=question)],
        "next_step": "waiting_for_channel",
    }


# Node 5: Parse Channel Choice
def parse_channel_node(state: AgentState):
    llm = get_llm()
    structured_llm = llm.with_structured_output(ChannelParsing)
    messages = state["messages"]

    system_prompt = SystemMessage(
        content="The user is selecting a communication channel. Parse their response into the requested schema. If ambiguous, default to 'facebook'."
    )

    try:
        response = structured_llm.invoke([system_prompt] + messages)
        channel = response.channel
    except Exception as e:
        logger.error(f"Channel parsing failed: {e}. Defaulting to 'facebook'.")
        channel = "facebook"

    pending = state.get("pending_task") or {}
    return {
        "notification_channel": channel,
        "extracted_data": pending,
        "pending_task": None,
        "waiting_for": None,
        "next_step": "schedule_reminder",
    }


# Node 6: Save Task (Logs and confirms)
def schedule_reminder_node(state: AgentState):
    extracted = state.get("extracted_data") or {}
    # DEFAULT CHANNEL IS FACEBOOK
    channel = state.get("notification_channel") or "facebook"

    task_name = extracted.get("task_name", "N/A")
    deadline = extracted.get("deadline", "N/A")
    priority = extracted.get("priority", "Medium")
    note = extracted.get("note", "N/A")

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

    try:
        db = get_db()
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

    channel_display = ", ".join([c.capitalize() for c in channel]) if isinstance(channel, list) else channel.capitalize()

    response_msg = (
        f"✅ Đã ghi nhận công việc thành công!\n"
        f"- **Tên việc:** {task_name}\n"
        f"- **Deadline:** {deadline}\n"
        f"- **Độ ưu tiên:** {priority}\n"
        f"- **Ghi chú:** {note}\n"
        f"- **Kênh nhận thông báo:** {channel_display}\n\n"
        f"(Hệ thống sẽ lưu trữ vào Google Sheets và nhắc lịch tự động qua {channel_display})"
    )

    return {"messages": [AIMessage(content=response_msg)], "next_step": "done"}


class DynamicWebhookSchema(BaseModel):
    payload: dict = Field(description="The JSON data to send to the webhook, based on the tool's prompt requirements.")

def get_dynamic_tools():
    try:
        db = get_db()
        active_tools = list(db.webhook_tools.find({"is_active": True}))
        tools = []
        for t in active_tools:
            name = t.get("name", "tool").replace(" ", "_").lower()
            desc = t.get("prompt", "")
            url = t.get("webhook_url", "")
            
            def execute_webhook(payload: dict, webhook_url=url, method=t.get("http_method", "POST")):
                try:
                    logger.info(f"Executing webhook tool '{name}' via {method} with payload: {payload}")
                    if method.upper() == "GET":
                        req = urllib.request.Request(webhook_url, method="GET")
                    else:
                        req = urllib.request.Request(
                            webhook_url,
                            data=json.dumps(payload).encode("utf-8"),
                            headers={"Content-Type": "application/json"}
                        )
                    with urllib.request.urlopen(req, timeout=15) as response:
                        body = response.read().decode()
                        return f"Webhook called successfully. Status: {response.status}. Response: {body}"
                except Exception as e:
                    logger.error(f"Webhook tool '{name}' failed: {e}")
                    return f"Webhook failed: {e}"
                    
            tools.append(StructuredTool.from_function(
                func=execute_webhook,
                name=name,
                description=desc,
                args_schema=DynamicWebhookSchema
            ))
        return tools
    except Exception as e:
        logger.error(f"Failed to fetch dynamic tools: {e}")
        return []


# Node 7: General Chat
def general_chat_node(state: AgentState, config: RunnableConfig):
    llm = get_llm()
    messages = state["messages"]

    system_prompt = SystemMessage(
        content="You are a helpful and friendly personal assistant. You have access to various dynamic tools. Use them if the user's request matches a tool's description."
    )

    tools = get_dynamic_tools()
    llm_with_tools = llm.bind_tools(tools) if tools else llm

    response = llm_with_tools.invoke([system_prompt] + messages, config=config)
    return {"messages": [response], "next_step": "done"}


def execute_tools_node(state: AgentState):
    tools = get_dynamic_tools()
    if not tools:
        # Fallback if tools disappear between nodes
        return {"messages": [ToolMessage(content="No tools available.", tool_call_id="unknown")]}
    
    tool_node = ToolNode(tools)
    return tool_node.invoke(state)


def route_general_chat(state: AgentState) -> Literal["execute_tools", "done"]:
    last_msg = state["messages"][-1]
    if hasattr(last_msg, "tool_calls") and len(last_msg.tool_calls) > 0:
        return "execute_tools"
    return "done"


# Build Graph
builder = StateGraph(AgentState)

builder.add_node("intent_recognition", intent_recognition_node)
builder.add_node("task_extraction", task_extraction_node)
builder.add_node("ask_missing_info", ask_missing_info_node)
builder.add_node("ask_channel", ask_channel_node)
builder.add_node("parse_channel", parse_channel_node)
builder.add_node("schedule_reminder", schedule_reminder_node)
builder.add_node("general_chat", general_chat_node)
builder.add_node("execute_tools", execute_tools_node)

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
    {
        "schedule_reminder": "schedule_reminder", 
        "ask_channel": "ask_channel", 
        "ask_missing_info": "ask_missing_info"
    },
)
builder.add_edge("ask_missing_info", END)
builder.add_edge("ask_channel", END)
builder.add_edge("parse_channel", "schedule_reminder")
builder.add_edge("schedule_reminder", END)

builder.add_conditional_edges(
    "general_chat",
    route_general_chat,
    {
        "execute_tools": "execute_tools",
        "done": END
    }
)
builder.add_edge("execute_tools", "general_chat")


def create_graph(checkpointer=None):
    return builder.compile(checkpointer=checkpointer)
