from contextlib import asynccontextmanager
from fastapi import FastAPI
import logging

from .config import settings
from .logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup/shutdown events.
    """
    logger.info("Application startup", extra={"event": "startup"})
    # Future: Init DB connection
    yield
    logger.info("Application shutdown", extra={"event": "shutdown"})
    # Future: Close DB connection

from app.routers import search, jobs, discovery, api

app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(search.router, prefix="/api/v1")
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(api.router, prefix="/api/v1")
app.include_router(discovery.router)

@app.get("/health")
async def health_check():
    """Health check endpoint for Cloud Run"""
    return {"status": "healthy"}
