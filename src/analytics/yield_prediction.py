"""Yield prediction module using integrated data streams."""

from datetime import datetime, timedelta
from typing import Optional
import numpy as np
from loguru import logger

from src.data_integration.weather_client import WeatherDataClient
from src.data_integration.satellite_client import SatelliteImageryClient
from src.data_integration.soil_sensors import SoilSensorManager
from config.settings import get_settings


class YieldPredictor:
    """Predictor for crop yield forecasting."""

    def __init__(self):
        self.settings = get_settings()
        self.weather_client = WeatherDataClient()
        self.satellite_client = SatelliteImageryClient()
        self.soil_manager = SoilSensorManager()

        # Crop yield potential and coefficients
        self.yield_potentials = {
            "corn": {
                "max_yield": 300,  # bushels/acre theoretical max
                "average_yield": 180,
                "price_per_bushel": 5.50
            },
            "soybeans": {
                "max_yield": 80,
                "average_yield": 50,
                "price_per_bushel": 13.00
            },
            "wheat": {
                "max_yield": 100,
                "average_yield": 55,
                "price_per_bushel": 7.00
            }
        }

    async def predict_yield(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        planting_date: datetime,
        target_yield: float,
        latitude: float,
        longitude: float,
        bbox: Optional[tuple] = None
    ) -> dict:
        """
        Generate yield prediction based on integrated data.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            growth_stage: Current growth stage
            acreage: Field size in acres
            planting_date: Date of planting
            target_yield: Target yield goal
            latitude: Field latitude
            longitude: Field longitude
            bbox: Bounding box for satellite data

        Returns:
            Dictionary with yield prediction
        """
        logger.info(f"Generating yield prediction for field {field_id}")

        # Gather input data
        soil_status = await self.soil_manager.get_moisture_summary(field_id)
        nutrient_status = await self.soil_manager.get_nutrient_status(field_id)

        # Get GDD accumulation
        gdd_data = await self.weather_client.get_growing_degree_days(
            latitude, longitude, planting_date
        )

        # Get vegetation indices
        if bbox:
            field_health = await self.satellite_client.analyze_field_health(field_id, bbox)
        else:
            # Use simulated data
            field_health = {
                "health_score": 78,
                "ndvi": {"mean": 0.65},
                "stress_areas_percent": 15
            }

        # Calculate yield factors
        weather_factor = await self._calculate_weather_factor(
            latitude, longitude, planting_date
        )
        soil_factor = self._calculate_soil_factor(soil_status, nutrient_status)
        vegetation_factor = self._calculate_vegetation_factor(
            field_health, growth_stage
        )
        gdd_factor = self._calculate_gdd_factor(
            gdd_data, crop_type, growth_stage
        )

        # Combine factors for prediction
        base_yield = self.yield_potentials.get(crop_type.lower(), {}).get(
            "average_yield", 150
        )

        # Weighted combination of factors
        combined_factor = (
            weather_factor * 0.3 +
            soil_factor * 0.25 +
            vegetation_factor * 0.30 +
            gdd_factor * 0.15
        )

        predicted_yield = base_yield * combined_factor
        predicted_yield = min(predicted_yield, target_yield * 1.2)  # Cap at 120% of target

        # Calculate confidence based on growth stage
        confidence = self._calculate_prediction_confidence(growth_stage)

        # Generate yield map (variability within field)
        yield_variability = self._estimate_yield_variability(field_health)

        # Economic projection
        economic = self._project_economics(
            predicted_yield, acreage, crop_type
        )

        return {
            "field_id": field_id,
            "prediction_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "growth_stage": growth_stage,
            "target_yield": target_yield,
            "predicted_yield": round(predicted_yield, 1),
            "yield_range": {
                "low": round(predicted_yield * 0.9, 1),
                "high": round(predicted_yield * 1.1, 1)
            },
            "confidence_score": confidence,
            "yield_factors": {
                "weather": round(weather_factor, 2),
                "soil": round(soil_factor, 2),
                "vegetation": round(vegetation_factor, 2),
                "gdd_progress": round(gdd_factor, 2)
            },
            "yield_variability": yield_variability,
            "total_production": round(predicted_yield * acreage, 0),
            "economic_projection": economic,
            "comparison_to_target": {
                "difference": round(predicted_yield - target_yield, 1),
                "percent": round((predicted_yield / target_yield - 1) * 100, 1)
            },
            "factors_affecting_yield": self._identify_limiting_factors(
                weather_factor, soil_factor, vegetation_factor
            ),
            "data_sources": [
                "soil_sensors",
                "satellite_imagery",
                "weather_data",
                "gdd_model"
            ]
        }

    async def _calculate_weather_factor(
        self,
        latitude: float,
        longitude: float,
        planting_date: datetime
    ) -> float:
        """Calculate weather impact factor on yield."""
        historical = await self.weather_client.get_historical_weather(
            latitude, longitude, planting_date, datetime.utcnow()
        )

        if not historical:
            return 1.0

        # Analyze temperature stress
        temp_stress = 0
        optimal_days = 0
        excessive_rain = 0

        for day in historical:
            temp = day["temperature_avg"]

            # Count stress days
            if temp < 10 or temp > 35:
                temp_stress += 1
            elif 20 <= temp <= 30:
                optimal_days += 1

            # Check precipitation
            precip = day.get("precipitation", 0)
            if precip > 50:  # > 50mm is excessive
                excessive_rain += 1

        total_days = len(historical)
        if total_days == 0:
            return 1.0

        # Calculate factor
        stress_ratio = temp_stress / total_days
        optimal_ratio = optimal_days / total_days

        weather_factor = 1.0 + (optimal_ratio * 0.2) - (stress_ratio * 0.3)
        weather_factor -= excessive_rain * 0.02

        return max(0.6, min(1.2, weather_factor))

    def _calculate_soil_factor(
        self, soil_status: dict, nutrient_status: dict
    ) -> float:
        """Calculate soil condition impact factor."""
        factor = 1.0

        # Moisture impact
        moisture_status = soil_status.get("status", "unknown")
        if moisture_status == "optimal":
            factor *= 1.05
        elif moisture_status in ["low", "high"]:
            factor *= 0.9
        elif moisture_status in ["critical_low", "critical_high"]:
            factor *= 0.75

        # Nutrient impact
        for nutrient in ["nitrogen", "phosphorus", "potassium"]:
            status = nutrient_status.get(nutrient, {}).get("status", "unknown")
            if status == "optimal":
                factor *= 1.02
            elif status == "deficient":
                factor *= 0.9
            elif status == "excess":
                factor *= 0.95

        # pH impact
        ph_status = nutrient_status.get("ph", {}).get("status", "unknown")
        if ph_status in ["too_acidic", "too_alkaline"]:
            factor *= 0.9

        return max(0.5, min(1.2, factor))

    def _calculate_vegetation_factor(
        self, field_health: dict, growth_stage: str
    ) -> float:
        """Calculate vegetation health impact factor."""
        ndvi_mean = field_health.get("ndvi", {}).get("mean", 0.6)
        stress_percent = field_health.get("stress_areas_percent", 10)

        # NDVI contribution
        if ndvi_mean >= 0.7:
            ndvi_factor = 1.1
        elif ndvi_mean >= 0.5:
            ndvi_factor = 1.0
        elif ndvi_mean >= 0.3:
            ndvi_factor = 0.85
        else:
            ndvi_factor = 0.7

        # Stress area penalty
        stress_penalty = stress_percent * 0.005

        # Growth stage adjustment (NDVI matters more in later stages)
        stage_weight = {
            "germination": 0.5,
            "seedling": 0.6,
            "vegetative": 0.8,
            "flowering": 1.0,
            "fruit_development": 1.0,
            "maturation": 0.9
        }
        weight = stage_weight.get(growth_stage.lower(), 0.8)

        factor = (ndvi_factor * weight + (1 - weight)) - stress_penalty

        return max(0.5, min(1.2, factor))

    def _calculate_gdd_factor(
        self, gdd_data: dict, crop_type: str, growth_stage: str
    ) -> float:
        """Calculate GDD progress factor."""
        current_gdd = gdd_data.get("total_gdd", 0)

        # Expected GDD by growth stage for corn
        expected_gdd = {
            "corn": {
                "germination": 100,
                "seedling": 300,
                "vegetative": 800,
                "flowering": 1400,
                "fruit_development": 2000,
                "maturation": 2500
            }
        }

        crop_gdd = expected_gdd.get(crop_type.lower(), expected_gdd["corn"])
        expected = crop_gdd.get(growth_stage.lower(), 1000)

        if expected == 0:
            return 1.0

        # Calculate if GDD is on track
        ratio = current_gdd / expected

        if ratio >= 0.9 and ratio <= 1.1:
            return 1.05  # On track
        elif ratio >= 0.8 and ratio <= 1.2:
            return 1.0
        elif ratio < 0.8:
            return 0.9  # Behind schedule
        else:
            return 0.95  # Ahead of schedule

    def _calculate_prediction_confidence(self, growth_stage: str) -> float:
        """Calculate prediction confidence based on growth stage."""
        # Confidence increases as crop matures
        confidence_by_stage = {
            "germination": 50,
            "seedling": 55,
            "vegetative": 65,
            "flowering": 75,
            "fruit_development": 85,
            "maturation": 90,
            "harvest": 95
        }
        return confidence_by_stage.get(growth_stage.lower(), 60)

    def _estimate_yield_variability(self, field_health: dict) -> dict:
        """Estimate yield variability within field."""
        ndvi_cv = field_health.get("ndvi", {}).get("cv")
        if ndvi_cv:
            variability_pct = ndvi_cv * 100
        else:
            variability_pct = 15  # Default

        return {
            "coefficient_of_variation": round(variability_pct, 1),
            "uniformity_rating": "good" if variability_pct < 15 else "moderate" if variability_pct < 25 else "poor",
            "zones_identified": 3  # Simplified
        }

    def _project_economics(
        self, predicted_yield: float, acreage: float, crop_type: str
    ) -> dict:
        """Project economic outcomes."""
        price = self.yield_potentials.get(crop_type.lower(), {}).get(
            "price_per_bushel", 5.0
        )

        total_production = predicted_yield * acreage
        gross_revenue = total_production * price

        return {
            "price_per_bushel": price,
            "total_production": round(total_production, 0),
            "gross_revenue": round(gross_revenue, 2),
            "revenue_per_acre": round(gross_revenue / acreage, 2) if acreage > 0 else 0
        }

    def _identify_limiting_factors(
        self, weather_factor: float, soil_factor: float, vegetation_factor: float
    ) -> list:
        """Identify factors limiting yield potential."""
        factors = []

        if weather_factor < 0.9:
            factors.append({
                "factor": "Weather stress",
                "impact": "negative",
                "recommendation": "Monitor upcoming weather and adjust management"
            })
        elif weather_factor > 1.05:
            factors.append({
                "factor": "Favorable weather",
                "impact": "positive",
                "recommendation": "Conditions supporting high yield potential"
            })

        if soil_factor < 0.9:
            factors.append({
                "factor": "Soil conditions",
                "impact": "negative",
                "recommendation": "Address moisture or nutrient deficiencies"
            })

        if vegetation_factor < 0.9:
            factors.append({
                "factor": "Crop health",
                "impact": "negative",
                "recommendation": "Scout for stress causes and treat accordingly"
            })

        if not factors:
            factors.append({
                "factor": "No significant limitations",
                "impact": "neutral",
                "recommendation": "Maintain current management practices"
            })

        return factors

    async def generate_yield_map(
        self, field_id: int, acreage: float, predicted_yield: float
    ) -> dict:
        """
        Generate spatial yield prediction map.

        Args:
            field_id: Field identifier
            acreage: Field size
            predicted_yield: Field average predicted yield

        Returns:
            Dictionary with zone-based yield predictions
        """
        # In production, this would use satellite imagery zones
        # Simplified zone-based prediction
        zones = [
            {"zone_id": "A", "area_acres": acreage * 0.3, "predicted_yield": predicted_yield * 1.1},
            {"zone_id": "B", "area_acres": acreage * 0.5, "predicted_yield": predicted_yield},
            {"zone_id": "C", "area_acres": acreage * 0.2, "predicted_yield": predicted_yield * 0.85}
        ]

        total_production = sum(z["area_acres"] * z["predicted_yield"] for z in zones)

        return {
            "field_id": field_id,
            "zones": zones,
            "weighted_average_yield": round(total_production / acreage, 1),
            "total_production": round(total_production, 0)
        }

    async def track_yield_progress(
        self, field_id: int, predictions_history: list
    ) -> dict:
        """
        Track yield prediction changes over time.

        Args:
            field_id: Field identifier
            predictions_history: List of previous predictions

        Returns:
            Dictionary with trend analysis
        """
        if len(predictions_history) < 2:
            return {"trend": "insufficient_data"}

        yields = [p["predicted_yield"] for p in predictions_history]

        # Calculate trend
        recent_avg = sum(yields[-3:]) / min(3, len(yields))
        early_avg = sum(yields[:3]) / min(3, len(yields))

        if recent_avg > early_avg * 1.05:
            trend = "improving"
        elif recent_avg < early_avg * 0.95:
            trend = "declining"
        else:
            trend = "stable"

        return {
            "field_id": field_id,
            "predictions_count": len(predictions_history),
            "trend": trend,
            "latest_prediction": yields[-1],
            "highest_prediction": max(yields),
            "lowest_prediction": min(yields)
        }

    async def close(self):
        """Close all clients."""
        await self.weather_client.close()
        await self.satellite_client.close()
