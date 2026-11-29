from langchain.agents import create_agent
from langchain_core.runnables import RunnableConfig

from app.agents.node_utils import run_agent_with_stream
from app.agents.prompts import TRIAGE_PROMPT
from app.agents.tools import (
    available_schedules,
    list_departments,
    list_doctors,
    my_appointments,
)
from app.infra.llm import llm_service


def build_triage_node():
    """分诊子 Agent：能查科室、医生、号源和本人预约。"""

    agent = create_agent(
        model=llm_service.agent_model(),
        tools=[list_departments, list_doctors, available_schedules, my_appointments],
        system_prompt=TRIAGE_PROMPT,
    )

    async def node(state: dict, config: RunnableConfig) -> dict:
        return await run_agent_with_stream(agent, state, config)

    return node
