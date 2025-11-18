"""Tests for analytics modules."""

import pytest
from datetime import datetime
import numpy as np

from src.analytics.irrigation import IrrigationOptimizer
from src.analytics.nutrients import NutrientManager
from src.analytics.pest_disease import PestDiseaseManager
from src.analytics.yield_prediction import YieldPredictor
from src.analytics.economics import EconomicAnalyzer
from src.data_integration.satellite_client import SatelliteImageryClient
from src.utils.calculations import (
    calculate_growing_degree_days,
    calculate_evapotranspiration,
    convert_units,
    calculate_soil_water_content,
    calculate_nitrogen_requirement,
)


class TestSatelliteClient:
    """Tests for satellite imagery client."""

    def test_calculate_ndvi(self):
        """Test NDVI calculation."""
        client = SatelliteImageryClient()

        # Create test bands
        red = np.array([[0.1, 0.2], [0.15, 0.25]])
        nir = np.array([[0.5, 0.6], [0.55, 0.65]])

        ndvi = client.calculate_ndvi(red, nir)

        # NDVI should be between -1 and 1
        assert np.all(ndvi >= -1)
        assert np.all(ndvi <= 1)

        # For healthy vegetation, NDVI should be positive
        assert np.all(ndvi > 0)

    def test_calculate_ndwi(self):
        """Test NDWI calculation."""
        client = SatelliteImageryClient()

        green = np.array([[0.2, 0.3], [0.25, 0.35]])
        nir = np.array([[0.5, 0.6], [0.55, 0.65]])

        ndwi = client.calculate_ndwi(green, nir)

        # NDWI should be between -1 and 1
        assert np.all(ndwi >= -1)
        assert np.all(ndwi <= 1)

    def test_compute_vegetation_statistics(self):
        """Test vegetation statistics computation."""
        client = SatelliteImageryClient()

        test_array = np.array([[0.5, 0.6, 0.7], [0.55, 0.65, 0.75]])
        stats = client.compute_vegetation_statistics(test_array)

        assert "mean" in stats
        assert "min" in stats
        assert "max" in stats
        assert "std" in stats
        assert stats["mean"] == pytest.approx(0.625, rel=0.01)


class TestIrrigationOptimizer:
    """Tests for irrigation optimizer."""

    @pytest.mark.asyncio
    async def test_generate_irrigation_recommendation(self):
        """Test irrigation recommendation generation."""
        optimizer = IrrigationOptimizer()

        recommendation = await optimizer.generate_irrigation_recommendation(
            field_id=1,
            crop_type="corn",
            growth_stage="vegetative",
            acreage=120,
            latitude=42.0308,
            longitude=-93.6319
        )

        assert "field_id" in recommendation
        assert "decision" in recommendation
        assert "irrigate" in recommendation["decision"]
        assert "confidence_score" in recommendation

        await optimizer.close()


class TestNutrientManager:
    """Tests for nutrient manager."""

    @pytest.mark.asyncio
    async def test_generate_fertilization_recommendation(self):
        """Test fertilization recommendation generation."""
        manager = NutrientManager()

        recommendation = await manager.generate_fertilization_recommendation(
            field_id=1,
            crop_type="corn",
            growth_stage="vegetative",
            target_yield=200,
            acreage=120
        )

        assert "field_id" in recommendation
        assert "total_season_requirements" in recommendation
        assert "application_recommendation" in recommendation
        assert "confidence_score" in recommendation

    def test_calculate_total_requirements(self):
        """Test nutrient requirement calculation."""
        manager = NutrientManager()

        requirements = manager._calculate_total_requirements("corn", 200)

        assert "nitrogen_lbs" in requirements
        assert "phosphorus_lbs" in requirements
        assert "potassium_lbs" in requirements
        assert requirements["nitrogen_lbs"] == 200 * 1.2  # 1.2 lbs N per bushel


class TestPestDiseaseManager:
    """Tests for pest and disease manager."""

    @pytest.mark.asyncio
    async def test_assess_disease_risk(self):
        """Test disease risk assessment."""
        manager = PestDiseaseManager()

        assessment = await manager.assess_disease_risk(
            field_id=1,
            crop_type="corn",
            growth_stage="vegetative",
            latitude=42.0308,
            longitude=-93.6319
        )

        assert "field_id" in assessment
        assert "disease_risks" in assessment
        assert "overall_risk_level" in assessment

        await manager.close()


