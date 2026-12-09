"""Health and system status endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.schemas.health import HealthResponse, ServiceReadiness

router = APIRouter(tags=["System"])


@router.get("/health", response_model=HealthResponse, summary="Check API health and readiness")
async def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service health, integration readiness flags, and implemented phase status."""
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        services=ServiceReadiness(
            gemini_configured=settings.gemini_configured,
            firebase_configured=settings.firebase_configured,
            weather_provider="open-meteo",
            virtual_tryon_configured=settings.virtual_tryon_configured,
        ),
        phase_status={
            "phase_1_setup": "implemented",
            "phase_2_auth_profiles": "implemented",
            "phase_3_wardrobe_crud": "implemented",
            "phase_4_gemini_vision": "implemented",
            "phase_5_recommendations": "implemented",
            "phase_6_verification_engine": "implemented",
            "phase_7_weather": "implemented",
            "phase_8_fashion_advisor": "implemented",
            "phase_9_virtual_tryon": "implemented",
            "phase_10_shopping_sustainability": "implemented",
            "phase_11_deploy": "implemented",
        },
    )
