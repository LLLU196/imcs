from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "imcs",
    broker=settings.redis.url,
    backend=settings.redis.url,
    include=["app.tasks.knowledge_tasks", "app.tasks.report_tasks"],
)

celery_app.conf.update(
    task_always_eager=settings.celery.task_always_eager,
    task_eager_propagates=False,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Shanghai",
    enable_utc=False,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_time_limit=1800,
    task_soft_time_limit=1500,
    broker_connection_retry_on_startup=True,
)
