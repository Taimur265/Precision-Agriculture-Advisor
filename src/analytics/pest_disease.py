"""Pest and disease management module."""

from datetime import datetime, timedelta
from typing import Optional
from loguru import logger

from src.data_integration.weather_client import WeatherDataClient
from src.data_integration.satellite_client import SatelliteImageryClient
from config.settings import get_settings


class PestDiseaseManager:
    """Manager for pest and disease risk assessment and management."""

    def __init__(self):
        self.settings = get_settings()
        self.weather_client = WeatherDataClient()
        self.satellite_client = SatelliteImageryClient()

        # Disease risk models (simplified degree-day and humidity thresholds)
        self.disease_models = {
            "gray_leaf_spot": {
                "humidity_threshold": 90,
                "temp_min": 22,
                "temp_max": 32,
                "hours_required": 12,
                "crops": ["corn"]
            },
            "northern_corn_leaf_blight": {
                "humidity_threshold": 90,
                "temp_min": 18,
                "temp_max": 27,
                "hours_required": 6,
                "crops": ["corn"]
            },
            "sudden_death_syndrome": {
                "humidity_threshold": 85,
                "temp_min": 15,
                "temp_max": 25,
                "hours_required": 48,
                "crops": ["soybeans"]
            },
            "white_mold": {
                "humidity_threshold": 85,
                "temp_min": 15,
                "temp_max": 25,
                "hours_required": 24,
                "crops": ["soybeans"]
            },
            "fusarium_head_blight": {
                "humidity_threshold": 90,
                "temp_min": 15,
                "temp_max": 30,
                "hours_required": 48,
                "crops": ["wheat"]
            }
        }

        # Pest degree-day models
        self.pest_models = {
            "corn_rootworm": {
                "base_temp": 11,
                "egg_hatch_gdd": 380,
                "adult_emergence_gdd": 700,
                "crops": ["corn"]
            },
            "european_corn_borer": {
                "base_temp": 10,
                "first_flight_gdd": 450,
                "egg_laying_gdd": 600,
                "crops": ["corn"]
            },
            "soybean_aphid": {
                "base_temp": 8,
                "first_appearance_gdd": 500,
                "peak_gdd": 1500,
                "crops": ["soybeans"]
            },
            "bean_leaf_beetle": {
                "base_temp": 10,
                "emergence_gdd": 400,
                "crops": ["soybeans"]
            }
        }

    async def assess_disease_risk(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        latitude: float,
        longitude: float
    ) -> dict:
        """
        Assess disease risk based on weather conditions.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            growth_stage: Current growth stage
            latitude: Field latitude
            longitude: Field longitude

        Returns:
            Dictionary with disease risk assessment
        """
        logger.info(f"Assessing disease risk for field {field_id}")

        # Get weather data
        current_weather = await self.weather_client.get_current_weather(latitude, longitude)
        forecast = await self.weather_client.get_forecast(latitude, longitude, days=7)
        historical = await self.weather_client.get_historical_weather(
            latitude, longitude,
            datetime.utcnow() - timedelta(days=14),
            datetime.utcnow()
        )

        # Assess risk for relevant diseases
        disease_risks = []
        for disease_name, model in self.disease_models.items():
            if crop_type.lower() in model["crops"]:
                risk = self._calculate_disease_risk(
                    disease_name, model, current_weather, historical, forecast
                )
                disease_risks.append(risk)

        # Sort by risk level
        disease_risks.sort(key=lambda x: self._risk_score(x["risk_level"]), reverse=True)

        # Overall risk assessment
        overall_risk = self._calculate_overall_risk(disease_risks)

        return {
            "field_id": field_id,
            "assessment_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "growth_stage": growth_stage,
            "current_conditions": {
                "temperature": current_weather["temperature"],
                "humidity": current_weather["humidity"],
                "precipitation": current_weather["precipitation"]
            },
            "disease_risks": disease_risks,
            "overall_risk_level": overall_risk["level"],
            "overall_risk_score": overall_risk["score"],
            "recommendations": self._generate_disease_recommendations(
                disease_risks, growth_stage
            ),
            "scouting_priority": overall_risk["scouting_priority"]
        }

    def _calculate_disease_risk(
        self,
        disease_name: str,
        model: dict,
        current: dict,
        historical: list,
        forecast: list
    ) -> dict:
        """Calculate risk for a specific disease."""
        # Check recent conditions
        favorable_hours = 0
        for day in historical[-7:]:
            if (day["temperature_avg"] >= model["temp_min"] and
                day["temperature_avg"] <= model["temp_max"] and
                day["humidity_avg"] >= model["humidity_threshold"]):
                favorable_hours += 24

        # Forecast risk
        forecast_favorable = 0
        for day in forecast[:5]:
            temp_ok = model["temp_min"] <= day["temperature_avg"] <= model["temp_max"]
            humidity_ok = day.get("humidity_avg", 70) >= model["humidity_threshold"]
            rain_expected = day.get("precipitation_probability", 0) > 50

            if temp_ok and (humidity_ok or rain_expected):
                forecast_favorable += 1

        # Determine risk level
        if favorable_hours >= model["hours_required"] * 2:
            risk_level = "high"
        elif favorable_hours >= model["hours_required"]:
            risk_level = "moderate"
        elif forecast_favorable >= 3:
            risk_level = "moderate"
        elif favorable_hours >= model["hours_required"] / 2 or forecast_favorable >= 2:
            risk_level = "low"
        else:
            risk_level = "minimal"

        return {
            "disease": disease_name.replace("_", " ").title(),
            "risk_level": risk_level,
            "favorable_hours_past_week": favorable_hours,
            "favorable_days_forecast": forecast_favorable,
            "conditions_threshold": model["hours_required"],
            "description": self._get_disease_description(disease_name)
        }

    async def assess_pest_risk(
        self,
        field_id: int,
        crop_type: str,
        latitude: float,
        longitude: float,
        planting_date: datetime
    ) -> dict:
        """
        Assess pest risk based on degree-day models.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            latitude: Field latitude
            longitude: Field longitude
            planting_date: Date of planting

        Returns:
            Dictionary with pest risk assessment
        """
        logger.info(f"Assessing pest risk for field {field_id}")

        # Calculate accumulated GDD for relevant pests
        pest_risks = []

        for pest_name, model in self.pest_models.items():
            if crop_type.lower() in model["crops"]:
                gdd_data = await self.weather_client.get_growing_degree_days(
                    latitude, longitude, planting_date,
                    base_temp=model["base_temp"]
                )

                risk = self._calculate_pest_risk(pest_name, model, gdd_data)
                pest_risks.append(risk)

        # Sort by urgency
        pest_risks.sort(key=lambda x: x.get("days_to_threshold", 999))

        return {
            "field_id": field_id,
            "assessment_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "planting_date": planting_date.isoformat(),
            "pest_risks": pest_risks,
            "scouting_recommendations": self._generate_pest_scouting_recommendations(pest_risks),
            "treatment_thresholds": self._get_treatment_thresholds(crop_type)
        }

    def _calculate_pest_risk(
        self, pest_name: str, model: dict, gdd_data: dict
    ) -> dict:
        """Calculate pest risk based on degree-day accumulation."""
        current_gdd = gdd_data["total_gdd"]

        # Check different life stage thresholds
        thresholds = []
        for key, value in model.items():
            if key.endswith("_gdd"):
                stage_name = key.replace("_gdd", "").replace("_", " ").title()
                thresholds.append({
                    "stage": stage_name,
                    "gdd_required": value,
                    "reached": current_gdd >= value,
                    "percent_complete": min(100, round(current_gdd / value * 100, 1))
                })

        # Determine current status
        active_stages = [t for t in thresholds if t["reached"]]
        if active_stages:
            current_status = active_stages[-1]["stage"]
            risk_level = "high" if len(active_stages) > 1 else "moderate"
        elif thresholds and thresholds[0]["percent_complete"] > 75:
            current_status = f"Approaching {thresholds[0]['stage']}"
            risk_level = "moderate"
        else:
            current_status = "Pre-emergence"
            risk_level = "low"

        # Estimate days to next threshold
        pending_thresholds = [t for t in thresholds if not t["reached"]]
        if pending_thresholds:
            gdd_needed = pending_thresholds[0]["gdd_required"] - current_gdd
            # Assume ~15 GDD per day average
            days_to_threshold = round(gdd_needed / 15)
        else:
            days_to_threshold = None

        return {
            "pest": pest_name.replace("_", " ").title(),
            "current_gdd": round(current_gdd, 1),
            "base_temperature": model["base_temp"],
            "current_status": current_status,
            "risk_level": risk_level,
            "life_stages": thresholds,
            "days_to_threshold": days_to_threshold,
            "description": self._get_pest_description(pest_name)
        }

    def _risk_score(self, risk_level: str) -> int:
        """Convert risk level to numeric score for sorting."""
        scores = {"high": 4, "moderate": 3, "low": 2, "minimal": 1}
        return scores.get(risk_level, 0)

    def _calculate_overall_risk(self, disease_risks: list) -> dict:
        """Calculate overall disease risk."""
        if not disease_risks:
            return {"level": "minimal", "score": 0, "scouting_priority": "low"}

        max_score = max(self._risk_score(r["risk_level"]) for r in disease_risks)
        high_count = sum(1 for r in disease_risks if r["risk_level"] == "high")

        if max_score >= 4 or high_count >= 2:
            return {"level": "high", "score": max_score, "scouting_priority": "immediate"}
        elif max_score >= 3:
            return {"level": "moderate", "score": max_score, "scouting_priority": "this_week"}
        else:
            return {"level": "low", "score": max_score, "scouting_priority": "routine"}

    def _generate_disease_recommendations(
        self, disease_risks: list, growth_stage: str
    ) -> list:
        """Generate disease management recommendations."""
        recommendations = []

        high_risks = [r for r in disease_risks if r["risk_level"] in ["high", "moderate"]]

        if high_risks:
            recommendations.append(
                f"Scout fields for symptoms of: {', '.join(r['disease'] for r in high_risks)}"
            )

            if growth_stage in ["flowering", "fruit_development"]:
                recommendations.append(
                    "Consider preventive fungicide application - critical growth stages"
                )
            else:
                recommendations.append(
                    "Monitor conditions closely - apply fungicide if symptoms appear"
                )

        recommendations.extend([
            "Maintain good air circulation by managing canopy density",
            "Avoid overhead irrigation during high humidity periods",
            "Review resistant variety options for future seasons"
        ])

        return recommendations

    def _generate_pest_scouting_recommendations(self, pest_risks: list) -> list:
        """Generate pest scouting recommendations."""
        recommendations = []

        for risk in pest_risks:
            if risk["risk_level"] in ["high", "moderate"]:
                recommendations.append(
                    f"Scout for {risk['pest']} - {risk['current_status']}"
                )
            elif risk.get("days_to_threshold") and risk["days_to_threshold"] <= 7:
                recommendations.append(
                    f"Prepare for {risk['pest']} - threshold in ~{risk['days_to_threshold']} days"
                )

        if not recommendations:
            recommendations.append("Continue routine scouting schedule")

        return recommendations

    def _get_treatment_thresholds(self, crop_type: str) -> dict:
        """Get economic treatment thresholds for pests."""
        thresholds = {
            "corn": {
                "corn_rootworm_adults": "5 beetles per plant during silking",
                "european_corn_borer": "50% plants with egg masses",
                "corn_earworm": "Economic threshold varies by market price"
            },
            "soybeans": {
                "soybean_aphid": "250 aphids per plant with increasing population",
                "bean_leaf_beetle": "25% defoliation (vegetative), 10% pod damage",
                "two_spotted_spider_mite": "20-25% discoloration with dry conditions"
            },
            "wheat": {
                "aphids": "80% of tillers with aphids during boot stage",
                "armyworm": "4-5 larvae per square foot"
            }
        }
        return thresholds.get(crop_type.lower(), {})

    def _get_disease_description(self, disease_name: str) -> str:
        """Get brief description of disease."""
        descriptions = {
            "gray_leaf_spot": "Fungal disease causing rectangular lesions on leaves",
            "northern_corn_leaf_blight": "Cigar-shaped gray-green lesions on leaves",
            "sudden_death_syndrome": "Root rot and leaf scorch during reproductive stages",
            "white_mold": "White cottony growth on stems during pod development",
            "fusarium_head_blight": "Bleached heads with pink/orange spore masses"
        }
        return descriptions.get(disease_name, "")

    def _get_pest_description(self, pest_name: str) -> str:
        """Get brief description of pest."""
        descriptions = {
            "corn_rootworm": "Root feeding larvae reduce nutrient uptake",
            "european_corn_borer": "Larvae bore into stalks causing breakage",
            "soybean_aphid": "Sap-feeding insects reducing pod fill",
            "bean_leaf_beetle": "Defoliation and pod damage"
        }
        return descriptions.get(pest_name, "")

    async def generate_ipm_recommendation(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        latitude: float,
        longitude: float,
        planting_date: datetime
    ) -> dict:
        """
        Generate comprehensive Integrated Pest Management recommendation.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            growth_stage: Current growth stage
            latitude: Field latitude
            longitude: Field longitude
            planting_date: Date of planting

        Returns:
            Dictionary with IPM recommendation
        """
        # Get both disease and pest assessments
        disease_assessment = await self.assess_disease_risk(
            field_id, crop_type, growth_stage, latitude, longitude
        )

        pest_assessment = await self.assess_pest_risk(
            field_id, crop_type, latitude, longitude, planting_date
        )

        # Combined recommendations
        priority_actions = []

        # Add high-priority disease actions
        for disease in disease_assessment.get("disease_risks", []):
            if disease["risk_level"] == "high":
                priority_actions.append({
                    "type": "disease_management",
                    "target": disease["disease"],
                    "action": "Scout immediately and consider fungicide",
                    "urgency": "high"
                })

        # Add high-priority pest actions
        for pest in pest_assessment.get("pest_risks", []):
            if pest["risk_level"] == "high":
                priority_actions.append({
                    "type": "pest_management",
                    "target": pest["pest"],
                    "action": "Scout and assess against threshold",
                    "urgency": "high"
                })

        return {
            "field_id": field_id,
            "assessment_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "growth_stage": growth_stage,
            "disease_assessment": disease_assessment,
            "pest_assessment": pest_assessment,
            "priority_actions": priority_actions,
            "integrated_recommendations": [
                "Maintain field records for all scouting and treatments",
                "Rotate modes of action to prevent resistance",
                "Consider beneficial insects before broad-spectrum applications",
                "Target applications based on economic thresholds"
            ]
        }

    async def close(self):
        """Close all clients."""
        await self.weather_client.close()
        await self.satellite_client.close()
