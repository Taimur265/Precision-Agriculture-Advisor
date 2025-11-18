"""Weather data client for meteorological information and forecasts."""

import httpx
from datetime import datetime, timedelta
from typing import Optional
import math
from loguru import logger

from config.settings import get_settings


class WeatherDataClient:
    """Client for fetching weather data and forecasts."""

    def __init__(self):
        self.settings = get_settings()
        self.client = httpx.AsyncClient(timeout=30.0)

    async def get_current_weather(
        self, latitude: float, longitude: float
    ) -> dict:
        """
        Fetch current weather conditions.

        Args:
            latitude: Location latitude
            longitude: Location longitude

        Returns:
            Dictionary with current weather data
        """
        logger.info(f"Fetching current weather for ({latitude}, {longitude})")

        # In production, this would call actual weather API
        # Return simulated data structure
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "temperature": 25.5,
            "temperature_min": 18.0,
            "temperature_max": 32.0,
            "feels_like": 26.0,
            "humidity": 65.0,
            "dew_point": 18.5,
            "pressure": 1013.25,
            "wind_speed": 3.5,
            "wind_direction": 180,
            "wind_gust": 5.2,
            "cloud_cover": 30.0,
            "visibility": 10.0,
            "precipitation": 0.0,
            "uv_index": 6.0,
            "solar_radiation": 850.0,
            "description": "Partly cloudy"
        }

    async def get_forecast(
        self,
        latitude: float,
        longitude: float,
        days: int = 7
    ) -> list[dict]:
        """
        Fetch weather forecast.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            days: Number of days to forecast (max 14)

        Returns:
            List of daily forecast dictionaries
        """
        logger.info(f"Fetching {days}-day forecast for ({latitude}, {longitude})")

        # Generate simulated forecast data
        forecasts = []
        base_date = datetime.utcnow().date()

        for i in range(min(days, 14)):
            forecast_date = base_date + timedelta(days=i)
            # Simulate weather with some variation
            base_temp = 25 + (i % 5) - 2

            forecasts.append({
                "date": forecast_date.isoformat(),
                "temperature_min": base_temp - 7 + (i % 3),
                "temperature_max": base_temp + 7 + (i % 4),
                "temperature_avg": base_temp,
                "humidity_avg": 60 + (i % 20),
                "precipitation_probability": min(100, (i * 10) % 80),
                "precipitation_amount": 0 if i % 3 != 0 else 5.0 + (i % 10),
                "wind_speed_avg": 3.0 + (i % 5),
                "wind_direction": (180 + i * 15) % 360,
                "cloud_cover": 20 + (i * 5) % 60,
                "uv_index": max(1, 8 - i % 4),
                "reference_et": self._calculate_reference_et(
                    base_temp, 60 + (i % 20), 3.0 + (i % 5), 800 - i * 20
                ),
                "description": self._get_weather_description(
                    min(100, (i * 10) % 80), 0 if i % 3 != 0 else 5.0
                )
            })

        return forecasts

    async def get_historical_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: datetime,
        end_date: datetime
    ) -> list[dict]:
        """
        Fetch historical weather data.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start of historical period
            end_date: End of historical period

        Returns:
            List of daily historical weather data
        """
        logger.info(
            f"Fetching historical weather for ({latitude}, {longitude}) "
            f"from {start_date.date()} to {end_date.date()}"
        )

        historical_data = []
        current_date = start_date.date()
        end = end_date.date()

        day_count = 0
        while current_date <= end:
            # Simulate historical data with seasonal variation
            day_of_year = current_date.timetuple().tm_yday
            seasonal_temp = 20 + 15 * math.sin((day_of_year - 80) * 2 * math.pi / 365)

            historical_data.append({
                "date": current_date.isoformat(),
                "temperature_min": seasonal_temp - 6,
                "temperature_max": seasonal_temp + 8,
                "temperature_avg": seasonal_temp,
                "humidity_avg": 55 + 20 * math.cos(day_of_year * 2 * math.pi / 365),
                "precipitation": 2.5 if day_count % 5 == 0 else 0,
                "wind_speed_avg": 3.5,
                "solar_radiation": 600 + 300 * math.sin((day_of_year - 80) * 2 * math.pi / 365),
                "reference_et": 4.5 + 2 * math.sin((day_of_year - 80) * 2 * math.pi / 365)
            })

            current_date += timedelta(days=1)
            day_count += 1

        return historical_data

    def _calculate_reference_et(
        self,
        temperature: float,
        humidity: float,
        wind_speed: float,
        solar_radiation: float
    ) -> float:
        """
        Calculate reference evapotranspiration using FAO Penman-Monteith equation.

        Simplified version for demonstration.

        Args:
            temperature: Air temperature (°C)
            humidity: Relative humidity (%)
            wind_speed: Wind speed at 2m (m/s)
            solar_radiation: Solar radiation (W/m²)

        Returns:
            Reference ET in mm/day
        """
        # Saturation vapor pressure (kPa)
        es = 0.6108 * math.exp((17.27 * temperature) / (temperature + 237.3))

        # Actual vapor pressure (kPa)
        ea = es * humidity / 100

        # Vapor pressure deficit
        vpd = es - ea

        # Slope of saturation vapor pressure curve
        delta = (4098 * es) / ((temperature + 237.3) ** 2)

        # Psychrometric constant (kPa/°C) at sea level
        gamma = 0.066

        # Net radiation (simplified conversion from W/m² to MJ/m²/day)
        rn = solar_radiation * 0.0864 * 0.75  # Approximate net from total

        # FAO Penman-Monteith (simplified)
        et_num = 0.408 * delta * rn + gamma * (900 / (temperature + 273)) * wind_speed * vpd
        et_den = delta + gamma * (1 + 0.34 * wind_speed)

        et0 = et_num / et_den

        return round(max(0, et0), 2)

    def _get_weather_description(
        self, precip_probability: float, precip_amount: float
    ) -> str:
        """Generate weather description based on conditions."""
        if precip_probability > 70 and precip_amount > 10:
            return "Heavy rain expected"
        elif precip_probability > 50:
            return "Rain likely"
        elif precip_probability > 30:
            return "Chance of rain"
        else:
            return "Mostly sunny"

    async def get_growing_degree_days(
        self,
        latitude: float,
        longitude: float,
        start_date: datetime,
        base_temp: float = 10.0,
        max_temp: float = 30.0
    ) -> dict:
        """
        Calculate accumulated Growing Degree Days (GDD).

        GDD = max(0, (Tmax + Tmin) / 2 - Tbase)

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Planting or reference date
            base_temp: Base temperature for crop (default 10°C for corn)
            max_temp: Maximum temperature threshold

        Returns:
            Dictionary with GDD accumulation data
        """
        historical = await self.get_historical_weather(
            latitude, longitude, start_date, datetime.utcnow()
        )

        accumulated_gdd = 0
        daily_gdd = []

        for day in historical:
            # Apply temperature limits
            tmax = min(day["temperature_max"], max_temp)
            tmin = max(day["temperature_min"], base_temp)

            # Calculate GDD
            gdd = max(0, (tmax + tmin) / 2 - base_temp)
            accumulated_gdd += gdd

            daily_gdd.append({
                "date": day["date"],
                "daily_gdd": round(gdd, 1),
                "accumulated_gdd": round(accumulated_gdd, 1)
            })

        return {
            "start_date": start_date.date().isoformat(),
            "end_date": datetime.utcnow().date().isoformat(),
            "base_temperature": base_temp,
            "total_gdd": round(accumulated_gdd, 1),
            "daily_data": daily_gdd
        }

    async def get_frost_risk(
        self, latitude: float, longitude: float, days: int = 7
    ) -> dict:
        """
        Assess frost risk for upcoming days.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            days: Number of days to assess

        Returns:
            Dictionary with frost risk assessment
        """
        forecast = await self.get_forecast(latitude, longitude, days)

        frost_risk_days = []
        for day in forecast:
            min_temp = day["temperature_min"]

            if min_temp <= 0:
                risk_level = "high"
            elif min_temp <= 2:
                risk_level = "moderate"
            elif min_temp <= 5:
                risk_level = "low"
            else:
                risk_level = "none"

            frost_risk_days.append({
                "date": day["date"],
                "min_temperature": min_temp,
                "risk_level": risk_level
            })

        return {
            "assessment_date": datetime.utcnow().isoformat(),
            "days_assessed": days,
            "frost_risk_days": frost_risk_days,
            "any_frost_risk": any(d["risk_level"] != "none" for d in frost_risk_days)
        }

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
