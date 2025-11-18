"""Pydantic schemas for API request/response validation."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FarmCreate(BaseModel):
    """Schema for creating a new farm."""
    name: str = Field(..., min_length=1, max_length=255)
    owner_name: Optional[str] = None
    location: Optional[str] = None
    total_acreage: Optional[float] = Field(None, gt=0)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


class FieldCreate(BaseModel):
    """Schema for creating a new field."""
    name: str = Field(..., min_length=1, max_length=255)
    acreage: float = Field(..., gt=0)
    centroid_lat: Optional[float] = Field(None, ge=-90, le=90)
    centroid_lon: Optional[float] = Field(None, ge=-180, le=180)
    soil_type: Optional[str] = None
    soil_texture: Optional[str] = None
    irrigation_type: Optional[str] = None
    irrigation_efficiency: Optional[float] = Field(None, ge=0, le=1)
    field_capacity: Optional[float] = Field(None, ge=0, le=1)
    wilting_point: Optional[float] = Field(None, ge=0, le=1)


class CropCreate(BaseModel):
    """Schema for creating a new crop."""
    crop_type: str = Field(..., min_length=1, max_length=100)
    variety: Optional[str] = None
    planting_date: datetime
    expected_harvest_date: Optional[datetime] = None
    target_yield: Optional[float] = Field(None, gt=0)
    season_year: Optional[int] = None


class RecommendationRequest(BaseModel):
    """Schema for requesting recommendations."""
    field_id: int
    crop_type: str
    growth_stage: str
    acreage: float = Field(..., gt=0)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    planting_date: datetime
    target_yield: float = Field(..., gt=0)


class IrrigationRequest(BaseModel):
    """Schema for irrigation recommendation request."""
    field_id: int
    crop_type: str
    growth_stage: str
    acreage: float = Field(..., gt=0)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    irrigation_type: str = "center_pivot"
    irrigation_efficiency: float = Field(0.85, ge=0, le=1)


class FertilizationRequest(BaseModel):
    """Schema for fertilization recommendation request."""
    field_id: int
    crop_type: str
    growth_stage: str
    target_yield: float = Field(..., gt=0)
    acreage: float = Field(..., gt=0)


class PestDiseaseRequest(BaseModel):
    """Schema for pest/disease assessment request."""
    field_id: int
    crop_type: str
    growth_stage: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    planting_date: datetime


class YieldPredictionRequest(BaseModel):
    """Schema for yield prediction request."""
    field_id: int
    crop_type: str
    growth_stage: str
    acreage: float = Field(..., gt=0)
    planting_date: datetime
    target_yield: float = Field(..., gt=0)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class EconomicAnalysisRequest(BaseModel):
    """Schema for economic analysis request."""
    field_id: int
    crop_type: str
    acreage: float = Field(..., gt=0)
    predicted_yield: float = Field(..., gt=0)
    market_price: Optional[float] = Field(None, gt=0)


class DashboardResponse(BaseModel):
    """Schema for dashboard response."""
    field_id: int
    generated_at: str
    field_info: dict
    current_crop: Optional[dict]
    weather: dict
    soil_conditions: dict
    sensor_status: list
    recommendations_summary: dict
    top_recommendations: list
    alerts: list
    yield_outlook: dict
    economic_outlook: dict


class HealthResponse(BaseModel):
    """Schema for health check response."""
    status: str
    version: str
    timestamp: str
