from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class ExtractedTaskData(TypedDict, total=False):
    task_name: str | None
    deadline: str | None
    priority: str | None
    note: str | None


class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    extracted_data: ExtractedTaskData | None
    next_step: str | None
    notification_channel: str | None  # "instagram", "facebook", "telegram"
    pending_task: (
        ExtractedTaskData | None
    )  # Holds the task temporarily during channel confirmation
    waiting_for: str | None  # "channel" or "missing_info"
    user_settings: dict | None
