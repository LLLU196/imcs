from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.prompts import REPORT_PROMPT
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.infra.llm import llm_service
from app.modules.lab.models import LabReport

logger = get_logger(__name__)

DISCLAIMER = "以上内容仅供参考，不能替代医生面诊，请以接诊医生的意见为准。"


class ReportState(TypedDict, total=False):
    report_id: int
    category: str
    items: list[dict]
    conclusion: str
    context: str
    interpretation: str


async def load_node(state: ReportState) -> dict:
    async with AsyncSessionFactory() as session:
        report = await session.get(LabReport, state["report_id"])
    if not report:
        return {"category": "", "items": [], "conclusion": "", "context": "未找到报告数据"}
    return {
        "category": report.category,
        "items": report.items or [],
        "conclusion": report.conclusion or "",
    }


async def retrieve_node(state: ReportState) -> dict:
    from app.rag.retriever import retrieve

    abnormal = [item.get("name", "") for item in state.get("items", []) if item.get("flag") in ("偏高", "偏低")]
    query = f"{state.get('category', '')} {'、'.join(abnormal) or '参考区间'} 临床意义"
    chunks = await retrieve(query, top_k=3, category="检验参考")
    context = "\n\n".join(
        f"[{chunk.title}] {' > '.join(chunk.section_path)}\n{chunk.content[:600]}" for chunk in chunks
    )
    return {"context": context or "知识库中暂无对应参考区间，请按通用医学常识解释。"}


def format_items(items: list[dict]) -> str:
    return "\n".join(
        f"- {item.get('name')}：{item.get('value')}{item.get('unit') or ''}"
        f"（参考 {item.get('ref_range') or '未给出'}，{item.get('flag') or '正常'}）"
        for item in items
    )


async def interpret_node(state: ReportState) -> dict:
    prompt = REPORT_PROMPT.format(
        context=f"报告类型：{state.get('category')}\n检查结论：{state.get('conclusion') or '无'}\n"
        f"检查项目：\n{format_items(state.get('items', []))}\n\n参考资料：\n{state.get('context', '')}"
    )
    result = await llm_service.chat(
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": "请解读这份检查报告。"},
        ],
        scene="report_interpret",
    )
    return {"interpretation": result.content}


def guard_node(state: ReportState) -> dict:
    text = (state.get("interpretation") or "").strip()
    if not text:
        text = "报告解读暂时不可用，请稍后在报告详情页重新解读。"
    if DISCLAIMER not in text:
        text = f"{text}\n\n{DISCLAIMER}"
    return {"interpretation": text}


def build_report_graph():
    builder = StateGraph(ReportState)
    builder.add_node("load", load_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("interpret", interpret_node)
    builder.add_node("guard", guard_node)

    builder.add_edge(START, "load")
    builder.add_edge("load", "retrieve")
    builder.add_edge("retrieve", "interpret")
    builder.add_edge("interpret", "guard")
    builder.add_edge("guard", END)
    return builder.compile()


report_graph = build_report_graph()


async def interpret_report(report_id: int) -> str:
    state = await report_graph.ainvoke({"report_id": report_id})
    return state.get("interpretation", "")


async def interpret_and_save(report_id: int) -> None:
    """供异步任务调用：解读完成后写回报告。"""
    from app.modules.lab.service import LabService

    try:
        text = await interpret_report(report_id)
    except Exception as exc:
        logger.warning("报告解读失败", report_id=report_id, error=str(exc))
        async with AsyncSessionFactory() as session:
            await LabService(session).mark_failed(report_id)
        return

    async with AsyncSessionFactory() as session:
        await LabService(session).save_interpretation(report_id, text)
    logger.info("报告解读完成", report_id=report_id)
