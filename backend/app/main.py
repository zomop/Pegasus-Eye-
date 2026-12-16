"""Main FastAPI application for Pegasus Eye."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import get_settings

from .camera.routes import camera_router
from .vision.routes import vision_router
from .tracking.routes import tracking_router
from .intelligence.routes import intelligence_router
from .database import create_db_and_tables

# Load settings
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager.

    Initializes database on startup and cleans up on shutdown.
    """
    # Startup
    create_db_and_tables()

    yield

    # Shutdown - clean up any resources
    pass


# Create FastAPI app
app = FastAPI(
    title="Pegasus Eye API",
    description="AI-Powered Visual Intelligence & Object Tracking Platform",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(camera_router, prefix="/api/v1/camera", tags=["camera"])
app.include_router(vision_router, prefix="/api/v1/vision", tags=["vision"])
app.include_router(tracking_router, prefix="/api/v1/tracking", tags=["tracking"])
app.include_router(intelligence_router, prefix="/api/v1/intelligence", tags=["intelligence"])


@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint returning API info."""
    return {
        "name": "Pegasus Eye API",
        "version": "0.1.0",
        "description": "AI-Powered Visual Intelligence & Object Tracking Platform",
    }


@app.get("/health", include_in_schema=False)
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "environment": settings.app_env,
        "camera_sources": "usb, rtsp, ip, file",
        "vision_modules": ["blob", "object", "tracking", "motion"],
    }