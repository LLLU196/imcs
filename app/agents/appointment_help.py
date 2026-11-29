from langchain.agents import create_agent
from langchain_core.runnables import RunnableConfig

from app.agents.node_utils import run_agent_with_stream
from app.agents.tools import available_schedules, list_departments, list_doctors, my_appointments
from app.infra.llm import llm_service

APPOINTMENT_PROMPT = """
你负责处理预约相关的问题：查询号源、告知出诊时间、说明预约或取消流程。

要求：
1. 回答号源问题前先调用工具查询，不要凭印象给日期。
2. 用户想挂号时，把号源编号、出诊医生、剩余号数说清楚，让他在挂号页面完成预约。
3. 取消预约需要用户本人在"我的预约"中操作，已就诊或已取消的号不能重复取消。
4. 回复简洁，两到三句话。
""".strip()


def build_appointment_node():
    agent = create_agent(
        model=llm_service.agent_model(),
        tools=[list_departments, list_doctors, available_schedules, my_appointments],
        system_prompt=APPOINTMENT_PROMPT,
    )

    async def node(state: dict, config: RunnableConfig) -> dict:
        return await run_agent_with_stream(agent, state, config)

    return node
