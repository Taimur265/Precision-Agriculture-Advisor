"""Main Agriculture Advisor service that provides the primary interface."""

from datetime import datetime
from typing import Optional
from loguru import logger

from src.services.recommendation_engine import RecommendationEngine
from src.data_integration.farm_data import FarmDataService
from src.data_integration.satellite_client import SatelliteImageryClient
from src.data_integration.weather_client import WeatherDataClient
from src.data_integration.soil_sensors import SoilSensorManager


class AgricultureAdvisor:
    """Main advisor service that coordinates all functionality."""

    def __init__(self):
        self.recommendation_engine = RecommendationEngine()
        self.farm_service = FarmDataService()
        self.satellite_client = SatelliteImageryClient()
        self.weather_client = WeatherDataClient()
        self.soil_manager = SoilSensorManager()

    async def get_field_dashboard(self, field_id: int) -> dict:
        """
        Get comprehensive dashboard data for a field.

        Args:
            field_id: Field identifier

        Returns:
            Dictionary with dashboard data
        """
        logger.info(f"Getting dashboard for field {field_id}")

        # Get field information
        field = await self.farm_service.get_field(field_id)
        if not field:
            return {"error": f"Field {field_id} not found"}

        # Get active crop
        crop = await self.farm_service.get_active_crop(field_id)

        # Get current conditions
        latitude = field.get("centroid_lat", 42.0)
        longitude = field.get("centroid_lon", -93.6)

        weather = await self.weather_client.get_current_weather(latitude, longitude)
        soil = await self.soil_manager.get_moisture_summary(field_id)
        sensors = await self.soil_manager.get_sensor_health(field_id)

        # Get forecast
        forecast = await self.weather_client.get_forecast(latitude, longitude, days=7)

        # Generate recommendations if crop exists
        if crop:
            recommendations = await self.recommendation_engine.generate_daily_recommendations(
                field_id=field_id,
                crop_type=crop.get("crop_type", "corn"),
                growth_stage=crop.get("growth_stage", "vegetative"),
                acreage=field.get("acreage", 100),
                latitude=latitude,
                longitude=longitude,
                planting_date=datetime.fromisoformat(crop["planting_date"]) if crop.get("planting_date") else datetime.now(),
                target_yield=crop.get("target_yield", 180)
            )
        else:
            recommendations = {"recommendations": [], "alerts": []}

        return {
            "field_id": field_id,
            "generated_at": datetime.utcnow().isoformat(),
            "field_info": field,
            "current_crop": crop,
            "weather": {
                "current": weather,
                "forecast_summary": {
                    "next_7_days": [
                        {
                            "date": f["date"],
                            "temp_high": f["temperature_max"],
                            "temp_low": f["temperature_min"],
                            "precip_prob": f["precipitation_probability"]
                        }
                        for f in forecast[:7]
                    ]
                }
            },
            "soil_conditions": soil,
            "sensor_status": sensors,
            "recommendations_summary": recommendations.get("summary", {}),
            "top_recommendations": recommendations.get("recommendations", [])[:5],
            "alerts": recommendations.get("alerts", []),
            "yield_outlook": recommendations.get("yield_prediction", {}),
            "economic_outlook": recommendations.get("economic_outlook", {})
        }

    async def get_all_recommendations(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        latitude: float,
        longitude: float,
        planting_date: datetime,
        target_yield: float
    ) -> dict:
        """Get all recommendations for a field."""
        return await self.recommendation_engine.generate_daily_recommendations(
            field_id, crop_type, growth_stage, acreage,
            latitude, longitude, planting_date, target_yield
        )

    async def get_irrigation_recommendation(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        latitude: float,
        longitude: float
    ) -> dict:
        """Get irrigation recommendation for a field."""
        return await self.recommendation_engine.irrigation_optimizer.generate_irrigation_recommendation(
            field_id, crop_type, growth_stage, acreage, latitude, longitude
        )

    async def get_fertilization_recommendation(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        target_yield: float,
        acreage: float
    ) -> dict:
        """Get fertilization recommendation for a field."""
        return await self.recommendation_engine.nutrient_manager.generate_fertilization_recommendation(
            field_id, crop_type, growth_stage, target_yield, acreage
        )

    async def get_pest_disease_assessment(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        latitude: float,
        longitude: float,
        planting_date: datetime
    ) -> dict:
        """Get pest and disease assessment for a field."""
        return await self.recommendation_engine.pest_disease_manager.generate_ipm_recommendation(
            field_id, crop_type, growth_stage, latitude, longitude, planting_date
        )

    async def get_yield_prediction(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        planting_date: datetime,
        target_yield: float,
        latitude: float,
        longitude: float
    ) -> dict:
        """Get yield prediction for a field."""
        return await self.recommendation_engine.yield_predictor.predict_yield(
            field_id, crop_type, growth_stage, acreage,
            planting_date, target_yield, latitude, longitude
        )

    async def get_economic_analysis(
        self,
        field_id: int,
        crop_type: str,
        acreage: float,
        predicted_yield: float
    ) -> dict:
        """Get economic analysis for a field."""
        return await self.recommendation_engine.economic_analyzer.calculate_roi(
            field_id, crop_type, acreage, predicted_yield
        )

    async def get_weekly_plan(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        latitude: float,
        longitude: float,
        planting_date: datetime,
        target_yield: float
    ) -> dict:
        """Get weekly management plan for a field."""
        return await self.recommendation_engine.generate_weekly_plan(
            field_id, crop_type, growth_stage, acreage,
            latitude, longitude, planting_date, target_yield
        )

    async def close(self):
        """Close all services and clients."""
        await self.recommendation_engine.close()
        await self.satellite_client.close()
        await self.weather_client.close()
