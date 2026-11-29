"""统一大模型服务层。

所有对模型的调用都从这里出去，集中处理预算、日志、超时、重试、审核与降级。
"""

import asyncio
import time
import uuid
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Any

from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.core.exceptions import BusinessError, ExternalServiceError
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.infra.redis import get_token_usage, incr_token_usage

logger = get_logger(__name__)

BLOCKED_PATTERN = (
    "包治百病",
    "保证治愈",
    "绝对安全无副作用",
    "不用去医院",
    "代替医生诊断",
)

SAFE_REPLY = "抱歉，这个问题超出了我可以提供的范围，建议您前往正规医疗机构就诊或咨询执业医师。"


@dataclass(slots=True)
class LLMResult:
    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    trace_id: str = ""
    degraded: bool = False

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def _to_messages(messages: Sequence[dict[str, Any]] | Sequence[BaseMessage]) -> list[BaseMessage]:
    result: list[BaseMessage] = []
    for item in messages:
        if isinstance(item, BaseMessage):
            result.append(item)
            continue
        role = item.get("role", "user")
        content = item.get("content", "")
        if role == "system":
            result.append(SystemMessage(content=content))
        elif role == "assistant":
            result.append(AIMessage(content=content))
        else:
            result.append(HumanMessage(content=content))
    return result


def check_content(text: str) -> None:
    """输出内容审核，命中违规表述直接拦截。"""
    for word in BLOCKED_PATTERN:
        if word in text:
            raise BusinessError(f"内容包含不当表述：{word}", code="CONTENT_BLOCKED")


async def record_call(
    *,
    trace_id: str,
    scene: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    latency_ms: int,
    status: str,
    user_id: int | None = None,
    error: str | None = None,
) -> None:
    from app.modules.monitor.models import AiCallLog

    try:
        async with AsyncSessionFactory() as session:
            session.add(
                AiCallLog(
                    trace_id=trace_id,
                    scene=scene,
                    model=model,
                    user_id=user_id,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=prompt_tokens + completion_tokens,
                    latency_ms=latency_ms,
                    status=status,
                    error=error,
                )
            )
            await session.commit()
    except Exception as exc:  # 日志写入失败不影响主流程
        logger.warning("写入模型调用日志失败", error=str(exc))


class UsageLogger(AsyncCallbackHandler):
    """挂在 LangChain 模型上，把每次调用记录下来。"""

    def __init__(self, scene: str, user_id: int | None = None):
        self.scene = scene
        self.user_id = user_id
        self.trace_id = uuid.uuid4().hex[:16]
        self._started = time.perf_counter()

    async def on_llm_end(self, response, **kwargs) -> None:
        usage = getattr(response, "llm_output", None) or {}
        token_usage = usage.get("token_usage", {}) if isinstance(usage, dict) else {}
        prompt_tokens = int(token_usage.get("prompt_tokens", 0))
        completion_tokens = int(token_usage.get("completion_tokens", 0))
        model = usage.get("model_name", settings.llm.chat_model) if isinstance(usage, dict) else ""
        latency = int((time.perf_counter() - self._started) * 1000)

        asyncio.create_task(
            record_call(
                trace_id=self.trace_id,
                scene=self.scene,
                model=model or settings.llm.chat_model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=latency,
                status="success",
                user_id=self.user_id,
            )
        )
        if self.user_id and prompt_tokens + completion_tokens:
            try:
                await incr_token_usage(self.user_id, prompt_tokens + completion_tokens)
            except Exception:
                pass

    async def on_llm_error(self, error: BaseException, **kwargs) -> None:
        await record_call(
            trace_id=self.trace_id,
            scene=self.scene,
            model=settings.llm.chat_model,
            prompt_tokens=0,
            completion_tokens=0,
            latency_ms=int((time.perf_counter() - self._started) * 1000),
            status="failed",
            error=str(error)[:500],
            user_id=self.user_id,
        )


