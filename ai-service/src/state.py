from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class ExtractedTaskData(TypedDict, total=False):
    task_name: str | None
    deadline: str | None
    priority: str | None
    note: str | None


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    extracted_data: ExtractedTaskData | None
    next_step: str | None
