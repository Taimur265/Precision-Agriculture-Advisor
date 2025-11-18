"""Satellite imagery client for vegetation indices and remote sensing data."""

import httpx
from datetime import datetime, timedelta
from typing import Optional
import numpy as np
from loguru import logger

from config.settings import get_settings


class SatelliteImageryClient:
    """Client for fetching and processing satellite imagery data."""

    def __init__(self):
        self.settings = get_settings()
        self.client = httpx.AsyncClient(timeout=60.0)

    async def get_latest_imagery(
        self,
        field_id: int,
        bbox: tuple[float, float, float, float],
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        max_cloud_cover: float = 20.0
    ) -> dict:
        """
        Fetch latest satellite imagery for a field.

        Args:
            field_id: Field identifier
            bbox: Bounding box (min_lon, min_lat, max_lon, max_lat)
            start_date: Start date for imagery search
            end_date: End date for imagery search
            max_cloud_cover: Maximum acceptable cloud cover percentage

        Returns:
            Dictionary with imagery metadata and download information
        """
        if end_date is None:
            end_date = datetime.utcnow()
        if start_date is None:
            start_date = end_date - timedelta(days=30)

        logger.info(f"Fetching satellite imagery for field {field_id}")
        logger.debug(f"Date range: {start_date} to {end_date}, Max cloud cover: {max_cloud_cover}%")

        # In production, this would call actual satellite APIs
        # For now, return simulated data structure
        return {
            "field_id": field_id,
            "source": "sentinel_2",
            "acquisition_date": end_date - timedelta(days=3),
            "cloud_cover_percent": 5.0,
            "spatial_resolution": 10.0,
            "bbox": bbox,
            "bands_available": ["B02", "B03", "B04", "B08", "B11", "B12"],
            "status": "available"
        }

    def calculate_ndvi(self, red_band: np.ndarray, nir_band: np.ndarray) -> np.ndarray:
        """
        Calculate Normalized Difference Vegetation Index.

        NDVI = (NIR - Red) / (NIR + Red)

        Args:
            red_band: Red band values (Sentinel-2 B04 or Landsat B4)
            nir_band: Near-infrared band values (Sentinel-2 B08 or Landsat B5)

        Returns:
            NDVI array with values from -1 to 1
        """
        # Avoid division by zero
        denominator = nir_band + red_band
        ndvi = np.where(
            denominator != 0,
            (nir_band - red_band) / denominator,
            0
        )
        return np.clip(ndvi, -1, 1)

    def calculate_ndwi(self, green_band: np.ndarray, nir_band: np.ndarray) -> np.ndarray:
        """
        Calculate Normalized Difference Water Index.

        NDWI = (Green - NIR) / (Green + NIR)

        Args:
            green_band: Green band values (Sentinel-2 B03)
            nir_band: Near-infrared band values (Sentinel-2 B08)

        Returns:
            NDWI array with values from -1 to 1
        """
        denominator = green_band + nir_band
        ndwi = np.where(
            denominator != 0,
            (green_band - nir_band) / denominator,
            0
        )
        return np.clip(ndwi, -1, 1)

    def calculate_lai(self, ndvi: np.ndarray) -> np.ndarray:
        """
        Estimate Leaf Area Index from NDVI.

        Using empirical relationship: LAI = -ln((0.69 - NDVI) / 0.59) / 0.91

        Args:
            ndvi: NDVI array

        Returns:
            LAI estimates
        """
        # Clip NDVI to valid range for LAI calculation
        ndvi_clipped = np.clip(ndvi, 0.1, 0.68)
        lai = -np.log((0.69 - ndvi_clipped) / 0.59) / 0.91
        return np.clip(lai, 0, 8)  # Typical LAI range

    def calculate_chlorophyll_index(
        self, red_edge_band: np.ndarray, nir_band: np.ndarray
    ) -> np.ndarray:
        """
        Calculate Chlorophyll Index using Red Edge bands.

        CI = (NIR / Red Edge) - 1

        Args:
            red_edge_band: Red edge band (Sentinel-2 B05)
            nir_band: Near-infrared band

        Returns:
            Chlorophyll index array
        """
        ci = np.where(
            red_edge_band != 0,
            (nir_band / red_edge_band) - 1,
            0
        )
        return ci

    def compute_vegetation_statistics(self, index_array: np.ndarray) -> dict:
        """
        Compute statistical summary of a vegetation index.

        Args:
            index_array: Array of vegetation index values

        Returns:
            Dictionary with statistical metrics
        """
        # Remove invalid values (NaN, inf)
        valid_data = index_array[np.isfinite(index_array)]

        if len(valid_data) == 0:
            return {
                "mean": None,
                "min": None,
                "max": None,
                "std": None,
                "median": None,
                "percentile_10": None,
                "percentile_25": None,
                "percentile_75": None,
                "percentile_90": None,
                "cv": None
            }

        return {
            "mean": float(np.mean(valid_data)),
            "min": float(np.min(valid_data)),
            "max": float(np.max(valid_data)),
            "std": float(np.std(valid_data)),
            "median": float(np.median(valid_data)),
            "percentile_10": float(np.percentile(valid_data, 10)),
            "percentile_25": float(np.percentile(valid_data, 25)),
            "percentile_75": float(np.percentile(valid_data, 75)),
            "percentile_90": float(np.percentile(valid_data, 90)),
            "cv": float(np.std(valid_data) / np.mean(valid_data)) if np.mean(valid_data) != 0 else None
        }

    async def analyze_field_health(
        self,
        field_id: int,
        bbox: tuple[float, float, float, float]
    ) -> dict:
        """
        Perform comprehensive field health analysis using satellite imagery.

        Args:
            field_id: Field identifier
            bbox: Bounding box coordinates

        Returns:
            Dictionary with health analysis results
        """
        # Fetch imagery (in production, this gets real data)
        imagery = await self.get_latest_imagery(field_id, bbox)

        # Simulate vegetation indices calculation
        # In production, these would be computed from actual imagery
        simulated_ndvi = np.random.normal(0.65, 0.15, (100, 100))
        simulated_ndvi = np.clip(simulated_ndvi, -1, 1)

        simulated_ndwi = np.random.normal(0.2, 0.1, (100, 100))
        simulated_ndwi = np.clip(simulated_ndwi, -1, 1)

        ndvi_stats = self.compute_vegetation_statistics(simulated_ndvi)
        ndwi_stats = self.compute_vegetation_statistics(simulated_ndwi)
        lai_stats = self.compute_vegetation_statistics(self.calculate_lai(simulated_ndvi))

        # Calculate health score (0-100)
        # Based on NDVI thresholds from settings
        mean_ndvi = ndvi_stats["mean"] or 0
        if mean_ndvi >= self.settings.ndvi_healthy_threshold:
            health_score = 80 + (mean_ndvi - 0.6) * 50
        elif mean_ndvi >= self.settings.ndvi_stress_threshold:
            health_score = 40 + (mean_ndvi - 0.3) * 133
        else:
            health_score = mean_ndvi * 133

        health_score = min(100, max(0, health_score))

        return {
            "field_id": field_id,
            "analysis_date": datetime.utcnow().isoformat(),
            "imagery_date": imagery["acquisition_date"].isoformat(),
            "health_score": round(health_score, 1),
            "ndvi": ndvi_stats,
            "ndwi": ndwi_stats,
            "lai": lai_stats,
            "stress_areas_percent": round(
                np.sum(simulated_ndvi < self.settings.ndvi_stress_threshold) / simulated_ndvi.size * 100, 1
            ),
            "recommendations": self._generate_health_recommendations(
                mean_ndvi, ndwi_stats["mean"], health_score
            )
        }

    def _generate_health_recommendations(
        self,
        mean_ndvi: float,
        mean_ndwi: Optional[float],
        health_score: float
    ) -> list[str]:
        """Generate recommendations based on vegetation indices."""
        recommendations = []

        if mean_ndvi < self.settings.ndvi_stress_threshold:
            recommendations.append(
                "Significant crop stress detected. Investigate potential causes: "
                "water stress, nutrient deficiency, or pest/disease pressure."
            )
        elif mean_ndvi < self.settings.ndvi_healthy_threshold:
            recommendations.append(
                "Moderate stress indicators present. Monitor closely and consider "
                "targeted interventions in affected zones."
            )

        if mean_ndwi is not None and mean_ndwi < 0.1:
            recommendations.append(
                "Low water content detected. Consider irrigation if soil moisture "
                "data confirms water stress."
            )

        if health_score >= 80:
            recommendations.append(
                "Crop is performing well. Maintain current management practices."
            )

        return recommendations

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