class LLMService:
    def __init__(self) -> None:
        self._primary: BaseChatModel | None = None
        self._streaming: BaseChatModel | None = None
        self._fallback: BaseChatModel | None = None
        self._fallback_streaming: BaseChatModel | None = None

    def _build_primary(self, streaming: bool = False) -> BaseChatModel:
        # 开启思考模式时 DeepSeek 不支持强制 tool_choice，结构化输出会 400
        kwargs = {
            "model": settings.llm.chat_model,
            "api_key": settings.llm.api_key,
            "temperature": 0.3,
            "timeout": settings.llm.timeout,
            "max_retries": settings.llm.max_retries,
            "extra_body": {"thinking": {"type": "disabled"}},
        }
        if streaming:
            if self._streaming is None:
                self._streaming = ChatDeepSeek(**kwargs, streaming=True)
            return self._streaming
        if self._primary is None:
            self._primary = ChatDeepSeek(**kwargs)
        return self._primary

    def _build_fallback(self, streaming: bool = False) -> BaseChatModel | None:
        if not settings.llm.fallback_api_key or not settings.llm.fallback_base_url:
            return None
        kwargs = {
            "model": settings.llm.fallback_model,
            "api_key": settings.llm.fallback_api_key,
            "base_url": settings.llm.fallback_base_url,
            "temperature": 0.3,
            "timeout": settings.llm.timeout,
            "max_retries": 1,
        }
        if streaming:
            if self._fallback_streaming is None:
                self._fallback_streaming = ChatOpenAI(**kwargs, streaming=True)
            return self._fallback_streaming
        if self._fallback is None:
            self._fallback = ChatOpenAI(**kwargs)
        return self._fallback

    async def ensure_budget(self, user_id: int | None) -> None:
        if not user_id:
            return
        try:
            used = await get_token_usage(user_id)
        except Exception:
            return
        if used >= settings.llm.daily_token_budget:
            raise BusinessError("今日 AI 调用额度已用完，请明天再试", code="TOKEN_BUDGET_EXCEEDED")

    async def chat(
        self,
        messages: Sequence[dict[str, Any]] | Sequence[BaseMessage],
        *,
        scene: str,
        user_id: int | None = None,
        temperature: float | None = None,
    ) -> LLMResult:
        await self.ensure_budget(user_id)
        trace_id = uuid.uuid4().hex[:16]
        payload = _to_messages(messages)
        started = time.perf_counter()
        degraded = False

        candidates: list[BaseChatModel] = [self._build_primary()]
        fallback = self._build_fallback()
        if fallback is not None:
            candidates.append(fallback)

        last_error: Exception | None = None
        for index, model in enumerate(candidates):
            if temperature is not None:
                model = model.bind(temperature=temperature)
            try:
                response = await asyncio.wait_for(
                    model.ainvoke(payload), timeout=settings.llm.timeout + 10
                )
            except Exception as exc:
                last_error = exc
                degraded = index > 0
                logger.warning("模型调用失败，准备降级", scene=scene, model=getattr(model, "model_name", ""), error=str(exc))
                continue

            usage = getattr(response, "usage_metadata", None) or {}
            content = response.text if isinstance(response, AIMessage) else str(response)
            latency = int((time.perf_counter() - started) * 1000)

            try:
                check_content(content)
            except BusinessError:
                content = SAFE_REPLY

            if user_id and usage.get("total_tokens"):
                try:
                    await incr_token_usage(user_id, int(usage["total_tokens"]))
                except Exception:
                    pass

            await record_call(
                trace_id=trace_id,
                scene=scene,
                model=getattr(model, "model_name", settings.llm.chat_model) or settings.llm.chat_model,
                prompt_tokens=int(usage.get("input_tokens", 0)),
                completion_tokens=int(usage.get("output_tokens", 0)),
                latency_ms=latency,
                status="success",
                user_id=user_id,
            )
            return LLMResult(
                content=content,
                model=getattr(model, "model_name", settings.llm.chat_model) or settings.llm.chat_model,
                prompt_tokens=int(usage.get("input_tokens", 0)),
                completion_tokens=int(usage.get("output_tokens", 0)),
                latency_ms=latency,
                trace_id=trace_id,
                degraded=degraded,
            )

        await record_call(
            trace_id=trace_id,
            scene=scene,
            model=settings.llm.chat_model,
            prompt_tokens=0,
            completion_tokens=0,
            latency_ms=int((time.perf_counter() - started) * 1000),
            status="failed",
            error=str(last_error)[:500] if last_error else None,
            user_id=user_id,
        )
        raise ExternalServiceError("AI 服务暂时不可用，请稍后重试") from last_error

    async def stream(
        self,
        messages: Sequence[dict[str, Any]] | Sequence[BaseMessage],
        *,
        scene: str,
        user_id: int | None = None,
    ) -> AsyncIterator[str]:
        await self.ensure_budget(user_id)
        payload = _to_messages(messages)
        model = self._build_primary(streaming=True)
        try:
            async for chunk in model.astream(payload):
                text = chunk.text if isinstance(chunk, AIMessage) else str(chunk)
                if text:
                    yield text
        except Exception as exc:
            logger.warning("流式调用失败，改用备选模型", scene=scene, error=str(exc))
            fallback = self._build_fallback(streaming=True)
            if fallback is None:
                raise ExternalServiceError("AI 服务暂时不可用") from exc
            async for chunk in fallback.astream(payload):
                text = chunk.text if isinstance(chunk, AIMessage) else str(chunk)
                if text:
                    yield text

    def agent_model(self) -> BaseChatModel:
        """给 Agent 用的流式模型，逐字输出依赖 streaming=True。"""
        return self._build_primary(streaming=True)

    def structured_model(self, schema, scene: str, user_id: int | None = None):
        primary = self._build_primary().with_structured_output(schema)
        runnable = primary.with_retry(stop_after_attempt=settings.llm.max_retries + 1)
        fallback = self._build_fallback()
        if fallback is not None:
            runnable = runnable.with_fallbacks([fallback.with_structured_output(schema)])
        return runnable.with_config(callbacks=[UsageLogger(scene=scene, user_id=user_id)])


llm_service = LLMService()
