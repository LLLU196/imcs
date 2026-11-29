import asyncio
import selectors
import sys


def selector_loop_factory():
    """Windows 上 psycopg 的异步连接池不支持 ProactorEventLoop。"""
    if sys.platform == "win32":
        return asyncio.SelectorEventLoop(selectors.SelectSelector())
    return asyncio.new_event_loop()


def run_async(coro):
    """供 Celery 任务等同步上下文调用异步逻辑。"""
    if sys.platform == "win32":
        return asyncio.run(coro, loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))
    return asyncio.run(coro)
