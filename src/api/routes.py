"""API routes for Precision Agriculture Advisor."""

from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime
from loguru import logger

from src.services.advisor import AgricultureAdvisor
from src.data_integration.farm_data import FarmDataService
from src.api.schemas import (
    FarmCreate,
    FieldCreate,
    CropCreate,
    RecommendationRequest,
    IrrigationRequest,
    FertilizationRequest,
    PestDiseaseRequest,
    YieldPredictionRequest,
    EconomicAnalysisRequest,
    HealthResponse,
)

router = APIRouter()


def get_advisor():
    """Dependency to get advisor instance."""
    return AgricultureAdvisor()


def get_farm_service():
    """Dependency to get farm service instance."""
    return FarmDataService()


# Health check
@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check API health status."""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


# Farm Management
@router.post("/farms", tags=["Farm Management"])
async def create_farm(
    farm_data: FarmCreate,
    farm_service: FarmDataService = Depends(get_farm_service)
):
    """Create a new farm."""
    try:
        farm = await farm_service.create_farm(farm_data.model_dump())
        return {"status": "success", "data": farm}
    except Exception as e:
        logger.error(f"Error creating farm: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/farms/{farm_id}", tags=["Farm Management"])
async def get_farm(
    farm_id: int,
    farm_service: FarmDataService = Depends(get_farm_service)
):
    """Get farm by ID."""
    farm = await farm_service.get_farm(farm_id)
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return {"status": "success", "data": farm}


@router.post("/farms/{farm_id}/fields", tags=["Farm Management"])
async def create_field(
    farm_id: int,
    field_data: FieldCreate,
    farm_service: FarmDataService = Depends(get_farm_service)
):
    """Create a new field for a farm."""
    try:
        field = await farm_service.create_field(farm_id, field_data.model_dump())
        return {"status": "success", "data": field}
    except Exception as e:
        logger.error(f"Error creating field: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/fields/{field_id}", tags=["Farm Management"])
async def get_field(
    field_id: int,
    farm_service: FarmDataService = Depends(get_farm_service)
):
    """Get field by ID."""
    field = await farm_service.get_field(field_id)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found")
    return {"status": "success", "data": field}


@router.post("/fields/{field_id}/crops", tags=["Farm Management"])
async def create_crop(
    field_id: int,
    crop_data: CropCreate,
    farm_service: FarmDataService = Depends(get_farm_service)
):
    """Create a new crop for a field."""
    try:
        crop = await farm_service.create_crop(field_id, crop_data.model_dump())
        return {"status": "success", "data": crop}
    except Exception as e:
        logger.error(f"Error creating crop: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Dashboard
@router.get("/fields/{field_id}/dashboard", tags=["Dashboard"])
async def get_field_dashboard(
    field_id: int,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get comprehensive dashboard for a field."""
    try:
        dashboard = await advisor.get_field_dashboard(field_id)
        return {"status": "success", "data": dashboard}
    except Exception as e:
        logger.error(f"Error getting dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Recommendations
@router.post("/recommendations", tags=["Recommendations"])
async def get_all_recommendations(
    request: RecommendationRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get all recommendations for a field."""
    try:
        recommendations = await advisor.get_all_recommendations(
            field_id=request.field_id,
            crop_type=request.crop_type,
            growth_stage=request.growth_stage,
            acreage=request.acreage,
            latitude=request.latitude,
            longitude=request.longitude,
            planting_date=request.planting_date,
            target_yield=request.target_yield
        )
        return {"status": "success", "data": recommendations}
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommendations/irrigation", tags=["Recommendations"])
async def get_irrigation_recommendation(
    request: IrrigationRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get irrigation recommendation for a field."""
    try:
        recommendation = await advisor.get_irrigation_recommendation(
            field_id=request.field_id,
            crop_type=request.crop_type,
            growth_stage=request.growth_stage,
            acreage=request.acreage,
            latitude=request.latitude,
            longitude=request.longitude
        )
        return {"status": "success", "data": recommendation}
    except Exception as e:
        logger.error(f"Error getting irrigation recommendation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommendations/fertilization", tags=["Recommendations"])
async def get_fertilization_recommendation(
    request: FertilizationRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get fertilization recommendation for a field."""
    try:
        recommendation = await advisor.get_fertilization_recommendation(
            field_id=request.field_id,
            crop_type=request.crop_type,
            growth_stage=request.growth_stage,
            target_yield=request.target_yield,
            acreage=request.acreage
        )
        return {"status": "success", "data": recommendation}
    except Exception as e:
        logger.error(f"Error getting fertilization recommendation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommendations/pest-disease", tags=["Recommendations"])
async def get_pest_disease_assessment(
    request: PestDiseaseRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get pest and disease risk assessment."""
    try:
        assessment = await advisor.get_pest_disease_assessment(
            field_id=request.field_id,
            crop_type=request.crop_type,
            growth_stage=request.growth_stage,
            latitude=request.latitude,
            longitude=request.longitude,
            planting_date=request.planting_date
        )
        return {"status": "success", "data": assessment}
    except Exception as e:
        logger.error(f"Error getting pest/disease assessment: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Yield Prediction
@router.post("/yield-prediction", tags=["Analytics"])
async def get_yield_prediction(
    request: YieldPredictionRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get yield prediction for a field."""
    try:
        prediction = await advisor.get_yield_prediction(
            field_id=request.field_id,
            crop_type=request.crop_type,
            growth_stage=request.growth_stage,
            acreage=request.acreage,
            planting_date=request.planting_date,
            target_yield=request.target_yield,
            latitude=request.latitude,
            longitude=request.longitude
        )
        return {"status": "success", "data": prediction}
    except Exception as e:
        logger.error(f"Error getting yield prediction: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Economic Analysis
@router.post("/economic-analysis", tags=["Analytics"])
async def get_economic_analysis(
    request: EconomicAnalysisRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get economic analysis for a field."""
    try:
        analysis = await advisor.get_economic_analysis(
            field_id=request.field_id,
            crop_type=request.crop_type,
            acreage=request.acreage,
            predicted_yield=request.predicted_yield
        )
        return {"status": "success", "data": analysis}
    except Exception as e:
        logger.error(f"Error getting economic analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Weekly Planning
@router.post("/weekly-plan", tags=["Planning"])
async def get_weekly_plan(
    request: RecommendationRequest,
    advisor: AgricultureAdvisor = Depends(get_advisor)
):
    """Get weekly management plan for a field."""
    try:
        plan = await advisor.get_weekly_plan(
            field_id=request.field_id,
            crop_type=request.crop_type,
            growth_stage=request.growth_stage,
            acreage=request.acreage,
            latitude=request.latitude,
            longitude=request.longitude,
            planting_date=request.planting_date,
            target_yield=request.target_yield
        )
        return {"status": "success", "data": plan}
    except Exception as e:
        logger.error(f"Error getting weekly plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))
