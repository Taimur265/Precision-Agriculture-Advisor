"""Soil sensor data management and processing."""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from src.models.sensors import SoilSensor, SensorReading, SensorStatus
from config.settings import get_settings


class SoilSensorManager:
    """Manager for soil sensor data collection and analysis."""

    def __init__(self, db_session: Optional[AsyncSession] = None):
        self.settings = get_settings()
        self.db = db_session

    async def get_latest_readings(
        self, field_id: int, hours: int = 24
    ) -> list[dict]:
        """
        Get latest sensor readings for a field.

        Args:
            field_id: Field identifier
            hours: Number of hours of data to retrieve

        Returns:
            List of sensor reading dictionaries
        """
        logger.info(f"Fetching sensor readings for field {field_id} (last {hours} hours)")

        if self.db is None:
            # Return simulated data if no database connection
            return self._generate_simulated_readings(field_id, hours)

        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        query = (
            select(SensorReading)
            .join(SoilSensor)
            .where(SoilSensor.field_id == field_id)
            .where(SensorReading.timestamp >= cutoff_time)
            .order_by(SensorReading.timestamp.desc())
        )

        result = await self.db.execute(query)
        readings = result.scalars().all()

        return [self._reading_to_dict(r) for r in readings]

    def _generate_simulated_readings(self, field_id: int, hours: int) -> list[dict]:
        """Generate simulated sensor readings for demonstration."""
        readings = []
        current_time = datetime.utcnow()

        for i in range(hours):
            timestamp = current_time - timedelta(hours=i)

            # Simulate realistic soil moisture patterns
            # Moisture decreases during day, increases at night
            hour_of_day = timestamp.hour
            base_moisture = 0.30

            if 6 <= hour_of_day <= 18:
                # Daytime - moisture decreases
                moisture_adjustment = -0.02 * ((hour_of_day - 6) / 12)
            else:
                # Night - moisture stable or slightly increasing
                moisture_adjustment = 0.01

            readings.append({
                "sensor_id": f"sensor_{field_id}_1",
                "timestamp": timestamp.isoformat(),
                "moisture_15cm": round(base_moisture + moisture_adjustment + 0.02, 3),
                "moisture_30cm": round(base_moisture + moisture_adjustment, 3),
                "moisture_60cm": round(base_moisture + moisture_adjustment - 0.02, 3),
                "soil_temperature": round(22 + 5 * (hour_of_day - 12) / 12, 1),
                "electrical_conductivity": round(1.2 + 0.1 * (i % 5), 2),
                "nitrogen_ppm": round(45 + (i % 10), 1),
                "phosphorus_ppm": round(25 + (i % 5), 1),
                "potassium_ppm": round(180 + (i % 15), 1),
                "soil_ph": round(6.5 + 0.1 * (i % 3), 2)
            })

        return readings

    def _reading_to_dict(self, reading: SensorReading) -> dict:
        """Convert SensorReading model to dictionary."""
        return {
            "sensor_id": reading.sensor_id,
            "timestamp": reading.timestamp.isoformat(),
            "moisture_15cm": reading.moisture_15cm,
            "moisture_30cm": reading.moisture_30cm,
            "moisture_60cm": reading.moisture_60cm,
            "soil_temperature": reading.soil_temperature,
            "electrical_conductivity": reading.electrical_conductivity,
            "nitrogen_ppm": reading.nitrogen_ppm,
            "phosphorus_ppm": reading.phosphorus_ppm,
            "potassium_ppm": reading.potassium_ppm,
            "soil_ph": reading.soil_ph,
            "quality_flag": reading.quality_flag
        }

    async def get_moisture_summary(self, field_id: int) -> dict:
        """
        Get soil moisture summary statistics for a field.

        Args:
            field_id: Field identifier

        Returns:
            Dictionary with moisture summary
        """
        readings = await self.get_latest_readings(field_id, hours=24)

        if not readings:
            return {
                "field_id": field_id,
                "status": "no_data",
                "message": "No sensor readings available"
            }

        # Calculate averages for each depth
        moisture_15 = [r["moisture_15cm"] for r in readings if r["moisture_15cm"]]
        moisture_30 = [r["moisture_30cm"] for r in readings if r["moisture_30cm"]]
        moisture_60 = [r["moisture_60cm"] for r in readings if r["moisture_60cm"]]

        avg_15 = sum(moisture_15) / len(moisture_15) if moisture_15 else None
        avg_30 = sum(moisture_30) / len(moisture_30) if moisture_30 else None
        avg_60 = sum(moisture_60) / len(moisture_60) if moisture_60 else None

        # Determine overall status based on thresholds
        root_zone_avg = avg_30 if avg_30 else avg_15

        if root_zone_avg is None:
            status = "unknown"
        elif root_zone_avg < self.settings.soil_moisture_critical_low:
            status = "critical_low"
        elif root_zone_avg < self.settings.soil_moisture_optimal_low:
            status = "low"
        elif root_zone_avg > self.settings.soil_moisture_critical_high:
            status = "critical_high"
        elif root_zone_avg > self.settings.soil_moisture_optimal_high:
            status = "high"
        else:
            status = "optimal"

        return {
            "field_id": field_id,
            "timestamp": datetime.utcnow().isoformat(),
            "moisture_15cm_avg": round(avg_15, 3) if avg_15 else None,
            "moisture_30cm_avg": round(avg_30, 3) if avg_30 else None,
            "moisture_60cm_avg": round(avg_60, 3) if avg_60 else None,
            "status": status,
            "readings_count": len(readings),
            "optimal_range": {
                "low": self.settings.soil_moisture_optimal_low,
                "high": self.settings.soil_moisture_optimal_high
            }
        }

    async def get_nutrient_status(self, field_id: int) -> dict:
        """
        Get soil nutrient status summary.

        Args:
            field_id: Field identifier

        Returns:
            Dictionary with nutrient levels and recommendations
        """
        readings = await self.get_latest_readings(field_id, hours=24)

        if not readings:
            return {
                "field_id": field_id,
                "status": "no_data"
            }

        # Get most recent readings with nutrient data
        recent_n = [r["nitrogen_ppm"] for r in readings[:6] if r.get("nitrogen_ppm")]
        recent_p = [r["phosphorus_ppm"] for r in readings[:6] if r.get("phosphorus_ppm")]
        recent_k = [r["potassium_ppm"] for r in readings[:6] if r.get("potassium_ppm")]
        recent_ph = [r["soil_ph"] for r in readings[:6] if r.get("soil_ph")]

        avg_n = sum(recent_n) / len(recent_n) if recent_n else None
        avg_p = sum(recent_p) / len(recent_p) if recent_p else None
        avg_k = sum(recent_k) / len(recent_k) if recent_k else None
        avg_ph = sum(recent_ph) / len(recent_ph) if recent_ph else None

        # Evaluate nutrient levels (simplified thresholds)
        n_status = self._evaluate_nutrient(avg_n, 20, 40, 80) if avg_n else "unknown"
        p_status = self._evaluate_nutrient(avg_p, 10, 20, 50) if avg_p else "unknown"
        k_status = self._evaluate_nutrient(avg_k, 100, 150, 250) if avg_k else "unknown"

        # pH evaluation
        if avg_ph:
            if avg_ph < 5.5:
                ph_status = "too_acidic"
            elif avg_ph < 6.0:
                ph_status = "slightly_acidic"
            elif avg_ph <= 7.0:
                ph_status = "optimal"
            elif avg_ph <= 7.5:
                ph_status = "slightly_alkaline"
            else:
                ph_status = "too_alkaline"
        else:
            ph_status = "unknown"

        return {
            "field_id": field_id,
            "timestamp": datetime.utcnow().isoformat(),
            "nitrogen": {
                "value_ppm": round(avg_n, 1) if avg_n else None,
                "status": n_status
            },
            "phosphorus": {
                "value_ppm": round(avg_p, 1) if avg_p else None,
                "status": p_status
            },
            "potassium": {
                "value_ppm": round(avg_k, 1) if avg_k else None,
                "status": k_status
            },
            "ph": {
                "value": round(avg_ph, 2) if avg_ph else None,
                "status": ph_status
            }
        }

    def _evaluate_nutrient(
        self, value: float, low: float, medium: float, high: float
    ) -> str:
        """Evaluate nutrient level against thresholds."""
        if value < low:
            return "deficient"
        elif value < medium:
            return "low"
        elif value <= high:
            return "optimal"
        else:
            return "excess"

    async def get_sensor_health(self, field_id: int) -> list[dict]:
        """
        Get health status of all sensors in a field.

        Args:
            field_id: Field identifier

        Returns:
            List of sensor health status dictionaries
        """
        # In production, this would query actual sensor status
        # Return simulated data for demonstration
        return [
            {
                "sensor_id": f"sensor_{field_id}_1",
                "name": "Zone A - North",
                "status": "active",
                "battery_level": 85,
                "last_communication": (datetime.utcnow() - timedelta(minutes=15)).isoformat(),
                "signal_strength": "good"
            },
            {
                "sensor_id": f"sensor_{field_id}_2",
                "name": "Zone A - South",
                "status": "active",
                "battery_level": 72,
                "last_communication": (datetime.utcnow() - timedelta(minutes=20)).isoformat(),
                "signal_strength": "good"
            },
            {
                "sensor_id": f"sensor_{field_id}_3",
                "name": "Zone B - Center",
                "status": "active",
                "battery_level": 45,
                "last_communication": (datetime.utcnow() - timedelta(minutes=30)).isoformat(),
                "signal_strength": "moderate"
            }
        ]

    async def calculate_water_depletion(
        self, field_id: int, field_capacity: float = 0.35, wilting_point: float = 0.15
    ) -> dict:
        """
        Calculate soil water depletion level.

        Args:
            field_id: Field identifier
            field_capacity: Soil field capacity (volumetric)
            wilting_point: Permanent wilting point (volumetric)

        Returns:
            Dictionary with water depletion analysis
        """
        moisture_summary = await self.get_moisture_summary(field_id)

        if moisture_summary["status"] == "no_data":
            return moisture_summary

        # Calculate depletion for root zone (30cm)
        current_moisture = moisture_summary.get("moisture_30cm_avg")

        if current_moisture is None:
            current_moisture = moisture_summary.get("moisture_15cm_avg")

        if current_moisture is None:
            return {
                "field_id": field_id,
                "status": "insufficient_data"
            }

        # Available water capacity
        awc = field_capacity - wilting_point

        # Current available water
        current_aw = max(0, current_moisture - wilting_point)

        # Depletion percentage
        depletion = (1 - current_aw / awc) * 100 if awc > 0 else 0

        # Management allowable depletion (typically 50% for most crops)
        mad = 50

        return {
            "field_id": field_id,
            "timestamp": datetime.utcnow().isoformat(),
            "current_moisture": round(current_moisture, 3),
            "field_capacity": field_capacity,
            "wilting_point": wilting_point,
            "available_water": round(current_aw, 3),
            "depletion_percent": round(depletion, 1),
            "management_allowable_depletion": mad,
            "irrigation_needed": depletion > mad,
            "status": "needs_irrigation" if depletion > mad else "adequate"
        }
