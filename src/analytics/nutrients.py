"""Nutrient management module for fertilization decisions."""

from datetime import datetime
from typing import Optional
from loguru import logger

from src.data_integration.soil_sensors import SoilSensorManager
from src.data_integration.satellite_client import SatelliteImageryClient
from config.settings import get_settings


class NutrientManager:
    """Manager for soil nutrient analysis and fertilization recommendations."""

    def __init__(self):
        self.settings = get_settings()
        self.soil_manager = SoilSensorManager()
        self.satellite_client = SatelliteImageryClient()

        # Nutrient requirements by crop (lbs per acre for target yield)
        self.crop_nutrient_requirements = {
            "corn": {
                "nitrogen": 1.2,  # lbs N per bushel yield goal
                "phosphorus": 0.4,  # lbs P2O5 per bushel
                "potassium": 0.3   # lbs K2O per bushel
            },
            "soybeans": {
                "nitrogen": 0,  # N-fixing
                "phosphorus": 0.8,
                "potassium": 1.4
            },
            "wheat": {
                "nitrogen": 2.0,
                "phosphorus": 0.5,
                "potassium": 0.4
            }
        }

        # Growth stage nutrient uptake patterns (% of total)
        self.uptake_patterns = {
            "corn": {
                "germination": {"N": 2, "P": 3, "K": 3},
                "seedling": {"N": 5, "P": 7, "K": 7},
                "vegetative": {"N": 35, "P": 25, "K": 40},
                "flowering": {"N": 30, "P": 35, "K": 30},
                "fruit_development": {"N": 20, "P": 25, "K": 15},
                "maturation": {"N": 8, "P": 5, "K": 5}
            }
        }

    async def generate_fertilization_recommendation(
        self,
        field_id: int,
        crop_type: str,
        growth_stage: str,
        target_yield: float,
        acreage: float,
        bbox: Optional[tuple] = None
    ) -> dict:
        """
        Generate fertilization recommendation based on soil and crop needs.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            growth_stage: Current growth stage
            target_yield: Target yield (bushels/acre)
            acreage: Field size in acres
            bbox: Bounding box for satellite data

        Returns:
            Dictionary with fertilization recommendation
        """
        logger.info(f"Generating fertilization recommendation for field {field_id}")

        # Get current nutrient status
        nutrient_status = await self.soil_manager.get_nutrient_status(field_id)

        # Calculate crop requirements
        total_requirements = self._calculate_total_requirements(
            crop_type, target_yield
        )

        # Estimate remaining needs based on growth stage
        remaining_needs = self._calculate_remaining_needs(
            crop_type, growth_stage, total_requirements
        )

        # Analyze current soil levels
        soil_analysis = self._analyze_soil_nutrients(
            nutrient_status, remaining_needs
        )

        # Generate application recommendation
        application = self._generate_application_recommendation(
            soil_analysis, crop_type, growth_stage, acreage
        )

        # Calculate costs
        cost_estimate = self._estimate_fertilization_cost(application, acreage)

        # Environmental risk assessment
        environmental = self._assess_environmental_risk(
            application, nutrient_status
        )

        return {
            "field_id": field_id,
            "recommendation_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "growth_stage": growth_stage,
            "target_yield": target_yield,
            "current_nutrient_status": nutrient_status,
            "total_season_requirements": total_requirements,
            "remaining_needs": remaining_needs,
            "soil_analysis": soil_analysis,
            "application_recommendation": application,
            "cost_estimate": cost_estimate,
            "environmental_assessment": environmental,
            "confidence_score": self._calculate_confidence_score(nutrient_status),
            "data_sources": ["soil_sensors", "crop_requirements"]
        }

    def _calculate_total_requirements(
        self, crop_type: str, target_yield: float
    ) -> dict:
        """Calculate total nutrient requirements for target yield."""
        requirements = self.crop_nutrient_requirements.get(
            crop_type.lower(),
            {"nitrogen": 1.0, "phosphorus": 0.4, "potassium": 0.3}
        )

        return {
            "nitrogen_lbs": round(requirements["nitrogen"] * target_yield, 1),
            "phosphorus_lbs": round(requirements["phosphorus"] * target_yield, 1),
            "potassium_lbs": round(requirements["potassium"] * target_yield, 1)
        }

    def _calculate_remaining_needs(
        self, crop_type: str, growth_stage: str, total_requirements: dict
    ) -> dict:
        """Calculate remaining nutrient needs based on growth stage."""
        patterns = self.uptake_patterns.get(crop_type.lower(), {})
        stage_pattern = patterns.get(growth_stage.lower(), {"N": 50, "P": 50, "K": 50})

        # Calculate what's already been taken up
        stages = list(patterns.keys())
        current_idx = stages.index(growth_stage.lower()) if growth_stage.lower() in stages else 0

        taken_up = {"N": 0, "P": 0, "K": 0}
        for i in range(current_idx):
            stage = stages[i]
            stage_pct = patterns.get(stage, {"N": 0, "P": 0, "K": 0})
            taken_up["N"] += stage_pct["N"]
            taken_up["P"] += stage_pct["P"]
            taken_up["K"] += stage_pct["K"]

        remaining_pct = {
            "N": 100 - taken_up["N"],
            "P": 100 - taken_up["P"],
            "K": 100 - taken_up["K"]
        }

        return {
            "nitrogen_lbs": round(total_requirements["nitrogen_lbs"] * remaining_pct["N"] / 100, 1),
            "phosphorus_lbs": round(total_requirements["phosphorus_lbs"] * remaining_pct["P"] / 100, 1),
            "potassium_lbs": round(total_requirements["potassium_lbs"] * remaining_pct["K"] / 100, 1),
            "uptake_remaining_percent": remaining_pct
        }

    def _analyze_soil_nutrients(
        self, nutrient_status: dict, remaining_needs: dict
    ) -> dict:
        """Analyze soil nutrient levels against crop needs."""
        analysis = {}

        # Nitrogen analysis
        n_status = nutrient_status.get("nitrogen", {})
        n_value = n_status.get("value_ppm")
        n_available = (n_value * 2) if n_value else 0  # Rough conversion to lbs/acre

        analysis["nitrogen"] = {
            "soil_available_lbs": round(n_available, 1),
            "crop_needs_lbs": remaining_needs["nitrogen_lbs"],
            "deficit_lbs": round(max(0, remaining_needs["nitrogen_lbs"] - n_available), 1),
            "status": n_status.get("status", "unknown")
        }

        # Phosphorus analysis
        p_status = nutrient_status.get("phosphorus", {})
        p_value = p_status.get("value_ppm")
        p_available = (p_value * 2) if p_value else 0

        analysis["phosphorus"] = {
            "soil_available_lbs": round(p_available, 1),
            "crop_needs_lbs": remaining_needs["phosphorus_lbs"],
            "deficit_lbs": round(max(0, remaining_needs["phosphorus_lbs"] - p_available), 1),
            "status": p_status.get("status", "unknown")
        }

        # Potassium analysis
        k_status = nutrient_status.get("potassium", {})
        k_value = k_status.get("value_ppm")
        k_available = (k_value * 2) if k_value else 0

        analysis["potassium"] = {
            "soil_available_lbs": round(k_available, 1),
            "crop_needs_lbs": remaining_needs["potassium_lbs"],
            "deficit_lbs": round(max(0, remaining_needs["potassium_lbs"] - k_available), 1),
            "status": k_status.get("status", "unknown")
        }

        # pH analysis
        ph_status = nutrient_status.get("ph", {})
        analysis["ph"] = {
            "value": ph_status.get("value"),
            "status": ph_status.get("status", "unknown"),
            "adjustment_needed": ph_status.get("status") in ["too_acidic", "too_alkaline"]
        }

        return analysis

    def _generate_application_recommendation(
        self,
        soil_analysis: dict,
        crop_type: str,
        growth_stage: str,
        acreage: float
    ) -> dict:
        """Generate specific fertilizer application recommendation."""
        applications = []

        # Nitrogen application
        n_deficit = soil_analysis["nitrogen"]["deficit_lbs"]
        if n_deficit > 10:
            # Determine best N source based on growth stage
            if growth_stage in ["germination", "seedling", "vegetative"]:
                n_source = "urea"
                n_rate = n_deficit / 0.46  # Urea is 46% N
            else:
                n_source = "UAN-28"
                n_rate = n_deficit / 0.28

            applications.append({
                "nutrient": "nitrogen",
                "product": n_source,
                "rate_lbs_acre": round(n_rate, 1),
                "total_lbs": round(n_rate * acreage, 0),
                "method": "broadcast" if growth_stage == "vegetative" else "sidedress",
                "timing": "immediate" if n_deficit > 50 else "within_week"
            })

        # Phosphorus application
        p_deficit = soil_analysis["phosphorus"]["deficit_lbs"]
        if p_deficit > 5:
            p_rate = p_deficit / 0.46  # DAP is 46% P2O5
            applications.append({
                "nutrient": "phosphorus",
                "product": "DAP (18-46-0)",
                "rate_lbs_acre": round(p_rate, 1),
                "total_lbs": round(p_rate * acreage, 0),
                "method": "broadcast",
                "timing": "pre-plant" if growth_stage == "germination" else "sidedress"
            })

        # Potassium application
        k_deficit = soil_analysis["potassium"]["deficit_lbs"]
        if k_deficit > 10:
            k_rate = k_deficit / 0.60  # Potash is 60% K2O
            applications.append({
                "nutrient": "potassium",
                "product": "potash (0-0-60)",
                "rate_lbs_acre": round(k_rate, 1),
                "total_lbs": round(k_rate * acreage, 0),
                "method": "broadcast",
                "timing": "pre-plant" if growth_stage == "germination" else "sidedress"
            })

        # pH adjustment
        if soil_analysis["ph"]["adjustment_needed"]:
            ph_value = soil_analysis["ph"].get("value", 6.5)
            if ph_value and ph_value < 6.0:
                # Lime recommendation
                lime_rate = (6.5 - ph_value) * 1000  # Simplified calculation
                applications.append({
                    "nutrient": "lime",
                    "product": "agricultural lime",
                    "rate_lbs_acre": round(lime_rate, 0),
                    "total_lbs": round(lime_rate * acreage, 0),
                    "method": "broadcast",
                    "timing": "fall_application"
                })

        return {
            "apply_fertilizer": len(applications) > 0,
            "applications": applications,
            "total_applications": len(applications)
        }

    def _estimate_fertilization_cost(
        self, application: dict, acreage: float
    ) -> dict:
        """Estimate fertilization costs."""
        if not application.get("apply_fertilizer"):
            return {"total_cost": 0}

        total_cost = 0
        cost_breakdown = []

        for app in application.get("applications", []):
            # Estimate cost per lb of product
            product_costs = {
                "urea": 0.45,
                "UAN-28": 0.35,
                "DAP (18-46-0)": 0.55,
                "potash (0-0-60)": 0.40,
                "agricultural lime": 0.05
            }

            unit_cost = product_costs.get(app["product"], 0.50)
            app_cost = app["rate_lbs_acre"] * acreage * unit_cost

            cost_breakdown.append({
                "product": app["product"],
                "cost": round(app_cost, 2)
            })

            total_cost += app_cost

        # Add application cost
        application_cost = 8 * acreage  # $8/acre for application
        total_cost += application_cost

        return {
            "product_costs": cost_breakdown,
            "application_cost": round(application_cost, 2),
            "total_cost": round(total_cost, 2),
            "cost_per_acre": round(total_cost / acreage, 2) if acreage > 0 else 0
        }

    def _assess_environmental_risk(
        self, application: dict, nutrient_status: dict
    ) -> dict:
        """Assess environmental risks of fertilization."""
        risks = []
        risk_level = "low"

        # Check for excess application risks
        for app in application.get("applications", []):
            if app["nutrient"] == "nitrogen" and app["rate_lbs_acre"] > 100:
                risks.append("High nitrogen rate may increase leaching risk")
                risk_level = "medium"

            if app["nutrient"] == "phosphorus":
                p_status = nutrient_status.get("phosphorus", {}).get("status")
                if p_status == "excess":
                    risks.append("Soil P already high - risk of runoff")
                    risk_level = "high"

        # General recommendations
        if risk_level != "low":
            risks.append("Consider split applications to reduce environmental impact")

        return {
            "risk_level": risk_level,
            "risks": risks,
            "recommendations": [
                "Apply when no rain expected for 24 hours",
                "Avoid application near waterways",
                "Consider variable rate application"
            ]
        }

    def _calculate_confidence_score(self, nutrient_status: dict) -> float:
        """Calculate confidence score for recommendation."""
        score = 100.0

        if nutrient_status.get("status") == "no_data":
            score -= 40

        # Check for unknown statuses
        for nutrient in ["nitrogen", "phosphorus", "potassium", "ph"]:
            if nutrient_status.get(nutrient, {}).get("status") == "unknown":
                score -= 10

        return max(0, min(100, score))

    async def get_variable_rate_map(
        self, field_id: int, nutrient: str = "nitrogen"
    ) -> dict:
        """
        Generate variable rate application map.

        Args:
            field_id: Field identifier
            nutrient: Nutrient for VRA map

        Returns:
            Dictionary with zone-based application rates
        """
        # In production, this would use satellite imagery and sensor data
        # to create management zones with variable rates
        return {
            "field_id": field_id,
            "nutrient": nutrient,
            "zones": [
                {"zone_id": "A", "rate_lbs_acre": 120, "area_acres": 40},
                {"zone_id": "B", "rate_lbs_acre": 100, "area_acres": 50},
                {"zone_id": "C", "rate_lbs_acre": 80, "area_acres": 30}
            ],
            "average_rate": 100,
            "total_product_lbs": 12000
        }
