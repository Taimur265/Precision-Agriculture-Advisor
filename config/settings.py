"""Application configuration settings."""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "Precision Agriculture Advisor"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./agriculture_advisor.db",
        description="Database connection URL"
    )

    # API Keys for external services
    satellite_api_key: Optional[str] = Field(default=None, description="Satellite imagery API key")
    weather_api_key: Optional[str] = Field(default=None, description="Weather service API key")

    # Satellite Data Sources
    sentinel_hub_url: str = "https://services.sentinel-hub.com"
    landsat_api_url: str = "https://earthexplorer.usgs.gov/inventory/json/v/1.4.1"

    # Weather Data Sources
    openweather_url: str = "https://api.openweathermap.org/data/2.5"

    # Default thresholds
    soil_moisture_critical_low: float = 0.15  # 15% volumetric water content
    soil_moisture_optimal_low: float = 0.25
    soil_moisture_optimal_high: float = 0.35
    soil_moisture_critical_high: float = 0.45

    # NDVI thresholds
    ndvi_stress_threshold: float = 0.3
    ndvi_healthy_threshold: float = 0.6

    # Economic defaults
    default_water_cost_per_acre_inch: float = 15.0
    default_fertilizer_cost_per_lb: float = 0.50
    default_pesticide_cost_per_acre: float = 25.0

    # Update frequencies (in hours)
    satellite_update_frequency: int = 72  # 3 days
    weather_update_frequency: int = 1
    soil_sensor_update_frequency: int = 1

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
