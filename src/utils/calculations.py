"""Common calculation utilities for agricultural data."""

import math
from typing import Optional


def calculate_growing_degree_days(
    temp_max: float,
    temp_min: float,
    base_temp: float = 10.0,
    upper_temp: float = 30.0
) -> float:
    """
    Calculate Growing Degree Days (GDD).

    GDD = max(0, (Tmax + Tmin) / 2 - Tbase)

    Args:
        temp_max: Maximum daily temperature (°C)
        temp_min: Minimum daily temperature (°C)
        base_temp: Base temperature for crop (°C)
        upper_temp: Upper temperature threshold (°C)

    Returns:
        GDD value for the day
    """
    # Apply temperature limits
    temp_max = min(temp_max, upper_temp)
    temp_min = max(temp_min, base_temp)

    # Calculate GDD
    gdd = max(0, (temp_max + temp_min) / 2 - base_temp)

    return round(gdd, 2)


def calculate_evapotranspiration(
    temperature: float,
    humidity: float,
    wind_speed: float,
    solar_radiation: float,
    elevation: float = 0
) -> float:
    """
    Calculate reference evapotranspiration using FAO Penman-Monteith.

    Args:
        temperature: Air temperature (°C)
        humidity: Relative humidity (%)
        wind_speed: Wind speed at 2m height (m/s)
        solar_radiation: Solar radiation (W/m²)
        elevation: Site elevation (m)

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

    # Atmospheric pressure (kPa)
    pressure = 101.3 * ((293 - 0.0065 * elevation) / 293) ** 5.26

    # Psychrometric constant (kPa/°C)
    gamma = 0.000665 * pressure

    # Net radiation (MJ/m²/day) - simplified conversion
    rn = solar_radiation * 0.0864 * 0.75

    # FAO Penman-Monteith equation
    et_num = 0.408 * delta * rn + gamma * (900 / (temperature + 273)) * wind_speed * vpd
    et_den = delta + gamma * (1 + 0.34 * wind_speed)

    et0 = et_num / et_den

    return round(max(0, et0), 2)


def convert_units(
    value: float,
    from_unit: str,
    to_unit: str
) -> float:
    """
    Convert between common agricultural units.

    Args:
        value: Value to convert
        from_unit: Source unit
        to_unit: Target unit

    Returns:
        Converted value
    """
    # Define conversion factors
    conversions = {
        # Length
        ("inches", "mm"): 25.4,
        ("mm", "inches"): 1/25.4,
        ("feet", "meters"): 0.3048,
        ("meters", "feet"): 3.28084,

        # Area
        ("acres", "hectares"): 0.404686,
        ("hectares", "acres"): 2.47105,
        ("sqft", "sqm"): 0.092903,
        ("sqm", "sqft"): 10.7639,

        # Volume
        ("gallons", "liters"): 3.78541,
        ("liters", "gallons"): 0.264172,
        ("acre_inches", "gallons"): 27154,

        # Weight
        ("lbs", "kg"): 0.453592,
        ("kg", "lbs"): 2.20462,
        ("tons", "kg"): 907.185,

        # Temperature
        ("fahrenheit", "celsius"): lambda f: (f - 32) * 5/9,
        ("celsius", "fahrenheit"): lambda c: c * 9/5 + 32,

        # Yield
        ("bushels_acre", "kg_ha"): 62.77,  # Approximate for corn
        ("kg_ha", "bushels_acre"): 0.01594,
    }

    key = (from_unit.lower(), to_unit.lower())

    if key in conversions:
        factor = conversions[key]
        if callable(factor):
            return round(factor(value), 4)
        return round(value * factor, 4)
    elif from_unit == to_unit:
        return value
    else:
        raise ValueError(f"Conversion from {from_unit} to {to_unit} not supported")


def calculate_soil_water_content(
    field_capacity: float,
    wilting_point: float,
    current_moisture: float
) -> dict:
    """
    Calculate soil water status metrics.

    Args:
        field_capacity: Soil field capacity (volumetric)
        wilting_point: Permanent wilting point (volumetric)
        current_moisture: Current soil moisture (volumetric)

    Returns:
        Dictionary with water status metrics
    """
    # Available water capacity
    awc = field_capacity - wilting_point

    # Current available water
    current_aw = max(0, current_moisture - wilting_point)

    # Depletion percentage
    depletion = ((awc - current_aw) / awc * 100) if awc > 0 else 0

    # Plant available water percentage
    paw_percent = (current_aw / awc * 100) if awc > 0 else 0

    return {
        "available_water_capacity": round(awc, 3),
        "current_available_water": round(current_aw, 3),
        "depletion_percent": round(depletion, 1),
        "plant_available_water_percent": round(paw_percent, 1)
    }


def calculate_nitrogen_requirement(
    target_yield: float,
    crop_type: str,
    soil_om_percent: float = 3.0,
    previous_crop: Optional[str] = None
) -> float:
    """
    Calculate nitrogen requirement for target yield.

    Args:
        target_yield: Target yield (bushels/acre)
        crop_type: Type of crop
        soil_om_percent: Soil organic matter percentage
        previous_crop: Previous crop (for N credits)

    Returns:
        Nitrogen requirement in lbs/acre
    """
    # N requirement per bushel
    n_per_bushel = {
        "corn": 1.2,
        "wheat": 2.0,
        "soybeans": 0,  # N-fixing
        "cotton": 0.05  # lbs per lb lint
    }

    base_n = target_yield * n_per_bushel.get(crop_type.lower(), 1.0)

    # N credit from soil organic matter (rough estimate)
    om_credit = (soil_om_percent - 2) * 20 if soil_om_percent > 2 else 0

    # N credit from previous legume crop
    legume_credit = 40 if previous_crop and previous_crop.lower() in ["soybeans", "alfalfa", "clover"] else 0

    total_n = max(0, base_n - om_credit - legume_credit)

    return round(total_n, 1)
