"""Sensor models for soil and weather monitoring."""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from .database import Base


class SensorStatus(enum.Enum):
    """Sensor operational status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class SoilSensor(Base):
    """Soil sensor device deployed in a field."""

    __tablename__ = "soil_sensors"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)

    # Sensor identification
    sensor_id = Column(String(100), unique=True, nullable=False)
    name = Column(String(255))
    manufacturer = Column(String(100))
    model = Column(String(100))

    # Location
    latitude = Column(Float)
    longitude = Column(Float)
    depth_cm = Column(Float)  # Installation depth
    zone = Column(String(50))  # Field zone identifier

    # Status
    status = Column(SQLEnum(SensorStatus), default=SensorStatus.ACTIVE)
    battery_level = Column(Float)  # 0-100
    last_communication = Column(DateTime)

    # Calibration
    calibration_date = Column(DateTime)
    calibration_params = Column(JSON)

    # Metadata
    installed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    field = relationship("Field", back_populates="soil_sensors")
    readings = relationship("SensorReading", back_populates="sensor", cascade="all, delete-orphan")


class WeatherStation(Base):
    """Weather station for local meteorological data."""

    __tablename__ = "weather_stations"

    id = Column(Integer, primary_key=True, index=True)
    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False)

    # Station identification
    station_id = Column(String(100), unique=True, nullable=False)
    name = Column(String(255))
    manufacturer = Column(String(100))

    # Location
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation = Column(Float)  # meters

    # Status
    status = Column(SQLEnum(SensorStatus), default=SensorStatus.ACTIVE)
    last_communication = Column(DateTime)

    # Capabilities
    has_rain_gauge = Column(Integer, default=1)
    has_wind_sensor = Column(Integer, default=1)
    has_solar_radiation = Column(Integer, default=1)
    has_soil_temp = Column(Integer, default=0)

    # Metadata
    installed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class SensorReading(Base):
    """Individual sensor reading with all measured parameters."""

    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(Integer, ForeignKey("soil_sensors.id"), nullable=False)

    # Timestamp
    timestamp = Column(DateTime, nullable=False, index=True)

    # Soil moisture readings at different depths
    moisture_15cm = Column(Float)  # Volumetric water content (0-1)
    moisture_30cm = Column(Float)
    moisture_60cm = Column(Float)

    # Temperature
    soil_temperature = Column(Float)  # Celsius

    # Electrical properties
    electrical_conductivity = Column(Float)  # dS/m (salinity indicator)

    # Nutrient levels (if sensor supports)
    nitrogen_ppm = Column(Float)
    phosphorus_ppm = Column(Float)
    potassium_ppm = Column(Float)

    # pH
    soil_ph = Column(Float)

    # Metadata
    quality_flag = Column(String(20))  # good, suspect, bad
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    sensor = relationship("SoilSensor", back_populates="readings")


class WeatherReading(Base):
    """Weather station reading with meteorological data."""

    __tablename__ = "weather_readings"

    id = Column(Integer, primary_key=True, index=True)
    station_id = Column(Integer, ForeignKey("weather_stations.id"), nullable=False)

    # Timestamp
    timestamp = Column(DateTime, nullable=False, index=True)

    # Temperature
    temperature = Column(Float)  # Celsius
    temperature_min = Column(Float)
    temperature_max = Column(Float)
    feels_like = Column(Float)

    # Humidity
    humidity = Column(Float)  # Percentage
    dew_point = Column(Float)  # Celsius

    # Precipitation
    precipitation = Column(Float)  # mm
    precipitation_probability = Column(Float)  # 0-1

    # Wind
    wind_speed = Column(Float)  # m/s
    wind_direction = Column(Float)  # degrees
    wind_gust = Column(Float)

    # Pressure
    pressure = Column(Float)  # hPa

    # Solar
    solar_radiation = Column(Float)  # W/m²
    uv_index = Column(Float)

    # Visibility and clouds
    visibility = Column(Float)  # km
    cloud_cover = Column(Float)  # percentage

    # Evapotranspiration (calculated)
    reference_et = Column(Float)  # mm/day

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
