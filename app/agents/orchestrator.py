from typing import Any

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from sqlalchemy import select

from app.agents.appointment_help import build_appointment_node
from app.agents.chitchat import chitchat_node
from app.agents.schemas import Intent, MedicalAgentState
from app.agents.triage import build_triage_node
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory

logger = get_logger(__name__)


def last_ai_text(messages: list[BaseMessage]) -> str:
    for message in reversed(messages[:-1]):
        if isinstance(message, AIMessage) and message.text and not message.tool_calls:
            return message.text
    return ""


async def route_node(state: MedicalAgentState) -> Command:
    """意图识别入口，用 Command 直接把控制权交给对应分支。"""
    from app.agents.router import router

    messages = state.get("messages") or []
    if not messages:
        return Command(update={"active_workflow": Intent.FALLBACK.value}, goto=Intent.FALLBACK.value)

    previous = state.get("active_workflow") or "none"
    context = f"上一轮分支：{previous}\n上一轮回复：{last_ai_text(messages)[:200]}"
    current = messages[-1]
    decision = await router.decide(current.text or "", context, state.get("patient_id"))

    if decision.intent == Intent.CHITCHAT:
        # 纯寒暄直接给固定回复，避免多跑一次模型
        greeting = "您好，这里是门诊智能助手。请问哪里不舒服，需要我帮您分诊或挂号吗？"
        return Command(
            update={
                "active_workflow": Intent.CHITCHAT.value,
                "previous_workflow": previous,
                "messages": [AIMessage(content=greeting)],
            },
            goto=END,
        )

    return Command(
        update={"active_workflow": decision.intent.value, "previous_workflow": previous},
        goto=decision.intent.value,
    )


async def report_node(state: MedicalAgentState, config: RunnableConfig) -> dict:
    """聊天里要求解读报告时，取最近一份报告走解读流程。"""
    from app.agents.report_workflow import interpret_report
    from app.modules.lab.models import LabReport

    patient_id = (config.get("configurable") or {}).get("patient_id")
    if not patient_id:
        return {"messages": [AIMessage(content="请先登录后再查看检查报告。")]}

    async with AsyncSessionFactory() as session:
        report = await session.scalar(
            select(LabReport)
            .where(LabReport.patient_id == patient_id)
            .order_by(LabReport.id.desc())
            .limit(1)
        )

    if not report:
        return {"messages": [AIMessage(content="系统里还没有您的检查报告，报告出具后可以在「我的报告」里查看解读。")]}

    text = await interpret_report(report.id)
    return {"messages": [AIMessage(content=text)]}


def human_handoff_node(state: MedicalAgentState) -> dict:
    return {"messages": [AIMessage(content="已为您转接人工客服，工作时间 8:00-17:30，请留意叫号提示。")]}


def fallback_node(state: MedicalAgentState) -> dict:
    return {"messages": [AIMessage(content="抱歉，我没有理解您的意思。可以说说具体症状，或者直接使用挂号功能。")]}


def build_agent_graph(checkpointer: Any):
    builder = StateGraph[Any, None, Any](MedicalAgentState)

    builder.add_node("route", route_node)
    builder.add_node(Intent.TRIAGE.value, build_triage_node())
    builder.add_node(Intent.APPOINTMENT.value, build_appointment_node())
    builder.add_node(Intent.REPORT.value, report_node)
    builder.add_node(Intent.CHITCHAT.value, chitchat_node)
    builder.add_node(Intent.HUMAN.value, human_handoff_node)
    builder.add_node(Intent.FALLBACK.value, fallback_node)

    builder.add_edge(START, "route")
    for intent in Intent:
        builder.add_edge(intent.value, END)

    return builder.compile(checkpointer=checkpointer)
