from langchain_core.messages import AIMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.config import get_stream_writer

from app.agents.prompts import CHITCHAT_PROMPT
from app.infra.llm import llm_service


async def chitchat_node(state: dict, config: RunnableConfig) -> dict:
    writer = get_stream_writer()
    history = state.get("messages") or []
    messages = [SystemMessage(content=CHITCHAT_PROMPT), *history[-6:]]

    parts: list[str] = []
    async for token in llm_service.stream(messages, scene="chitchat"):
        parts.append(token)
        writer({"type": "token", "content": token})

    return {"messages": [AIMessage(content="".join(parts))]}
