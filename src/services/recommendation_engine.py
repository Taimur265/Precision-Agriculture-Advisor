"""Recommendation engine that coordinates all analytics modules."""

from datetime import datetime
from typing import Optional
from loguru import logger

from src.analytics.irrigation import IrrigationOptimizer
from src.analytics.nutrients import NutrientManager
from src.analytics.pest_disease import PestDiseaseManager
from src.analytics.yield_prediction import YieldPredictor
from src.analytics.economics import EconomicAnalyzer
from src.models.recommendations import RecommendationType, Priority


class RecommendationEngine:
    """Engine that generates prioritized recommendations from all analytics modules."""

    def __init__(self):
        self.irrigation_optimizer = IrrigationOptimizer()
        self.nutrient_manager = NutrientManager()
        self.pest_disease_manager = PestDiseaseManager()
        self.yield_predictor = YieldPredictor()
        self.economic_analyzer = EconomicAnalyzer()

    async def generate_daily_recommendations(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        acreage: float,
        latitude: float,
        longitude: float,
        planting_date: datetime,
        target_yield: float,
        bbox: Optional[tuple] = None
    ) -> dict:
        """
        Generate comprehensive daily recommendations for a field.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            growth_stage: Current growth stage
            acreage: Field size in acres
            latitude: Field latitude
            longitude: Field longitude
            planting_date: Date of planting
            target_yield: Target yield goal
            bbox: Bounding box for satellite data

        Returns:
            Dictionary with prioritized recommendations
        """
        logger.info(f"Generating daily recommendations for field {field_id}")

        recommendations = []
        alerts = []

        # 1. Irrigation recommendation
        irrigation_rec = await self.irrigation_optimizer.generate_irrigation_recommendation(
            field_id, crop_type, growth_stage, acreage, latitude, longitude
        )

        if irrigation_rec["decision"]["irrigate"]:
            urgency = irrigation_rec["decision"]["urgency"]
            priority = self._urgency_to_priority(urgency)

            recommendations.append({
                "type": RecommendationType.IRRIGATION.value,
                "title": f"Irrigation Needed - {urgency.title()} Priority",
                "description": f"Apply {irrigation_rec['decision']['amount_inches']} inches of water",
                "rationale": ". ".join(irrigation_rec["decision"]["reasoning"]),
                "priority": priority.value,
                "confidence_score": irrigation_rec["confidence_score"],
                "action_details": irrigation_rec["application"],
                "estimated_cost": irrigation_rec["cost_estimate"]["total_cost"],
                "optimal_window": irrigation_rec["decision"]["optimal_window"],
                "data_sources": irrigation_rec["data_sources"]
            })

            if urgency == "critical":
                alerts.append({
                    "type": "irrigation_critical",
                    "title": "Critical Water Stress",
                    "message": "Soil moisture is critically low. Immediate irrigation recommended.",
                    "severity": "critical"
                })

        # 2. Fertilization recommendation
        fertilization_rec = await self.nutrient_manager.generate_fertilization_recommendation(
            field_id, crop_type, growth_stage, target_yield, acreage, bbox
        )

        if fertilization_rec["application_recommendation"]["apply_fertilizer"]:
            applications = fertilization_rec["application_recommendation"]["applications"]

            for app in applications:
                priority = Priority.HIGH if app["timing"] == "immediate" else Priority.MEDIUM

                recommendations.append({
                    "type": RecommendationType.FERTILIZATION.value,
                    "title": f"Apply {app['product']} - {app['nutrient'].title()}",
                    "description": f"Apply {app['rate_lbs_acre']} lbs/acre via {app['method']}",
                    "rationale": f"Soil {app['nutrient']} is deficient for target yield",
                    "priority": priority.value,
                    "confidence_score": fertilization_rec["confidence_score"],
                    "action_details": app,
                    "estimated_cost": fertilization_rec["cost_estimate"]["total_cost"],
                    "data_sources": fertilization_rec["data_sources"]
                })

        # 3. Pest and disease assessment
        ipm_rec = await self.pest_disease_manager.generate_ipm_recommendation(
            field_id, crop_type, growth_stage, latitude, longitude, planting_date
        )

        for action in ipm_rec.get("priority_actions", []):
            recommendations.append({
                "type": RecommendationType.PEST_CONTROL.value if action["type"] == "pest_management"
                    else RecommendationType.DISEASE_MANAGEMENT.value,
                "title": f"Scout for {action['target']}",
                "description": action["action"],
                "rationale": f"Risk level is {action['urgency']}",
                "priority": Priority.HIGH.value if action["urgency"] == "high" else Priority.MEDIUM.value,
                "confidence_score": 75,
                "action_details": action,
                "data_sources": ["weather_data", "gdd_model"]
            })

        # Check for high-risk diseases
        for disease in ipm_rec.get("disease_assessment", {}).get("disease_risks", []):
            if disease["risk_level"] == "high":
                alerts.append({
                    "type": "disease_risk",
                    "title": f"High Risk: {disease['disease']}",
                    "message": f"Conditions favorable for {disease['disease']}. {disease['description']}",
                    "severity": "high"
                })

        # 4. Yield prediction
        yield_pred = await self.yield_predictor.predict_yield(
            field_id, crop_type, growth_stage, acreage, planting_date,
            target_yield, latitude, longitude, bbox
        )

        # Add yield-related recommendations
        for factor in yield_pred.get("factors_affecting_yield", []):
            if factor["impact"] == "negative":
                recommendations.append({
                    "type": RecommendationType.GENERAL.value,
                    "title": f"Address {factor['factor']}",
                    "description": factor["recommendation"],
                    "rationale": f"This factor is negatively impacting yield potential",
                    "priority": Priority.MEDIUM.value,
                    "confidence_score": yield_pred["confidence_score"]
                })

        # 5. Economic analysis
        roi_analysis = await self.economic_analyzer.calculate_roi(
            field_id, crop_type, acreage, yield_pred["predicted_yield"]
        )

        # Sort recommendations by priority
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "informational": 4}
        recommendations.sort(key=lambda x: priority_order.get(x.get("priority", "medium"), 2))

        return {
            "field_id": field_id,
            "generated_at": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "growth_stage": growth_stage,
            "recommendations": recommendations,
            "alerts": alerts,
            "yield_prediction": yield_pred,
            "economic_outlook": roi_analysis,
            "summary": self._generate_summary(recommendations, alerts, yield_pred, roi_analysis)
        }

    def _urgency_to_priority(self, urgency: str) -> Priority:
        """Convert urgency level to priority."""
        mapping = {
            "critical": Priority.CRITICAL,
            "high": Priority.HIGH,
            "medium": Priority.MEDIUM,
            "low": Priority.LOW,
            "none": Priority.INFORMATIONAL
        }
        return mapping.get(urgency, Priority.MEDIUM)

    def _generate_summary(
        self,
        recommendations: list,
        alerts: list,
        yield_pred: dict,
        roi: dict
    ) -> dict:
        """Generate executive summary of recommendations."""
        critical_count = sum(1 for r in recommendations if r.get("priority") == "critical")
        high_count = sum(1 for r in recommendations if r.get("priority") == "high")

        return {
            "total_recommendations": len(recommendations),
            "critical_actions": critical_count,
            "high_priority_actions": high_count,
            "alerts_count": len(alerts),
            "predicted_yield": yield_pred.get("predicted_yield"),
            "yield_vs_target": yield_pred.get("comparison_to_target", {}).get("percent"),
            "projected_roi": roi.get("profitability", {}).get("roi_percentage"),
            "health_status": "good" if critical_count == 0 and high_count == 0 else
                           "attention_needed" if critical_count == 0 else "critical"
        }

    async def generate_weekly_plan(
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
        """Generate weekly management plan."""
        daily = await self.generate_daily_recommendations(
            field_id, crop_type, growth_stage, acreage,
            latitude, longitude, planting_date, target_yield
        )

        # Organize by day of week
        weekly_tasks = {
            "Monday": ["Field scouting", "Review sensor data"],
            "Tuesday": [],
            "Wednesday": ["Mid-week assessment"],
            "Thursday": [],
            "Friday": ["Weekly review", "Plan next week"],
            "Weekend": ["Monitor conditions"]
        }

        # Add recommendations to appropriate days
        for rec in daily["recommendations"]:
            if rec.get("priority") in ["critical", "high"]:
                weekly_tasks["Monday"].append(rec["title"])
            elif rec.get("priority") == "medium":
                weekly_tasks["Wednesday"].append(rec["title"])

        return {
            "field_id": field_id,
            "week_of": datetime.utcnow().date().isoformat(),
            "weekly_schedule": weekly_tasks,
            "key_focus_areas": [r["title"] for r in daily["recommendations"][:3]],
            "expected_outcomes": {
                "yield_target": target_yield,
                "current_prediction": daily["yield_prediction"]["predicted_yield"]
            }
        }

    async def close(self):
        """Close all analytics modules."""
        await self.irrigation_optimizer.close()
        await self.pest_disease_manager.close()
        await self.yield_predictor.close()
