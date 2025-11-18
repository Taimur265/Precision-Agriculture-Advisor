"""Main application entry point for Precision Agriculture Advisor."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import sys

from src.api.routes import router
from src.models.database import init_db
from config.settings import get_settings

# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/app.log",
    rotation="10 MB",
    retention="30 days",
    level="DEBUG"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Precision Agriculture Advisor...")
    settings = get_settings()
    logger.info(f"App: {settings.app_name} v{settings.app_version}")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    yield

    # Shutdown
    logger.info("Shutting down Precision Agriculture Advisor...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="""
        Precision Agriculture Advisor API

        An intelligent decision-support system that integrates multiple data streams
        to provide actionable insights for farm management.

        ## Features

        - **Satellite Imagery Analysis**: NDVI, NDWI, LAI calculations
        - **Weather Integration**: Current conditions and forecasts
        - **Soil Monitoring**: Real-time sensor data analysis
        - **Irrigation Optimization**: Smart water management recommendations
        - **Nutrient Management**: Fertilization optimization
        - **Pest & Disease Management**: Risk assessment and IPM
        - **Yield Prediction**: ML-based crop yield forecasting
        - **Economic Analysis**: ROI calculations and budgeting
        """,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routes
    app.include_router(router, prefix="/api/v1")

    return app


# Create application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
