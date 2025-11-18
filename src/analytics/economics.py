"""Economic analysis module for ROI and profitability calculations."""

from datetime import datetime
from typing import Optional
from loguru import logger

from config.settings import get_settings


class EconomicAnalyzer:
    """Analyzer for farm economics and return on investment."""

    def __init__(self):
        self.settings = get_settings()

        # Default input costs per acre
        self.default_costs = {
            "seed": {
                "corn": 110,
                "soybeans": 70,
                "wheat": 45
            },
            "fertilizer": {
                "corn": 180,
                "soybeans": 60,
                "wheat": 100
            },
            "pesticides": {
                "corn": 50,
                "soybeans": 45,
                "wheat": 35
            },
            "irrigation": {
                "corn": 80,
                "soybeans": 60,
                "wheat": 40
            },
            "labor": {
                "corn": 35,
                "soybeans": 30,
                "wheat": 25
            },
            "equipment": {
                "corn": 60,
                "soybeans": 55,
                "wheat": 50
            }
        }

        # Crop prices ($/bushel or $/unit)
        self.crop_prices = {
            "corn": 5.50,
            "soybeans": 13.00,
            "wheat": 7.00
        }

    async def calculate_roi(
        self,
        field_id: int,
        crop_type: str,
        acreage: float,
        predicted_yield: float,
        actual_costs: Optional[dict] = None,
        market_price: Optional[float] = None
    ) -> dict:
        """
        Calculate return on investment for a field.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            acreage: Field size in acres
            predicted_yield: Predicted yield (bushels/acre)
            actual_costs: Actual recorded costs (optional)
            market_price: Current market price (optional)

        Returns:
            Dictionary with ROI analysis
        """
        logger.info(f"Calculating ROI for field {field_id}")

        # Get costs
        if actual_costs:
            costs = actual_costs
        else:
            costs = self._get_default_costs(crop_type)

        # Calculate total costs
        total_cost_per_acre = sum(costs.values())
        total_costs = total_cost_per_acre * acreage

        # Get price
        price = market_price or self.crop_prices.get(crop_type.lower(), 5.0)

        # Calculate revenue
        total_production = predicted_yield * acreage
        gross_revenue = total_production * price

        # Profitability metrics
        net_revenue = gross_revenue - total_costs
        profit_per_acre = net_revenue / acreage if acreage > 0 else 0
        roi_percentage = (net_revenue / total_costs * 100) if total_costs > 0 else 0

        # Break-even analysis
        break_even_yield = total_cost_per_acre / price if price > 0 else 0
        break_even_price = total_cost_per_acre / predicted_yield if predicted_yield > 0 else 0

        # Cost per bushel
        cost_per_bushel = total_cost_per_acre / predicted_yield if predicted_yield > 0 else 0

        return {
            "field_id": field_id,
            "analysis_date": datetime.utcnow().isoformat(),
            "crop_type": crop_type,
            "acreage": acreage,
            "predicted_yield": predicted_yield,
            "market_price": price,
            "costs": {
                "per_acre": costs,
                "total_per_acre": round(total_cost_per_acre, 2),
                "total": round(total_costs, 2)
            },
            "revenue": {
                "gross_total": round(gross_revenue, 2),
                "gross_per_acre": round(gross_revenue / acreage, 2) if acreage > 0 else 0
            },
            "profitability": {
                "net_revenue": round(net_revenue, 2),
                "profit_per_acre": round(profit_per_acre, 2),
                "roi_percentage": round(roi_percentage, 1),
                "profitable": net_revenue > 0
            },
            "break_even": {
                "yield_bushels_acre": round(break_even_yield, 1),
                "price_per_bushel": round(break_even_price, 2)
            },
            "efficiency": {
                "cost_per_bushel": round(cost_per_bushel, 2),
                "margin_per_bushel": round(price - cost_per_bushel, 2)
            }
        }

    def _get_default_costs(self, crop_type: str) -> dict:
        """Get default costs for a crop type."""
        crop = crop_type.lower()
        return {
            category: costs.get(crop, 50)
            for category, costs in self.default_costs.items()
        }

    async def compare_scenarios(
        self,
        field_id: int,
        crop_type: str,
        acreage: float,
        scenarios: list[dict]
    ) -> dict:
        """
        Compare different management scenarios.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            acreage: Field size
            scenarios: List of scenario dictionaries with costs and yields

        Returns:
            Dictionary with scenario comparison
        """
        results = []

        for scenario in scenarios:
            roi = await self.calculate_roi(
                field_id,
                crop_type,
                acreage,
                scenario.get("predicted_yield", 150),
                scenario.get("costs"),
                scenario.get("market_price")
            )

            results.append({
                "scenario_name": scenario.get("name", "Unnamed"),
                "predicted_yield": scenario.get("predicted_yield"),
                "total_cost": roi["costs"]["total"],
                "net_revenue": roi["profitability"]["net_revenue"],
                "roi_percentage": roi["profitability"]["roi_percentage"],
                "profit_per_acre": roi["profitability"]["profit_per_acre"]
            })

        # Sort by profitability
        results.sort(key=lambda x: x["net_revenue"], reverse=True)

        # Find best scenario
        best = results[0] if results else None

        return {
            "field_id": field_id,
            "comparison_date": datetime.utcnow().isoformat(),
            "scenarios_analyzed": len(scenarios),
            "results": results,
            "best_scenario": best["scenario_name"] if best else None,
            "best_roi": best["roi_percentage"] if best else None,
            "recommendation": self._generate_scenario_recommendation(results)
        }

    def _generate_scenario_recommendation(self, results: list) -> str:
        """Generate recommendation based on scenario comparison."""
        if not results:
            return "Insufficient data for recommendation"

        best = results[0]
        if len(results) > 1:
            second = results[1]
            diff = best["net_revenue"] - second["net_revenue"]
            if diff > 1000:
                return f"{best['scenario_name']} is significantly better (${round(diff, 0)} higher net revenue)"
            else:
                return f"{best['scenario_name']} is slightly better - consider other factors"
        else:
            return f"{best['scenario_name']} is the only scenario analyzed"

    async def analyze_input_efficiency(
        self,
        field_id: int,
        crop_type: str,
        acreage: float,
        predicted_yield: float,
        inputs: dict
    ) -> dict:
        """
        Analyze efficiency of various inputs.

        Args:
            field_id: Field identifier
            crop_type: Type of crop
            acreage: Field size
            predicted_yield: Predicted yield
            inputs: Dictionary of input amounts and costs

        Returns:
            Dictionary with input efficiency analysis
        """
        total_production = predicted_yield * acreage
        efficiency_metrics = []

        # Water use efficiency
        if "irrigation_inches" in inputs:
            water_inches = inputs["irrigation_inches"]
            wue = predicted_yield / water_inches if water_inches > 0 else 0
            efficiency_metrics.append({
                "input": "irrigation",
                "amount": water_inches,
                "unit": "inches",
                "efficiency": round(wue, 2),
                "efficiency_unit": "bushels/acre-inch",
                "rating": self._rate_efficiency(wue, 10, 15, 20)
            })

        # Nitrogen use efficiency
        if "nitrogen_lbs" in inputs:
            n_lbs = inputs["nitrogen_lbs"]
            nue = predicted_yield / (n_lbs / acreage) if n_lbs > 0 else 0
            efficiency_metrics.append({
                "input": "nitrogen",
                "amount": n_lbs / acreage,
                "unit": "lbs/acre",
                "efficiency": round(nue, 2),
                "efficiency_unit": "bushels/lb N",
                "rating": self._rate_efficiency(nue, 0.8, 1.2, 1.5)
            })

        # Seed efficiency (plants per bushel)
        if "seed_cost" in inputs:
            seed_cost = inputs["seed_cost"]
            seed_efficiency = total_production * self.crop_prices.get(crop_type.lower(), 5) / seed_cost
            efficiency_metrics.append({
                "input": "seed",
                "cost": seed_cost,
                "efficiency": round(seed_efficiency, 2),
                "efficiency_unit": "revenue/$ seed cost",
                "rating": self._rate_efficiency(seed_efficiency, 3, 5, 7)
            })

        return {
            "field_id": field_id,
            "analysis_date": datetime.utcnow().isoformat(),
            "predicted_yield": predicted_yield,
            "total_production": round(total_production, 0),
            "efficiency_metrics": efficiency_metrics,
            "overall_efficiency_score": self._calculate_overall_efficiency(efficiency_metrics)
        }

    def _rate_efficiency(
        self, value: float, low: float, medium: float, high: float
    ) -> str:
        """Rate efficiency level."""
        if value >= high:
            return "excellent"
        elif value >= medium:
            return "good"
        elif value >= low:
            return "fair"
        else:
            return "poor"

    def _calculate_overall_efficiency(self, metrics: list) -> float:
        """Calculate overall efficiency score."""
        if not metrics:
            return 0

        rating_scores = {"excellent": 100, "good": 75, "fair": 50, "poor": 25}
        total_score = sum(rating_scores.get(m["rating"], 50) for m in metrics)
        return round(total_score / len(metrics), 1)

    async def generate_budget_recommendation(
        self,
        crop_type: str,
        acreage: float,
        target_yield: float,
        target_roi: float = 20.0
    ) -> dict:
        """
        Generate budget recommendation for target ROI.

        Args:
            crop_type: Type of crop
            acreage: Field size
            target_yield: Target yield goal
            target_roi: Target ROI percentage

        Returns:
            Dictionary with budget recommendations
        """
        price = self.crop_prices.get(crop_type.lower(), 5.0)
        expected_revenue = target_yield * acreage * price

        # Calculate maximum costs for target ROI
        # ROI = (Revenue - Costs) / Costs * 100
        # target_roi = (Revenue - Costs) / Costs * 100
        # target_roi * Costs / 100 = Revenue - Costs
        # Costs * (1 + target_roi/100) = Revenue
        max_costs = expected_revenue / (1 + target_roi / 100)
        max_cost_per_acre = max_costs / acreage if acreage > 0 else 0

        # Allocate budget to categories
        default_costs = self._get_default_costs(crop_type)
        total_default = sum(default_costs.values())

        budget_allocation = {}
        for category, default in default_costs.items():
            ratio = default / total_default
            budget_allocation[category] = round(max_cost_per_acre * ratio, 2)

        return {
            "crop_type": crop_type,
            "acreage": acreage,
            "target_yield": target_yield,
            "target_roi": target_roi,
            "market_price": price,
            "expected_revenue": round(expected_revenue, 2),
            "maximum_total_costs": round(max_costs, 2),
            "maximum_cost_per_acre": round(max_cost_per_acre, 2),
            "recommended_budget_allocation": budget_allocation,
            "expected_profit": round(expected_revenue - max_costs, 2),
            "recommendation": self._budget_recommendation_text(
                max_cost_per_acre, total_default
            )
        }

    def _budget_recommendation_text(
        self, max_cost: float, default_cost: float
    ) -> str:
        """Generate budget recommendation text."""
        if max_cost > default_cost * 1.2:
            return "Budget allows for premium inputs and management practices"
        elif max_cost > default_cost:
            return "Budget supports standard management with some flexibility"
        elif max_cost > default_cost * 0.8:
            return "Budget is tight - prioritize high-ROI inputs"
        else:
            return "Budget constraints require careful input selection"

    async def track_seasonal_economics(
        self,
        field_id: int,
        season_records: list[dict]
    ) -> dict:
        """
        Track economic performance over the season.

        Args:
            field_id: Field identifier
            season_records: List of cost and revenue records

        Returns:
            Dictionary with seasonal economic tracking
        """
        total_costs = 0
        total_revenue = 0
        cost_by_category = {}

        for record in season_records:
            if record.get("type") == "cost":
                amount = record.get("amount", 0)
                total_costs += amount
                category = record.get("category", "other")
                cost_by_category[category] = cost_by_category.get(category, 0) + amount
            elif record.get("type") == "revenue":
                total_revenue += record.get("amount", 0)

        return {
            "field_id": field_id,
            "tracking_date": datetime.utcnow().isoformat(),
            "total_costs_to_date": round(total_costs, 2),
            "total_revenue_to_date": round(total_revenue, 2),
            "net_position": round(total_revenue - total_costs, 2),
            "cost_breakdown": cost_by_category,
            "records_count": len(season_records)
        }
