"""Irrigation optimization module for water management decisions."""

from datetime import datetime, timedelta
from typing import Optional
from loguru import logger

from src.data_integration.weather_client import WeatherDataClient
from src.data_integration.soil_sensors import SoilSensorManager
from src.data_integration.satellite_client import SatelliteImageryClient
from config.settings import get_settings


class IrrigationOptimizer:
    """Optimizer for irrigation scheduling and water management."""

    def __init__(self):
        self.settings = get_settings()
        self.weather_client = WeatherDataClient()
        self.soil_manager = SoilSensorManager()
        self.satellite_client = SatelliteImageryClient()

        # Crop coefficients (Kc) by growth stage
        self.crop_coefficients = {
            "corn": {
                "germination": 0.3,
                "seedling": 0.4,
                "vegetative": 0.8,
                "flowering": 1.2,
                "fruit_development": 1.15,
                "maturation": 0.8,
                "harvest": 0.5
            },
            "soybeans": {
                "germination": 0.3,
                "seedling": 0.4,
                "vegetative": 0.75,
                "flowering": 1.15,
                "fruit_development": 1.1,
                "maturation": 0.7,
                "harvest": 0.4
            },
            "wheat": {
                "germination": 0.3,
                "seedling": 0.4,
                "vegetative": 0.7,
                "flowering": 1.15,
                "fruit_development": 1.1,
                "maturation": 0.65,
                "harvest": 0.4
            }
        }

    async def generate_irrigation_recommendation(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        latitude: float,
        longitude: float,
        irrigation_type: str = "center_pivot",
        irrigation_efficiency: float = 0.85
    ) -> dict:
        """
        Generate comprehensive irrigation recommendation.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            growth_stage: Current growth stage
            acreage: Field size in acres
            latitude: Field latitude
            longitude: Field longitude
            irrigation_type: Type of irrigation system
            irrigation_efficiency: System efficiency (0-1)

        Returns:
            Dictionary with irrigation recommendation
        """
        logger.info(f"Generating irrigation recommendation for field {field_id}")

        # Gather all data inputs
        soil_status = await self.soil_manager.get_moisture_summary(field_id)
        depletion = await self.soil_manager.calculate_water_depletion(field_id)
        weather_current = await self.weather_client.get_current_weather(latitude, longitude)
        forecast = await self.weather_client.get_forecast(latitude, longitude, days=7)

        # Calculate crop water requirement
        water_req = await self._calculate_crop_water_requirement(
            latitude, longitude, crop_type, growth_stage
        )

        # Analyze forecast for precipitation
        precip_analysis = self._analyze_precipitation_forecast(forecast)

        # Make irrigation decision
        decision = self._make_irrigation_decision(
            soil_status,
            depletion,
            water_req,
            precip_analysis,
            weather_current
        )

        # Calculate application parameters
        application = self._calculate_application_parameters(
            decision,
            acreage,
            irrigation_type,
            irrigation_efficiency
        )

        # Estimate costs
        cost_estimate = self._estimate_irrigation_cost(
            application,
            acreage
        )

        return {
            "field_id": field_id,
            "recommendation_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "growth_stage": growth_stage,
            "current_conditions": {
                "soil_moisture_status": soil_status["status"],
                "soil_moisture_avg": soil_status.get("moisture_30cm_avg"),
                "depletion_percent": depletion.get("depletion_percent"),
                "temperature": weather_current["temperature"],
                "humidity": weather_current["humidity"],
                "wind_speed": weather_current["wind_speed"]
            },
            "water_requirement": water_req,
            "precipitation_forecast": precip_analysis,
            "decision": decision,
            "application": application,
            "cost_estimate": cost_estimate,
            "confidence_score": self._calculate_confidence_score(
                soil_status, forecast, depletion
            ),
            "data_sources": [
                "soil_sensors",
                "weather_forecast",
                "crop_coefficients"
            ]
        }

    async def _calculate_crop_water_requirement(
        self,
        latitude: float,
        longitude: float,
        crop_type: str,
        growth_stage: str
    ) -> dict:
        """Calculate daily crop water requirement using ET."""
        # Get reference ET from weather data
        weather = await self.weather_client.get_current_weather(latitude, longitude)

        # Use temperature and solar radiation for simple ET estimate
        temp = weather["temperature"]
        solar_rad = weather.get("solar_radiation", 700)
        humidity = weather["humidity"]
        wind = weather["wind_speed"]

        # Simplified Penman-Monteith calculation
        reference_et = self.weather_client._calculate_reference_et(
            temp, humidity, wind, solar_rad
        )

        # Get crop coefficient
        kc = self.crop_coefficients.get(crop_type.lower(), {}).get(
            growth_stage.lower(), 1.0
        )

        # Crop ET = Kc * ET0
        crop_et = reference_et * kc

        return {
            "reference_et_mm": round(reference_et, 2),
            "crop_coefficient": kc,
            "crop_et_mm": round(crop_et, 2),
            "crop_et_inches": round(crop_et / 25.4, 3),
            "daily_requirement_inches": round(crop_et / 25.4, 3)
        }

    def _analyze_precipitation_forecast(self, forecast: list[dict]) -> dict:
        """Analyze precipitation forecast for irrigation planning."""
        total_precip = 0
        high_prob_precip = 0
        precip_days = []

        for day in forecast[:7]:
            precip_amount = day.get("precipitation_amount", 0)
            precip_prob = day.get("precipitation_probability", 0)

            total_precip += precip_amount

            if precip_prob >= 60:
                high_prob_precip += precip_amount
                precip_days.append({
                    "date": day["date"],
                    "amount_mm": precip_amount,
                    "probability": precip_prob
                })

        return {
            "total_forecast_mm": round(total_precip, 1),
            "high_probability_mm": round(high_prob_precip, 1),
            "high_probability_inches": round(high_prob_precip / 25.4, 2),
            "rain_days": len(precip_days),
            "rain_events": precip_days,
            "should_wait": high_prob_precip > 10 and len(precip_days) > 0
        }

    def _make_irrigation_decision(
        self,
        soil_status: dict,
        depletion: dict,
        water_req: dict,
        precip_analysis: dict,
        weather: dict
    ) -> dict:
        """Make irrigation decision based on all inputs."""
        # Extract key metrics
        moisture_status = soil_status.get("status", "unknown")
        depletion_pct = depletion.get("depletion_percent", 50)
        daily_et = water_req.get("crop_et_inches", 0.2)
        expected_rain = precip_analysis.get("high_probability_inches", 0)

        # Decision logic
        irrigate = False
        urgency = "none"
        reasoning = []

        if moisture_status in ["critical_low"]:
            irrigate = True
            urgency = "critical"
            reasoning.append("Soil moisture is critically low")
        elif moisture_status == "low":
            if expected_rain < daily_et * 2:
                irrigate = True
                urgency = "high"
                reasoning.append("Soil moisture is low with insufficient rain forecast")
            else:
                irrigate = False
                reasoning.append("Soil moisture is low but rain expected")
        elif depletion_pct > 50:
            if expected_rain < daily_et:
                irrigate = True
                urgency = "medium"
                reasoning.append("Soil water depletion exceeds 50% MAD threshold")
            else:
                irrigate = False
                reasoning.append("Depletion high but rain expected")

        # Wind check for irrigation timing
        if irrigate and weather.get("wind_speed", 0) > 8:
            reasoning.append("High winds - consider irrigation during calmer conditions")

        # Rain check
        if precip_analysis.get("should_wait"):
            if urgency != "critical":
                irrigate = False
                reasoning.append("Significant rain forecast - recommend waiting")

        # Calculate amount needed
        if irrigate:
            # Target refill to optimal range
            target_moisture = self.settings.soil_moisture_optimal_high
            current_moisture = soil_status.get("moisture_30cm_avg", 0.25)
            deficit_vol = max(0, target_moisture - current_moisture)
            # Convert to inches (assuming 12-inch root zone)
            amount_needed = deficit_vol * 12
        else:
            amount_needed = 0

        return {
            "irrigate": irrigate,
            "urgency": urgency,
            "amount_inches": round(amount_needed, 2),
            "amount_mm": round(amount_needed * 25.4, 1),
            "reasoning": reasoning,
            "optimal_window": self._calculate_optimal_window(urgency, precip_analysis)
        }

    def _calculate_optimal_window(self, urgency: str, precip_analysis: dict) -> dict:
        """Calculate optimal irrigation window."""
        now = datetime.utcnow()

        if urgency == "critical":
            start = now
            end = now + timedelta(hours=12)
        elif urgency == "high":
            start = now + timedelta(hours=6)
            end = now + timedelta(hours=36)
        elif urgency == "medium":
            start = now + timedelta(hours=12)
            end = now + timedelta(hours=48)
        else:
            start = None
            end = None

        # Avoid scheduling before expected rain
        if precip_analysis.get("rain_events"):
            first_rain = precip_analysis["rain_events"][0]["date"]
            rain_date = datetime.fromisoformat(first_rain)
            if start and rain_date < start:
                start = None
                end = None

        return {
            "start": start.isoformat() if start else None,
            "end": end.isoformat() if end else None
        }

    def _calculate_application_parameters(
        self,
        decision: dict,
        acreage: float,
        irrigation_type: str,
        efficiency: float
    ) -> dict:
        """Calculate irrigation application parameters."""
        if not decision["irrigate"]:
            return {
                "apply": False,
                "gross_amount_inches": 0,
                "duration_hours": 0,
                "volume_gallons": 0
            }

        net_amount = decision["amount_inches"]
        gross_amount = net_amount / efficiency

        # Calculate volume (1 acre-inch = 27,154 gallons)
        volume_gallons = gross_amount * acreage * 27154

        # Estimate duration based on system type
        application_rates = {
            "center_pivot": 0.5,  # inches per hour
            "drip": 0.1,
            "sprinkler": 0.4,
            "flood": 2.0
        }
        rate = application_rates.get(irrigation_type, 0.4)
        duration_hours = gross_amount / rate

        return {
            "apply": True,
            "net_amount_inches": round(net_amount, 2),
            "gross_amount_inches": round(gross_amount, 2),
            "duration_hours": round(duration_hours, 1),
            "volume_gallons": round(volume_gallons, 0),
            "volume_acre_feet": round(volume_gallons / 325851, 2),
            "irrigation_type": irrigation_type,
            "efficiency": efficiency
        }

    def _estimate_irrigation_cost(self, application: dict, acreage: float) -> dict:
        """Estimate irrigation cost."""
        if not application.get("apply"):
            return {"total_cost": 0}

        gross_inches = application.get("gross_amount_inches", 0)
        water_cost = gross_inches * acreage * self.settings.default_water_cost_per_acre_inch

        # Energy cost estimate
        energy_cost = application.get("duration_hours", 0) * 5  # $5/hour estimate

        total_cost = water_cost + energy_cost

        return {
            "water_cost": round(water_cost, 2),
            "energy_cost": round(energy_cost, 2),
            "total_cost": round(total_cost, 2),
            "cost_per_acre": round(total_cost / acreage, 2) if acreage > 0 else 0
        }

    def _calculate_confidence_score(
        self,
        soil_status: dict,
        forecast: list,
        depletion: dict
    ) -> float:
        """Calculate confidence score for the recommendation."""
        score = 100.0

        # Reduce confidence for missing data
        if soil_status.get("status") == "no_data":
            score -= 30
        elif soil_status.get("readings_count", 0) < 6:
            score -= 10

        if not depletion.get("current_moisture"):
            score -= 20

        # Weather forecast uncertainty increases over time
        if len(forecast) < 3:
            score -= 15

        return max(0, min(100, score))

    async def get_water_use_efficiency(
        self, field_id: int, season_start: datetime
    ) -> dict:
        """
        Calculate water use efficiency for the season.

        Args:
            field_id: Field identifier
            season_start: Start of growing season

        Returns:
            Dictionary with water use efficiency metrics
        """
        # In production, this would aggregate actual irrigation records
        # and yield data
        return {
            "field_id": field_id,
            "season_start": season_start.isoformat(),
            "total_irrigation_inches": 12.5,
            "total_precipitation_inches": 18.3,
            "total_water_inches": 30.8,
            "estimated_yield_bushels_acre": 195,
            "water_use_efficiency": round(195 / 30.8, 1),  # bushels per acre-inch
            "irrigation_efficiency_rating": "good"
        }

    async def close(self):
        """Close all clients."""
        await self.weather_client.close()
        await self.satellite_client.close()
