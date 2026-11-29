from app.core.logging import get_logger
from app.core.loop import run_async
from app.tasks.celery_app import celery_app
from app.tasks.dispatch import is_eager, schedule_local

logger = get_logger(__name__)


@celery_app.task(name="report.interpret")
def interpret_report_task(report_id: int) -> dict:
    async def _run() -> dict:
        from app.agents.report_workflow import interpret_and_save

        await interpret_and_save(report_id)
        return {"report_id": report_id, "status": "done"}

    return run_async(_run())


def enqueue_interpretation(report_id: int) -> None:
    if is_eager():
        schedule_local(_interpret(report_id))
        return
    try:
        interpret_report_task.delay(report_id)
    except Exception as exc:
        logger.warning("队列不可用，改为本地执行", report_id=report_id, error=str(exc))
        schedule_local(_interpret(report_id))


async def _interpret(report_id: int) -> None:
    from app.agents.report_workflow import interpret_and_save

    await interpret_and_save(report_id)
