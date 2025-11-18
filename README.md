# Precision Agriculture Advisor

An intelligent decision-support system that integrates multiple data streams to provide actionable insights for farm management. By combining satellite imagery, weather patterns, soil sensor data, and economic factors, the agent delivers optimized recommendations for irrigation, fertilization, and pest control while predicting yields and analyzing return on investment.

## Features

### Data Integration Layer
- **Satellite Imagery Processing**: NDVI, NDWI, LAI calculations from Sentinel-2/Landsat
- **Weather Data Integration**: Real-time conditions and 7-14 day forecasts
- **Soil Monitoring Network**: Multi-depth moisture, nutrients, pH, and temperature
- **Farm Management Data**: Field boundaries, crop tracking, and historical records

### Analytical Engine
- **Irrigation Optimization**: Penman-Monteith ET calculations, soil water balance tracking
- **Nutrient Management**: Variable rate recommendations, environmental risk assessment
- **Pest & Disease Management**: Degree-day models, IPM recommendations
- **Yield Prediction**: ML-based forecasting with confidence intervals
- **Economic Analysis**: ROI calculations, scenario comparison, budget planning

### User Interface
- RESTful API with comprehensive endpoints
- Field dashboards with real-time status
- Priority-ranked recommendations with confidence scores
- Daily, weekly, and seasonal reporting

## Quick Start

### Prerequisites
- Python 3.10+
- pip

### Installation

1. Clone the repository:
```bash
git clone https://github.com/your-repo/Precision-Agriculture-Advisor.git
cd Precision-Agriculture-Advisor
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

5. Run the application:
```bash
python -m src.main
```

The API will be available at `http://localhost:8000`

### API Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API Endpoints

### Farm Management
- `POST /api/v1/farms` - Create a new farm
- `GET /api/v1/farms/{farm_id}` - Get farm details
- `POST /api/v1/farms/{farm_id}/fields` - Create a new field
- `GET /api/v1/fields/{field_id}` - Get field details
- `POST /api/v1/fields/{field_id}/crops` - Create a new crop

### Dashboard
- `GET /api/v1/fields/{field_id}/dashboard` - Get comprehensive field dashboard

### Recommendations
- `POST /api/v1/recommendations` - Get all recommendations
- `POST /api/v1/recommendations/irrigation` - Get irrigation recommendation
- `POST /api/v1/recommendations/fertilization` - Get fertilization recommendation
- `POST /api/v1/recommendations/pest-disease` - Get pest/disease assessment

### Analytics
- `POST /api/v1/yield-prediction` - Get yield prediction
- `POST /api/v1/economic-analysis` - Get economic analysis
- `POST /api/v1/weekly-plan` - Get weekly management plan

## Project Structure

```
Precision-Agriculture-Advisor/
├── config/
│   └── settings.py              # Application configuration
├── src/
│   ├── api/
│   │   ├── routes.py            # API endpoints
│   │   └── schemas.py           # Pydantic models
│   ├── analytics/
│   │   ├── irrigation.py        # Irrigation optimization
│   │   ├── nutrients.py         # Nutrient management
│   │   ├── pest_disease.py      # Pest/disease management
│   │   ├── yield_prediction.py  # Yield forecasting
│   │   └── economics.py         # Economic analysis
│   ├── data_integration/
│   │   ├── satellite_client.py  # Satellite imagery
│   │   ├── weather_client.py    # Weather data
│   │   ├── soil_sensors.py      # Soil sensor data
│   │   └── farm_data.py         # Farm management data
│   ├── models/
│   │   ├── database.py          # Database configuration
│   │   ├── farm.py              # Farm/Field/Crop models
│   │   ├── sensors.py           # Sensor models
│   │   ├── satellite.py         # Satellite data models
│   │   ├── recommendations.py   # Recommendation models
│   │   └── economics.py         # Economic models
│   ├── services/
│   │   ├── recommendation_engine.py  # Core recommendation engine
│   │   └── advisor.py           # Main advisor service
│   ├── utils/
│   │   ├── calculations.py      # Agricultural calculations
│   │   └── reporting.py         # Report generation
│   └── main.py                  # Application entry point
├── tests/
│   └── test_analytics.py        # Test suite
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## Example Usage

### Get Field Dashboard
```python
import httpx

async with httpx.AsyncClient() as client:
    response = await client.get(
        "http://localhost:8000/api/v1/fields/1/dashboard"
    )
    dashboard = response.json()
    print(f"Health Score: {dashboard['data']['field_info']['health_score']}")
    print(f"Alerts: {len(dashboard['data']['alerts'])}")
```

### Request Irrigation Recommendation
```python
import httpx

async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8000/api/v1/recommendations/irrigation",
        json={
            "field_id": 1,
            "crop_type": "corn",
            "growth_stage": "vegetative",
            "acreage": 120,
            "latitude": 42.0308,
            "longitude": -93.6319,
            "irrigation_type": "center_pivot",
            "irrigation_efficiency": 0.85
        }
    )
    recommendation = response.json()
    if recommendation['data']['decision']['irrigate']:
        print(f"Apply {recommendation['data']['decision']['amount_inches']} inches")
```

### Get Yield Prediction
```python
import httpx
from datetime import datetime

async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8000/api/v1/yield-prediction",
        json={
            "field_id": 1,
            "crop_type": "corn",
            "growth_stage": "flowering",
            "acreage": 120,
            "planting_date": "2024-05-01T00:00:00",
            "target_yield": 200,
            "latitude": 42.0308,
            "longitude": -93.6319
        }
    )
    prediction = response.json()
    print(f"Predicted Yield: {prediction['data']['predicted_yield']} bu/acre")
    print(f"Confidence: {prediction['data']['confidence_score']}%")
```

## Configuration

Key environment variables:

```bash
# Database
DATABASE_URL=sqlite+aiosqlite:///./agriculture_advisor.db

# External APIs
SATELLITE_API_KEY=your_sentinel_hub_key
WEATHER_API_KEY=your_openweather_key

# Thresholds
SOIL_MOISTURE_CRITICAL_LOW=0.15
SOIL_MOISTURE_OPTIMAL_LOW=0.25
SOIL_MOISTURE_OPTIMAL_HIGH=0.35
NDVI_STRESS_THRESHOLD=0.3
NDVI_HEALTHY_THRESHOLD=0.6

# Economic Defaults
DEFAULT_WATER_COST_PER_ACRE_INCH=15.0
DEFAULT_FERTILIZER_COST_PER_LB=0.50
```

## Testing

Run the test suite:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=src --cov-report=html
```

## Value Proposition

### Economic Benefits
- 10-15% reduction in input costs through precision application
- 5-10% yield improvement through timely interventions
- Reduced labor through automated monitoring
- Risk mitigation through predictive analytics

### Environmental Benefits
- Reduced chemical runoff and leaching
- Optimized water usage and conservation
- Enhanced soil health management
- Lower carbon footprint

### Operational Benefits
- Simplified decision-making with prioritized recommendations
- Early problem detection
- Comprehensive documentation for compliance
- Knowledge preservation across seasons

## Roadmap

- [ ] Integration with real satellite imagery APIs
- [ ] Machine learning model training on historical data
- [ ] Mobile application for field scouting
- [ ] Equipment telemetry integration
- [ ] Multi-language support
- [ ] Advanced variable rate prescription maps

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

## License

MIT License - see LICENSE file for details.

## Support

For issues and feature requests, please use the GitHub issue tracker.
