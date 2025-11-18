"""Satellite imagery and vegetation index models."""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from .database import Base


class SatelliteSource(enum.Enum):
    """Satellite imagery sources."""
    SENTINEL_2 = "sentinel_2"
    LANDSAT_8 = "landsat_8"
    LANDSAT_9 = "landsat_9"
    PLANET = "planet"
    AIRBUS = "airbus"


class SatelliteImage(Base):
    """Satellite image metadata and derived indices."""

    __tablename__ = "satellite_images"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)

    # Image identification
    image_id = Column(String(255), unique=True)
    source = Column(SQLEnum(SatelliteSource), nullable=False)

    # Acquisition details
    acquisition_date = Column(DateTime, nullable=False, index=True)
    processing_date = Column(DateTime)

    # Quality metrics
    cloud_cover_percent = Column(Float)
    data_coverage_percent = Column(Float)
    spatial_resolution = Column(Float)  # meters per pixel

    # Image bounds
    bbox_min_lat = Column(Float)
    bbox_min_lon = Column(Float)
    bbox_max_lat = Column(Float)
    bbox_max_lon = Column(Float)

    # Storage
    raw_data_path = Column(String(500))
    processed_data_path = Column(String(500))

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    field = relationship("Field", back_populates="satellite_images")
    vegetation_indices = relationship("VegetationIndex", back_populates="image", cascade="all, delete-orphan")


class VegetationIndex(Base):
    """Calculated vegetation indices from satellite imagery."""

    __tablename__ = "vegetation_indices"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("satellite_images.id"), nullable=False)

    # Index type
    index_type = Column(String(50), nullable=False)  # NDVI, NDWI, LAI, etc.

    # Aggregate statistics for the field
    mean_value = Column(Float)
    min_value = Column(Float)
    max_value = Column(Float)
    std_dev = Column(Float)
    median_value = Column(Float)

    # Percentiles for distribution analysis
    percentile_10 = Column(Float)
    percentile_25 = Column(Float)
    percentile_75 = Column(Float)
    percentile_90 = Column(Float)

    # Zone-level statistics (JSON with zone_id as key)
    zone_statistics = Column(JSON)

    # Variability metrics
    coefficient_of_variation = Column(Float)

    # Comparison metrics
    change_from_previous = Column(Float)  # Change from last image
    seasonal_anomaly = Column(Float)  # Deviation from seasonal average

    # Raster storage
    raster_path = Column(String(500))

    # Metadata
    calculation_date = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    image = relationship("SatelliteImage", back_populates="vegetation_indices")


class LandSurfaceTemperature(Base):
    """Land surface temperature derived from thermal bands."""

    __tablename__ = "land_surface_temperature"

    id = Column(Integer, primary_key=True, index=True)
    image_id = Column(Integer, ForeignKey("satellite_images.id"), nullable=False)

    # Temperature statistics (Celsius)
    mean_temp = Column(Float)
    min_temp = Column(Float)
    max_temp = Column(Float)
    std_dev = Column(Float)

    # Zone statistics
    zone_temperatures = Column(JSON)

    # Anomaly detection
    hot_spots_count = Column(Integer)
    cold_spots_count = Column(Integer)

    # Storage
    raster_path = Column(String(500))

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
