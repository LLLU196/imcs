from langchain_core.messages import AIMessage, AIMessageChunk
from langgraph.config import get_stream_writer


async def run_agent_with_stream(agent, state: dict, config: dict) -> dict:
    """执行子 Agent，并把 token 通过 custom stream 抛给上层图。

    子图嵌套在父图里时 LangGraph 不会自动转发 token 级消息，这里手动转发，
    前端才能看到逐字输出。
    """
    writer = get_stream_writer()
    buffers: dict[str, AIMessageChunk] = {}

    async for chunk, _meta in agent.astream(
        {"messages": state["messages"]}, config, stream_mode="messages"
    ):
        if not isinstance(chunk, AIMessageChunk):
            continue

        key = chunk.id or "default"
        buffers[key] = chunk if key not in buffers else buffers[key] + chunk

        text = chunk.text
        if text:
            writer({"type": "token", "content": text})

    for message in reversed(list(buffers.values())):
        if message.text and not message.tool_calls:
            return {"messages": [AIMessage(content=message.text)]}

    return {"messages": [AIMessage(content="抱歉，我没有理解您的意思，可以换个说法吗？")]}
