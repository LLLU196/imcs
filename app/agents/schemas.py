from enum import StrEnum
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class Intent(StrEnum):
    TRIAGE = "triage"
    REPORT = "report"
    APPOINTMENT = "appointment"
    CHITCHAT = "chitchat"
    HUMAN = "human_handoff"
    FALLBACK = "fallback"


class RouteDecision(BaseModel):
    intent: Intent = Field(description="用户意图所属的业务分支")
    reason: str = Field(description="判断依据，20 字以内")
    confidence: float = Field(default=1.0, ge=0, le=1)


class MedicalAgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    active_workflow: str
    previous_workflow: str
    patient_id: int
    user_name: str
    report_id: int
    extra: dict[str, Any]
