"""FastAPI Gateway entrypoint — CORS, auth, routers, lifespan."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.gateway.auth import AuthMiddleware, auth_router
from app.gateway.routes import health, mcp, memory, models, skills, threads
from deerflow.config.loader import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("deerflow.gateway")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    config = get_config()
    logger.info("DeerFlow Gateway starting — title=%s port=%s", config.app.title, config.app.port)
    logger.info("Models configured: %s", [m.name for m in config.models])
    try:
        from deerflow.mcp.client import get_mcp_manager

        await get_mcp_manager().adiscover()
        logger.info("MCP catalog loaded (%s tools)", len(get_mcp_manager().catalog()))
    except Exception as exc:  # noqa: BLE001
        logger.warning("MCP catalog warm-up skipped: %s", exc)
    yield
    logger.info("DeerFlow Gateway shutting down")


def create_app() -> FastAPI:
    config = get_config()
    application = FastAPI(
        title=config.app.title,
        version="0.3.0",
        lifespan=lifespan,
    )
    # Auth first so request.state.user_id is set for routes
    application.add_middleware(AuthMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(health.router)
    application.include_router(models.router)
    application.include_router(threads.router)
    application.include_router(skills.router)
    application.include_router(memory.router)
    application.include_router(mcp.router)
    application.include_router(auth_router)
    return application


app = create_app()
