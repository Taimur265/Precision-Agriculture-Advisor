"""Farm data service for managing farm, field, and crop information."""

from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from loguru import logger

from src.models.farm import Farm, Field, Crop, GrowthStage
from src.models.economics import CostRecord, YieldRecord


class FarmDataService:
    """Service for managing farm and field data."""

    def __init__(self, db_session: Optional[AsyncSession] = None):
        self.db = db_session

    async def create_farm(self, farm_data: dict) -> dict:
        """
        Create a new farm.

        Args:
            farm_data: Dictionary with farm details

        Returns:
            Created farm as dictionary
        """
        logger.info(f"Creating new farm: {farm_data.get('name')}")

        if self.db is None:
            # Return mock data if no database
            return {
                "id": 1,
                "name": farm_data.get("name", "New Farm"),
                "owner_name": farm_data.get("owner_name"),
                "location": farm_data.get("location"),
                "total_acreage": farm_data.get("total_acreage"),
                "latitude": farm_data.get("latitude"),
                "longitude": farm_data.get("longitude"),
                "created_at": datetime.utcnow().isoformat()
            }

        farm = Farm(**farm_data)
        self.db.add(farm)
        await self.db.commit()
        await self.db.refresh(farm)

        return self._farm_to_dict(farm)

    async def get_farm(self, farm_id: int) -> Optional[dict]:
        """
        Get farm by ID.

        Args:
            farm_id: Farm identifier

        Returns:
            Farm dictionary or None
        """
        if self.db is None:
            return self._get_mock_farm(farm_id)

        query = select(Farm).where(Farm.id == farm_id).options(
            selectinload(Farm.fields)
        )
        result = await self.db.execute(query)
        farm = result.scalar_one_or_none()

        return self._farm_to_dict(farm) if farm else None

    async def create_field(self, farm_id: int, field_data: dict) -> dict:
        """
        Create a new field for a farm.

        Args:
            farm_id: Parent farm ID
            field_data: Dictionary with field details

        Returns:
            Created field as dictionary
        """
        logger.info(f"Creating new field for farm {farm_id}: {field_data.get('name')}")

        if self.db is None:
            return {
                "id": 1,
                "farm_id": farm_id,
                **field_data,
                "created_at": datetime.utcnow().isoformat()
            }

        field = Field(farm_id=farm_id, **field_data)
        self.db.add(field)
        await self.db.commit()
        await self.db.refresh(field)

        return self._field_to_dict(field)

    async def get_field(self, field_id: int) -> Optional[dict]:
        """
        Get field by ID with all related data.

        Args:
            field_id: Field identifier

        Returns:
            Field dictionary with crops and sensors or None
        """
        if self.db is None:
            return self._get_mock_field(field_id)

        query = select(Field).where(Field.id == field_id).options(
            selectinload(Field.crops),
            selectinload(Field.soil_sensors)
        )
        result = await self.db.execute(query)
        field = result.scalar_one_or_none()

        return self._field_to_dict(field) if field else None

    async def get_fields_for_farm(self, farm_id: int) -> list[dict]:
        """
        Get all fields for a farm.

        Args:
            farm_id: Farm identifier

        Returns:
            List of field dictionaries
        """
        if self.db is None:
            return [self._get_mock_field(1), self._get_mock_field(2)]

        query = select(Field).where(Field.farm_id == farm_id).options(
            selectinload(Field.crops)
        )
        result = await self.db.execute(query)
        fields = result.scalars().all()

        return [self._field_to_dict(f) for f in fields]

    async def create_crop(self, field_id: int, crop_data: dict) -> dict:
        """
        Create a new crop for a field.

        Args:
            field_id: Parent field ID
            crop_data: Dictionary with crop details

        Returns:
            Created crop as dictionary
        """
        logger.info(f"Creating new crop for field {field_id}: {crop_data.get('crop_type')}")

        if self.db is None:
            return {
                "id": 1,
                "field_id": field_id,
                **crop_data,
                "growth_stage": "germination",
                "created_at": datetime.utcnow().isoformat()
            }

        crop = Crop(field_id=field_id, **crop_data)
        self.db.add(crop)
        await self.db.commit()
        await self.db.refresh(crop)

        return self._crop_to_dict(crop)

    async def update_growth_stage(
        self, crop_id: int, new_stage: str, days_after_planting: int
    ) -> dict:
        """
        Update crop growth stage.

        Args:
            crop_id: Crop identifier
            new_stage: New growth stage
            days_after_planting: Days since planting

        Returns:
            Updated crop dictionary
        """
        if self.db is None:
            return {
                "id": crop_id,
                "growth_stage": new_stage,
                "days_after_planting": days_after_planting,
                "updated_at": datetime.utcnow().isoformat()
            }

        query = select(Crop).where(Crop.id == crop_id)
        result = await self.db.execute(query)
        crop = result.scalar_one_or_none()

        if crop:
            crop.growth_stage = GrowthStage(new_stage)
            crop.days_after_planting = days_after_planting
            await self.db.commit()
            return self._crop_to_dict(crop)

        return None

    async def get_active_crop(self, field_id: int) -> Optional[dict]:
        """
        Get the currently active crop for a field.

        Args:
            field_id: Field identifier

        Returns:
            Active crop dictionary or None
        """
        if self.db is None:
            return self._get_mock_crop(field_id)

        query = (
            select(Crop)
            .where(Crop.field_id == field_id)
            .where(Crop.actual_harvest_date.is_(None))
            .order_by(Crop.planting_date.desc())
        )
        result = await self.db.execute(query)
        crop = result.scalar_one_or_none()

        return self._crop_to_dict(crop) if crop else None

    async def record_cost(self, cost_data: dict) -> dict:
        """
        Record a cost entry.

        Args:
            cost_data: Dictionary with cost details

        Returns:
            Created cost record dictionary
        """
        if self.db is None:
            return {
                "id": 1,
                **cost_data,
                "created_at": datetime.utcnow().isoformat()
            }

        cost = CostRecord(**cost_data)
        self.db.add(cost)
        await self.db.commit()
        await self.db.refresh(cost)

        return {
            "id": cost.id,
            "field_id": cost.field_id,
            "category": cost.category,
            "total_cost": cost.total_cost,
            "date_incurred": cost.date_incurred.isoformat()
        }

    async def record_yield(self, yield_data: dict) -> dict:
        """
        Record a yield entry.

        Args:
            yield_data: Dictionary with yield details

        Returns:
            Created yield record dictionary
        """
        if self.db is None:
            return {
                "id": 1,
                **yield_data,
                "created_at": datetime.utcnow().isoformat()
            }

        yield_record = YieldRecord(**yield_data)
        self.db.add(yield_record)
        await self.db.commit()
        await self.db.refresh(yield_record)

        return {
            "id": yield_record.id,
            "field_id": yield_record.field_id,
            "total_yield": yield_record.total_yield,
            "yield_per_acre": yield_record.yield_per_acre,
            "harvest_date": yield_record.harvest_date.isoformat()
        }

    async def update_field_health_score(self, field_id: int, health_score: float) -> dict:
        """
        Update the health score for a field.

        Args:
            field_id: Field identifier
            health_score: New health score (0-100)

        Returns:
            Updated field summary
        """
        if self.db is None:
            return {
                "field_id": field_id,
                "health_score": health_score,
                "updated_at": datetime.utcnow().isoformat()
            }

        query = select(Field).where(Field.id == field_id)
        result = await self.db.execute(query)
        field = result.scalar_one_or_none()

        if field:
            field.health_score = health_score
            await self.db.commit()
            return {
                "field_id": field_id,
                "health_score": health_score,
                "updated_at": datetime.utcnow().isoformat()
            }

        return None

    def _farm_to_dict(self, farm: Farm) -> dict:
        """Convert Farm model to dictionary."""
        return {
            "id": farm.id,
            "name": farm.name,
            "owner_name": farm.owner_name,
            "location": farm.location,
            "total_acreage": farm.total_acreage,
            "latitude": farm.latitude,
            "longitude": farm.longitude,
            "created_at": farm.created_at.isoformat() if farm.created_at else None,
            "field_count": len(farm.fields) if farm.fields else 0
        }

    def _field_to_dict(self, field: Field) -> dict:
        """Convert Field model to dictionary."""
        return {
            "id": field.id,
            "farm_id": field.farm_id,
            "name": field.name,
            "acreage": field.acreage,
            "centroid_lat": field.centroid_lat,
            "centroid_lon": field.centroid_lon,
            "soil_type": field.soil_type,
            "soil_texture": field.soil_texture,
            "irrigation_type": field.irrigation_type,
            "irrigation_efficiency": field.irrigation_efficiency,
            "health_score": field.health_score,
            "field_capacity": field.field_capacity,
            "wilting_point": field.wilting_point,
            "created_at": field.created_at.isoformat() if field.created_at else None
        }

    def _crop_to_dict(self, crop: Crop) -> dict:
        """Convert Crop model to dictionary."""
        return {
            "id": crop.id,
            "field_id": crop.field_id,
            "crop_type": crop.crop_type,
            "variety": crop.variety,
            "planting_date": crop.planting_date.isoformat() if crop.planting_date else None,
            "expected_harvest_date": crop.expected_harvest_date.isoformat() if crop.expected_harvest_date else None,
            "growth_stage": crop.growth_stage.value if crop.growth_stage else None,
            "days_after_planting": crop.days_after_planting,
            "water_requirement_daily": crop.water_requirement_daily,
            "target_yield": crop.target_yield,
            "predicted_yield": crop.predicted_yield,
            "season_year": crop.season_year
        }

    def _get_mock_farm(self, farm_id: int) -> dict:
        """Generate mock farm data for demonstration."""
        return {
            "id": farm_id,
            "name": "Demo Farm",
            "owner_name": "John Farmer",
            "location": "Iowa, USA",
            "total_acreage": 500,
            "latitude": 42.0308,
            "longitude": -93.6319,
            "created_at": datetime.utcnow().isoformat(),
            "field_count": 3
        }

    def _get_mock_field(self, field_id: int) -> dict:
        """Generate mock field data for demonstration."""
        return {
            "id": field_id,
            "farm_id": 1,
            "name": f"Field {field_id}",
            "acreage": 120,
            "centroid_lat": 42.0308 + (field_id * 0.01),
            "centroid_lon": -93.6319 + (field_id * 0.01),
            "soil_type": "Mollisol",
            "soil_texture": "loamy",
            "irrigation_type": "center_pivot",
            "irrigation_efficiency": 0.85,
            "health_score": 78,
            "field_capacity": 0.35,
            "wilting_point": 0.15,
            "created_at": datetime.utcnow().isoformat()
        }

    def _get_mock_crop(self, field_id: int) -> dict:
        """Generate mock crop data for demonstration."""
        planting_date = datetime.utcnow().replace(month=5, day=1)
        return {
            "id": 1,
            "field_id": field_id,
            "crop_type": "corn",
            "variety": "Pioneer P1197",
            "planting_date": planting_date.isoformat(),
            "expected_harvest_date": planting_date.replace(month=10, day=15).isoformat(),
            "growth_stage": "vegetative",
            "days_after_planting": (datetime.utcnow() - planting_date).days,
            "water_requirement_daily": 0.25,
            "target_yield": 200,
            "predicted_yield": 195,
            "season_year": datetime.utcnow().year
        }
