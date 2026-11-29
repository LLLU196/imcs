from app.agents.prompts import ROUTER_PROMPT
from app.agents.schemas import Intent, RouteDecision
from app.infra.llm import llm_service


class IntentRouter:
    """一次结构化输出完成意图识别，失败时退回 fallback。"""

    async def decide(self, message: str, context: str, patient_id: int | None = None) -> RouteDecision:
        model = llm_service.structured_model(RouteDecision, scene="intent_router", user_id=patient_id)
        prompt = f"{ROUTER_PROMPT}\n\n{context}\n\n用户这句话：{message}"
        try:
            decision = await model.ainvoke(prompt)
            if isinstance(decision, RouteDecision):
                return decision
        except Exception:
            pass
        return RouteDecision(intent=Intent.FALLBACK, reason="识别失败", confidence=0)


router = IntentRouter()
