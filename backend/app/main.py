import asyncio
import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app import queue_worker
from app.routers import auth, chat, history, user_models

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan: initialise DB tables and launch the background worker on startup.
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting up %s v%s", settings.app_name, settings.version)

    await init_db()
    logger.info("Database tables verified / created.")

    worker_task = asyncio.create_task(queue_worker.worker_loop(), name="queue-worker")
    logger.info("Background queue worker started.")

    yield

    logger.info("Shutting down — cancelling worker task.")
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Transaction-Id"],
)

# ---------------------------------------------------------------------------
# Routers — all mounted under /api/v1
# ---------------------------------------------------------------------------

app.include_router(auth.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(user_models.router, prefix="/api/v1")
app.include_router(history.router, prefix="/api/v1")


# ---------------------------------------------------------------------------
# Health probe
# ---------------------------------------------------------------------------


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "version": settings.version}


# ---------------------------------------------------------------------------
# Serve built frontend (must be last — catches all remaining routes)
# ---------------------------------------------------------------------------

frontend_dir = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
    logger.info("Serving frontend from %s", frontend_dir)
else:
    logger.warning("Frontend dist not found at %s — API-only mode.", frontend_dir)
