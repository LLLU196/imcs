import json
import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.core.logging import get_logger
from app.infra.database import get_session
from app.infra.llm import UsageLogger
from app.modules.ai.schemas import ChatIn, ThreadCreateIn, ThreadOut, ThreadRenameIn, TriageIn
from app.modules.ai.service import ChatThreadService
from app.modules.auth.models import Role, User

router = APIRouter(prefix="/api/ai", tags=["智能助手"])
logger = get_logger(__name__)

STREAM_NODES = {"triage", "appointment", "report", "chitchat"}


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@router.get("/threads", response_model=list[ThreadOut], summary="会话列表")
async def list_threads(
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await ChatThreadService(session).list_mine(user.id)


@router.post("/threads", response_model=ThreadOut, summary="新建会话")
async def create_thread(
    payload: ThreadCreateIn,
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await ChatThreadService(session).create(user.id, payload.title, uuid.uuid4().hex)


@router.patch("/threads/{thread_id}", response_model=ThreadOut, summary="重命名会话")
async def rename_thread(
    thread_id: str,
    payload: ThreadRenameIn,
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    return await ChatThreadService(session).rename(user.id, thread_id, payload.title)


@router.delete("/threads/{thread_id}", summary="删除会话")
async def delete_thread(
    thread_id: str,
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    await ChatThreadService(session).delete(user.id, thread_id)
    return {"message": "会话已删除"}


@router.post("/chat", summary="流式对话")
async def chat(
    payload: ChatIn,
    request: Request,
    user: User = Depends(require_roles(Role.PATIENT.value)),
    session: AsyncSession = Depends(get_session),
):
    service = ChatThreadService(session)
    await service.get_owned(user.id, payload.thread_id)

    agent = request.app.state.agent
    thread_id = payload.thread_id
    question = payload.message
    config = {
        "configurable": {"thread_id": thread_id, "patient_id": user.id},
        "callbacks": [UsageLogger(scene="chat", user_id=user.id)],
    }

    async def event_stream():
        emitted = False
        try:
            async for mode, event in agent.astream(
                {"messages": [HumanMessage(content=question)], "patient_id": user.id},
                config,
                stream_mode=["custom"],
            ):
                if mode != "custom" or not isinstance(event, dict):
                    continue
                if event.get("type") == "token" and event.get("content"):
                    emitted = True
                    yield _sse(event)

            if not emitted:
                state = await agent.aget_state(config)
                messages = state.values.get("messages") or []
                if messages and isinstance(messages[-1], AIMessage):
                    yield _sse({"type": "token", "content": messages[-1].text})
        except Exception as exc:
            logger.warning("对话失败", error=str(exc), thread_id=thread_id)
            yield _sse({"type": "error", "content": "助手暂时无法回复，请稍后再试"})

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/triage", summary="智能分诊")
async def triage(
    payload: TriageIn,
    request: Request,
    user: User = Depends(require_roles(Role.PATIENT.value)),
):
    agent = request.app.state.agent
    thread_id = payload.thread_id or f"triage-{user.id}-{uuid.uuid4().hex[:8]}"
    config = {
        "configurable": {"thread_id": thread_id, "patient_id": user.id},
        "callbacks": [UsageLogger(scene="triage", user_id=user.id)],
    }

    result = await agent.ainvoke(
        {"messages": [HumanMessage(content=payload.message)], "patient_id": user.id}, config
    )
    messages = result.get("messages") or []
    answer = messages[-1].text if messages and isinstance(messages[-1], AIMessage) else ""
    return {
        "thread_id": thread_id,
        "answer": answer,
        "workflow": result.get("active_workflow", ""),
    }