class TestYieldPredictor:
    """Tests for yield predictor."""

    @pytest.mark.asyncio
    async def test_predict_yield(self):
        """Test yield prediction."""
        predictor = YieldPredictor()

        prediction = await predictor.predict_yield(
            field_id=1,
            crop_type="corn",
            growth_stage="flowering",
            acreage=120,
            planting_date=datetime(2024, 5, 1),
            target_yield=200,
            latitude=42.0308,
            longitude=-93.6319
        )

        assert "field_id" in prediction
        assert "predicted_yield" in prediction
        assert "confidence_score" in prediction
        assert "yield_factors" in prediction
        assert prediction["predicted_yield"] > 0

        await predictor.close()


class TestEconomicAnalyzer:
    """Tests for economic analyzer."""

    @pytest.mark.asyncio
    async def test_calculate_roi(self):
        """Test ROI calculation."""
        analyzer = EconomicAnalyzer()

        roi = await analyzer.calculate_roi(
            field_id=1,
            crop_type="corn",
            acreage=120,
            predicted_yield=195
        )

        assert "field_id" in roi
        assert "costs" in roi
        assert "revenue" in roi
        assert "profitability" in roi
        assert "roi_percentage" in roi["profitability"]

    @pytest.mark.asyncio
    async def test_compare_scenarios(self):
        """Test scenario comparison."""
        analyzer = EconomicAnalyzer()

        scenarios = [
            {"name": "Standard", "predicted_yield": 180},
            {"name": "High Input", "predicted_yield": 210},
        ]

        comparison = await analyzer.compare_scenarios(
            field_id=1,
            crop_type="corn",
            acreage=120,
            scenarios=scenarios
        )

        assert "results" in comparison
        assert len(comparison["results"]) == 2
        assert "best_scenario" in comparison


class TestCalculations:
    """Tests for calculation utilities."""

    def test_calculate_gdd(self):
        """Test Growing Degree Days calculation."""
        gdd = calculate_growing_degree_days(
            temp_max=30,
            temp_min=15,
            base_temp=10
        )

        assert gdd == 12.5  # (30 + 15) / 2 - 10

    def test_calculate_gdd_with_limits(self):
        """Test GDD with temperature limits."""
        gdd = calculate_growing_degree_days(
            temp_max=35,
            temp_min=5,
            base_temp=10,
            upper_temp=30
        )

        # temp_max capped at 30, temp_min raised to 10
        assert gdd == 10  # (30 + 10) / 2 - 10

    def test_calculate_et(self):
        """Test evapotranspiration calculation."""
        et = calculate_evapotranspiration(
            temperature=25,
            humidity=60,
            wind_speed=3,
            solar_radiation=800
        )

        assert et > 0
        assert et < 15  # Reasonable ET range

    def test_convert_units(self):
        """Test unit conversion."""
        # Length
        assert convert_units(1, "inches", "mm") == 25.4
        assert convert_units(25.4, "mm", "inches") == pytest.approx(1, rel=0.01)

        # Area
        assert convert_units(1, "acres", "hectares") == pytest.approx(0.405, rel=0.01)

        # Weight
        assert convert_units(1, "lbs", "kg") == pytest.approx(0.454, rel=0.01)

    def test_calculate_soil_water_content(self):
        """Test soil water content calculation."""
        result = calculate_soil_water_content(
            field_capacity=0.35,
            wilting_point=0.15,
            current_moisture=0.25
        )

        assert "depletion_percent" in result
        assert "plant_available_water_percent" in result
        assert result["depletion_percent"] == 50  # (0.2 - 0.1) / 0.2 * 100

    def test_calculate_nitrogen_requirement(self):
        """Test nitrogen requirement calculation."""
        n_req = calculate_nitrogen_requirement(
            target_yield=200,
            crop_type="corn"
        )

        assert n_req == 200 * 1.2  # 240 lbs/acre

        # With N credit from soybeans
        n_req_credit = calculate_nitrogen_requirement(
            target_yield=200,
            crop_type="corn",
            previous_crop="soybeans"
        )

        assert n_req_credit == 200 * 1.2 - 40  # 200 lbs/acre


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
