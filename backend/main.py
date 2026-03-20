"""
KAREEM AI - Main Application Entry Point
Advanced AI Personal Assistant with PC Control & Cognitive Architecture
"""

import asyncio
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from api.chat import router as chat_router
from api.memory import router as memory_router
from api.tools import router as tools_router
from api.rag import router as rag_router
from api.pc_control import router as pc_router
from api.ml import router as ml_router
from api.auth import router as auth_router
from api.websocket import router as ws_router
from core.config import settings
from core.events import startup_event, shutdown_event
from monitoring.logger import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    setup_logging()
    logger.info("⚡ Kareem AI initializing...")
    await startup_event()
    logger.info("✅ Kareem AI is online and ready.")
    yield
    logger.info("🔴 Kareem AI shutting down...")
    await shutdown_event()
    logger.info("👋 Kareem AI offline.")


app = FastAPI(
    title="Kareem AI",
    description="Advanced AI Personal Assistant — Think, Learn, Act",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ─────────────────────────────────────────────
# Middleware
# ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def request_metrics(request: Request, call_next):
    """Track latency and log every request."""
    start = time.perf_counter()
    response: Response = await call_next(request)
    elapsed = (time.perf_counter() - start) * 1000
    response.headers["X-Response-Time"] = f"{elapsed:.2f}ms"
    logger.debug(f"{request.method} {request.url.path} → {response.status_code} [{elapsed:.1f}ms]")
    return response


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Inject security headers on every response."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


# ─────────────────────────────────────────────
# Routers
# ─────────────────────────────────────────────
app.include_router(auth_router,    prefix="/api/v1/auth",    tags=["Authentication"])
app.include_router(chat_router,    prefix="/api/v1/chat",    tags=["Chat & Dialogue"])
app.include_router(memory_router,  prefix="/api/v1/memory",  tags=["Memory System"])
app.include_router(tools_router,   prefix="/api/v1/tools",   tags=["Tool Execution"])
app.include_router(rag_router,     prefix="/api/v1/rag",     tags=["Knowledge / RAG"])
app.include_router(pc_router,      prefix="/api/v1/pc",      tags=["PC Control"])
app.include_router(ml_router,      prefix="/api/v1/ml",      tags=["ML Predictions"])
app.include_router(ws_router,      prefix="/api/v1/ws",      tags=["WebSocket"])


# ─────────────────────────────────────────────
# Health & Meta
# ─────────────────────────────────────────────
@app.get("/", tags=["Meta"])
async def root():
    return {
        "name": "Kareem AI",
        "version": "1.0.0",
        "status": "online",
        "tagline": "Think • Learn • Act",
    }


@app.get("/health", tags=["Meta"])
async def health():
    return {"status": "healthy", "timestamp": time.time()}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=settings.WORKERS,
        log_level="info",
    )
