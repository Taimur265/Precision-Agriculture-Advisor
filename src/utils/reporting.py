"""Report generation utilities for Precision Agriculture Advisor."""

from datetime import datetime
from typing import Optional
from loguru import logger


class ReportGenerator:
    """Generator for various agricultural reports."""

    def __init__(self):
        self.report_templates = {
            "daily": self._generate_daily_report,
            "weekly": self._generate_weekly_report,
            "seasonal": self._generate_seasonal_report,
            "compliance": self._generate_compliance_report
        }

    async def generate_report(
        self,
        report_type: str,
        field_id: int,
        data: dict,
        format: str = "json"
    ) -> dict:
        """
        Generate a report of the specified type.

        Args:
            report_type: Type of report (daily, weekly, seasonal, compliance)
            field_id: Field identifier
            data: Data to include in report
            format: Output format (json, markdown)

        Returns:
            Generated report
        """
        if report_type not in self.report_templates:
            raise ValueError(f"Unknown report type: {report_type}")

        logger.info(f"Generating {report_type} report for field {field_id}")

        report = await self.report_templates[report_type](field_id, data)

        if format == "markdown":
            report["content"] = self._convert_to_markdown(report)

        return report

    async def _generate_daily_report(self, field_id: int, data: dict) -> dict:
        """Generate daily operational summary."""
        return {
            "report_type": "daily",
            "field_id": field_id,
            "generated_at": datetime.utcnow().isoformat(),
            "title": f"Daily Report - Field {field_id}",
            "sections": {
                "executive_summary": self._create_executive_summary(data),
                "weather_conditions": self._summarize_weather(data.get("weather", {})),
                "soil_status": self._summarize_soil(data.get("soil_conditions", {})),
                "recommendations": self._format_recommendations(
                    data.get("recommendations", [])
                ),
                "alerts": data.get("alerts", []),
                "yield_outlook": self._summarize_yield(data.get("yield_prediction", {}))
            }
        }

    async def _generate_weekly_report(self, field_id: int, data: dict) -> dict:
        """Generate weekly performance analytics."""
        return {
            "report_type": "weekly",
            "field_id": field_id,
            "generated_at": datetime.utcnow().isoformat(),
            "week_ending": datetime.utcnow().date().isoformat(),
            "title": f"Weekly Performance Report - Field {field_id}",
            "sections": {
                "summary": {
                    "actions_completed": data.get("actions_completed", 0),
                    "actions_pending": data.get("actions_pending", 0),
                    "alerts_resolved": data.get("alerts_resolved", 0),
                    "crop_progress": data.get("growth_stage", "unknown")
                },
                "weather_summary": self._summarize_weekly_weather(
                    data.get("weather_history", [])
                ),
                "field_health_trend": data.get("health_trend", {}),
                "resource_usage": {
                    "water_applied_inches": data.get("water_applied", 0),
                    "fertilizer_applied": data.get("fertilizer_applied", {}),
                    "treatments_applied": data.get("treatments", [])
                },
                "economic_update": self._summarize_economics(
                    data.get("economics", {})
                ),
                "next_week_priorities": data.get("priorities", [])
            }
        }

    async def _generate_seasonal_report(self, field_id: int, data: dict) -> dict:
        """Generate seasonal analysis report."""
        return {
            "report_type": "seasonal",
            "field_id": field_id,
            "generated_at": datetime.utcnow().isoformat(),
            "season": data.get("season", "unknown"),
            "title": f"Seasonal Analysis Report - Field {field_id}",
            "sections": {
                "season_summary": {
                    "planting_date": data.get("planting_date"),
                    "harvest_date": data.get("harvest_date"),
                    "crop_type": data.get("crop_type"),
                    "variety": data.get("variety")
                },
                "yield_performance": {
                    "target_yield": data.get("target_yield"),
                    "actual_yield": data.get("actual_yield"),
                    "variance_percent": self._calculate_variance(
                        data.get("target_yield"), data.get("actual_yield")
                    )
                },
                "weather_analysis": {
                    "total_precipitation": data.get("total_precipitation"),
                    "growing_degree_days": data.get("total_gdd"),
                    "stress_events": data.get("stress_events", [])
                },
                "input_summary": {
                    "total_irrigation": data.get("total_irrigation"),
                    "total_fertilizer": data.get("total_fertilizer"),
                    "pest_treatments": data.get("pest_treatments")
                },
                "economic_performance": self._summarize_seasonal_economics(
                    data.get("economics", {})
                ),
                "lessons_learned": data.get("lessons", []),
                "recommendations_for_next_season": data.get("next_season_recommendations", [])
            }
        }

    async def _generate_compliance_report(self, field_id: int, data: dict) -> dict:
        """Generate regulatory compliance documentation."""
        return {
            "report_type": "compliance",
            "field_id": field_id,
            "generated_at": datetime.utcnow().isoformat(),
            "title": f"Compliance Report - Field {field_id}",
            "sections": {
                "field_information": {
                    "field_id": field_id,
                    "location": data.get("location"),
                    "acreage": data.get("acreage"),
                    "crop": data.get("crop_type")
                },
                "application_records": data.get("applications", []),
                "water_usage": {
                    "total_gallons": data.get("total_water_gallons"),
                    "source": data.get("water_source"),
                    "permit_number": data.get("water_permit")
                },
                "nutrient_management": {
                    "nitrogen_applied": data.get("total_nitrogen"),
                    "phosphorus_applied": data.get("total_phosphorus"),
                    "application_dates": data.get("fertilizer_dates", [])
                },
                "pesticide_records": data.get("pesticide_applications", []),
                "certifications": data.get("certifications", [])
            }
        }

    def _create_executive_summary(self, data: dict) -> dict:
        """Create executive summary section."""
        recommendations = data.get("recommendations", [])
        alerts = data.get("alerts", [])

        critical_count = sum(
            1 for r in recommendations
            if r.get("priority") in ["critical", "high"]
        )

        return {
            "overall_status": "critical" if alerts else "good" if critical_count == 0 else "attention_needed",
            "total_recommendations": len(recommendations),
            "critical_actions": critical_count,
            "active_alerts": len(alerts),
            "predicted_yield": data.get("yield_prediction", {}).get("predicted_yield"),
            "health_score": data.get("health_score", 75)
        }

    def _summarize_weather(self, weather: dict) -> dict:
        """Summarize weather conditions."""
        current = weather.get("current", {})
        return {
            "temperature": current.get("temperature"),
            "humidity": current.get("humidity"),
            "precipitation": current.get("precipitation", 0),
            "conditions": current.get("description", "Unknown")
        }

    def _summarize_soil(self, soil: dict) -> dict:
        """Summarize soil conditions."""
        return {
            "moisture_status": soil.get("status", "unknown"),
            "moisture_level": soil.get("moisture_30cm_avg"),
            "readings_count": soil.get("readings_count", 0)
        }

    def _format_recommendations(self, recommendations: list) -> list:
        """Format recommendations for report."""
        return [
            {
                "title": r.get("title"),
                "priority": r.get("priority"),
                "action": r.get("description"),
                "estimated_cost": r.get("estimated_cost")
            }
            for r in recommendations[:10]  # Top 10 recommendations
        ]

    def _summarize_yield(self, yield_data: dict) -> dict:
        """Summarize yield prediction."""
        return {
            "predicted_yield": yield_data.get("predicted_yield"),
            "confidence": yield_data.get("confidence_score"),
            "vs_target": yield_data.get("comparison_to_target", {}).get("percent")
        }

    def _summarize_weekly_weather(self, history: list) -> dict:
        """Summarize weekly weather."""
        if not history:
            return {"no_data": True}

        total_precip = sum(d.get("precipitation", 0) for d in history)
        avg_temp = sum(d.get("temperature_avg", 0) for d in history) / len(history)

        return {
            "total_precipitation_mm": round(total_precip, 1),
            "average_temperature": round(avg_temp, 1),
            "days_recorded": len(history)
        }

    def _summarize_economics(self, economics: dict) -> dict:
        """Summarize economic data."""
        return {
            "total_costs": economics.get("costs", {}).get("total"),
            "projected_revenue": economics.get("revenue", {}).get("gross_total"),
            "projected_roi": economics.get("profitability", {}).get("roi_percentage")
        }

    def _summarize_seasonal_economics(self, economics: dict) -> dict:
        """Summarize seasonal economics."""
        return {
            "gross_revenue": economics.get("gross_revenue"),
            "total_costs": economics.get("total_costs"),
            "net_profit": economics.get("net_profit"),
            "profit_per_acre": economics.get("profit_per_acre"),
            "roi_percent": economics.get("roi_percent")
        }

    def _calculate_variance(
        self, target: Optional[float], actual: Optional[float]
    ) -> Optional[float]:
        """Calculate variance percentage."""
        if target and actual:
            return round((actual - target) / target * 100, 1)
        return None

    def _convert_to_markdown(self, report: dict) -> str:
        """Convert report to markdown format."""
        lines = [
            f"# {report.get('title', 'Report')}",
            f"*Generated: {report.get('generated_at')}*",
            "",
        ]

        for section_name, section_data in report.get("sections", {}).items():
            lines.append(f"## {section_name.replace('_', ' ').title()}")
            lines.append("")

            if isinstance(section_data, dict):
                for key, value in section_data.items():
                    lines.append(f"- **{key.replace('_', ' ').title()}**: {value}")
            elif isinstance(section_data, list):
                for item in section_data:
                    if isinstance(item, dict):
                        lines.append(f"- {item.get('title', item)}")
                    else:
                        lines.append(f"- {item}")

            lines.append("")

        return "\n".join(lines)

    async def generate_field_summary_report(
        self,
        field_id: int,
        field_data: dict,
        crop_data: Optional[dict],
        recommendations: dict
    ) -> str:
        """
        Generate a formatted field summary report.

        Args:
            field_id: Field identifier
            field_data: Field information
            crop_data: Current crop information
            recommendations: Generated recommendations

        Returns:
            Formatted report string
        """
        report = await self._generate_daily_report(
            field_id,
            {
                "weather": recommendations.get("yield_prediction", {}).get("weather", {}),
                "soil_conditions": recommendations.get("soil_conditions", {}),
                "recommendations": recommendations.get("recommendations", []),
                "alerts": recommendations.get("alerts", []),
                "yield_prediction": recommendations.get("yield_prediction", {}),
                "health_score": field_data.get("health_score")
            }
        )

        return self._convert_to_markdown(report)
