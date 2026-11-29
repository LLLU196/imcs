from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

checkpoint_pool = AsyncConnectionPool(
    conninfo=settings.db.checkpoint_url,
    min_size=1,
    max_size=5,
    kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    open=False,
)


async def init_checkpointer() -> AsyncPostgresSaver:
    await checkpoint_pool.open()
    await checkpoint_pool.wait()
    saver = AsyncPostgresSaver(checkpoint_pool)
    await saver.setup()
    logger.info("会话检查点存储就绪")
    return saver


async def close_checkpointer() -> None:
    await checkpoint_pool.close()
