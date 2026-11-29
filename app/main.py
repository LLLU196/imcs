from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging, get_logger
from app.modules.ai.router import router as ai_router
from app.modules.appointment.router import router as appointment_router
from app.modules.auth.router import router as auth_router
from app.modules.billing.router import router as billing_router
from app.modules.catalog.router import router as catalog_router
from app.modules.encounter.router import router as encounter_router
from app.modules.knowledge.router import router as knowledge_router
from app.modules.lab.router import router as lab_router
from app.modules.monitor.router import router as monitor_router
from app.modules.patient.router import router as patient_router
from app.modules.pharmacy.router import router as pharmacy_router

configure_logging(settings.logging.level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.agents.orchestrator import build_agent_graph
    from app.infra.checkpointer import close_checkpointer, init_checkpointer
    from app.infra.database import check_database, close_database
    from app.infra.milvus import close_vector_store
    from app.infra.redis import close_redis

    logger.info("服务启动中", app=settings.app.name)
    await check_database()
    checkpointer = await init_checkpointer()
    app.state.agent = build_agent_graph(checkpointer)
    logger.info("智能助手编排已就绪")

    yield

    logger.info("服务关闭中")
    close_vector_store()
    await close_redis()
    await close_checkpointer()
    await close_database()


app = FastAPI(
    title=settings.app.name,
    description="智能分诊、预约挂号、接诊、报告解读、处方与收费全流程服务",
    version="1.0.0",
    debug=settings.app.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.app.origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ApplicationError)
async def handle_application_error(request: Request, exc: ApplicationError):
    logger.warning("业务异常", path=request.url.path, code=exc.code, message=exc.message)
    return JSONResponse(status_code=exc.status_code, content={"code": exc.code, "message": exc.message})


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(item) for item in first.get("loc", [])[1:])
    return JSONResponse(
        status_code=422,
        content={"code": "VALIDATION_ERROR", "message": f"参数校验失败：{field} {first.get('msg', '')}"},
    )


@app.get("/api/health", tags=["系统"], summary="健康检查")
async def health() -> dict:
    return {"status": "ok", "app": settings.app.name}


for item in (
    auth_router,
    patient_router,
    catalog_router,
    appointment_router,
    encounter_router,
    lab_router,
    pharmacy_router,
    billing_router,
    ai_router,
    knowledge_router,
    monitor_router,
):
    app.include_router(item)


if __name__ == "__main__":
    import asyncio
    import sys

    server = uvicorn.Server(
        uvicorn.Config("app.main:app", host=settings.app.host, port=settings.app.port, reload=False)
    )
    if sys.platform == "win32":
        from app.core.loop import selector_loop_factory

        asyncio.run(server.serve(), loop_factory=selector_loop_factory)
    else:
        asyncio.run(server.serve())
