"""Sustainability and wardrobe utilization analytics endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.shopping import SustainabilityAnalyticsResponse
from app.schemas.user import AuthenticatedUser
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Sustainability & Analytics"])


def get_analytics_service() -> AnalyticsService:
    """Provide AnalyticsService dependency."""
    return AnalyticsService()


@router.get(
    "/sustainability",
    response_model=SustainabilityAnalyticsResponse,
    summary="Get wardrobe utilization and sustainability statistics",
)
async def get_sustainability_analytics(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
) -> SustainabilityAnalyticsResponse:
    """Compute wardrobe utilization, wear counts, cost-per-wear, and reuse suggestions."""
    return service.get_sustainability_analytics(current_user.uid)
