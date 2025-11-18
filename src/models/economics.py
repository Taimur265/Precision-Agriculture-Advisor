"""Economic analysis and ROI models."""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON
from datetime import datetime

from .database import Base


class CostRecord(Base):
    """Record of costs incurred for farm operations."""

    __tablename__ = "cost_records"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"))

    # Cost category
    category = Column(String(100), nullable=False)
    # Categories: seed, fertilizer, pesticide, herbicide, irrigation, labor, equipment, etc.
    subcategory = Column(String(100))

    # Cost details
    description = Column(String(500))
    quantity = Column(Float)
    unit = Column(String(50))
    unit_cost = Column(Float)
    total_cost = Column(Float, nullable=False)

    # Date
    date_incurred = Column(DateTime, nullable=False)

    # Application details (if applicable)
    application_rate = Column(Float)
    application_area = Column(Float)  # acres

    # Vendor information
    vendor = Column(String(255))
    invoice_number = Column(String(100))

    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class YieldRecord(Base):
    """Record of crop yields and quality metrics."""

    __tablename__ = "yield_records"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)

    # Harvest details
    harvest_date = Column(DateTime, nullable=False)
    harvested_area = Column(Float)  # acres

    # Yield measurements
    total_yield = Column(Float, nullable=False)
    yield_unit = Column(String(50))  # bushels, tons, lbs, etc.
    yield_per_acre = Column(Float)

    # Quality metrics
    moisture_content = Column(Float)  # percentage
    test_weight = Column(Float)  # lbs per bushel
    protein_content = Column(Float)  # percentage
    damage_percentage = Column(Float)
    foreign_material = Column(Float)  # percentage

    # Quality grade
    grade = Column(String(50))  # USDA grade or equivalent

    # Pricing
    market_price = Column(Float)  # per unit
    premium_discount = Column(Float)  # price adjustment for quality
    gross_revenue = Column(Float)

    # Spatial variability
    zone_yields = Column(JSON)  # Yield by management zone

    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ROIAnalysis(Base):
    """Return on investment analysis for management practices."""

    __tablename__ = "roi_analyses"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id"))

    # Analysis period
    analysis_name = Column(String(255))
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    season_year = Column(Integer)

    # Cost summary
    total_input_costs = Column(Float)
    seed_costs = Column(Float)
    fertilizer_costs = Column(Float)
    pesticide_costs = Column(Float)
    irrigation_costs = Column(Float)
    labor_costs = Column(Float)
    equipment_costs = Column(Float)
    other_costs = Column(Float)

    # Revenue
    gross_revenue = Column(Float)
    net_revenue = Column(Float)

    # ROI metrics
    profit_per_acre = Column(Float)
    roi_percentage = Column(Float)
    break_even_yield = Column(Float)

    # Efficiency metrics
    cost_per_bushel = Column(Float)
    water_use_efficiency = Column(Float)  # yield per acre-inch
    fertilizer_use_efficiency = Column(Float)  # yield per lb N

    # Comparisons
    comparison_baseline = Column(String(100))  # What we're comparing against
    roi_vs_baseline = Column(Float)  # Percentage difference
    yield_vs_baseline = Column(Float)

    # Scenario analysis
    scenarios = Column(JSON)  # Different what-if scenarios

    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MarketPrice(Base):
    """Historical and current market prices for commodities."""

    __tablename__ = "market_prices"

    id = Column(Integer, primary_key=True, index=True)

    # Commodity
    commodity = Column(String(100), nullable=False)  # corn, soybeans, wheat, etc.
    market = Column(String(100))  # CBOT, local elevator, etc.

    # Price data
    date = Column(DateTime, nullable=False, index=True)
    price = Column(Float, nullable=False)
    unit = Column(String(50))  # per bushel, per ton, etc.

    # Contract details (for futures)
    contract_month = Column(String(20))
    contract_year = Column(Integer)

    # Additional metrics
    basis = Column(Float)  # Local basis vs futures
    volume = Column(Integer)

    # Metadata
    source = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
