"""Farm, Field, and Crop models."""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Enum as SQLEnum, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from .database import Base


class GrowthStage(enum.Enum):
    """Crop growth stages."""
    GERMINATION = "germination"
    SEEDLING = "seedling"
    VEGETATIVE = "vegetative"
    FLOWERING = "flowering"
    FRUIT_DEVELOPMENT = "fruit_development"
    MATURATION = "maturation"
    HARVEST = "harvest"


class Farm(Base):
    """Farm entity representing a complete farming operation."""

    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    owner_name = Column(String(255))
    location = Column(String(500))
    total_acreage = Column(Float)

    # Geographic coordinates
    latitude = Column(Float)
    longitude = Column(Float)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    fields = relationship("Field", back_populates="farm", cascade="all, delete-orphan")


class Field(Base):
    """Individual field within a farm."""

    __tablename__ = "fields"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)
    name = Column(String(255), nullable=False)
    acreage = Column(Float, nullable=False)

    # Geographic data
    boundary_geojson = Column(JSON)  # GeoJSON polygon
    centroid_lat = Column(Float)
    centroid_lon = Column(Float)
    elevation = Column(Float)  # meters
    slope = Column(Float)  # degrees

    # Soil characteristics
    soil_type = Column(String(100))
    soil_texture = Column(String(100))  # sandy, loamy, clay, etc.
    organic_matter_percent = Column(Float)
    field_capacity = Column(Float)  # volumetric water content
    wilting_point = Column(Float)

    # Irrigation system
    irrigation_type = Column(String(100))  # drip, sprinkler, flood, etc.
    irrigation_efficiency = Column(Float)  # 0-1

    # Current status
    health_score = Column(Float)  # 0-100

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    farm = relationship("Farm", back_populates="fields")
    crops = relationship("Crop", back_populates="field", cascade="all, delete-orphan")
    soil_sensors = relationship("SoilSensor", back_populates="field", cascade="all, delete-orphan")
    satellite_images = relationship("SatelliteImage", back_populates="field", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="field", cascade="all, delete-orphan")


class Crop(Base):
    """Crop planted in a field for a specific season."""

    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)

    # Crop information
    crop_type = Column(String(100), nullable=False)  # corn, wheat, soybeans, etc.
    variety = Column(String(100))

    # Planting details
    planting_date = Column(DateTime)
    expected_harvest_date = Column(DateTime)
    actual_harvest_date = Column(DateTime)

    # Growth tracking
    growth_stage = Column(SQLEnum(GrowthStage), default=GrowthStage.GERMINATION)
    days_after_planting = Column(Integer)

    # Crop requirements
    water_requirement_daily = Column(Float)  # inches per day
    nitrogen_requirement = Column(Float)  # lbs per acre
    phosphorus_requirement = Column(Float)
    potassium_requirement = Column(Float)
    optimal_ph_min = Column(Float)
    optimal_ph_max = Column(Float)

    # Yield information
    target_yield = Column(Float)  # bushels/acre or tons/acre
    predicted_yield = Column(Float)
    actual_yield = Column(Float)

    # Season
    season_year = Column(Integer)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    field = relationship("Field", back_populates="crops")
