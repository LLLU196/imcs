"""Celery 任务与本地执行之间的调度适配。

生产环境走 Redis 队列；本地没有 Redis 时（CELERY_TASK_ALWAYS_EAGER=true），
在当前事件循环里派发一个后台任务，行为和线上保持一致。
"""

import asyncio
from collections.abc import Coroutine
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger
from app.core.loop import run_async

logger = get_logger(__name__)


def schedule_local(coro: Coroutine[Any, Any, Any]) -> None:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        run_async(coro)
        return
    loop.create_task(coro)


def is_eager() -> bool:
    return settings.celery.task_always_eager
