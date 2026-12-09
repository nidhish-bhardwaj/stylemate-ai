"""AI outfit recommendation, verification, and saved outfit endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Body, Depends

from app.api.deps import get_current_user
from app.schemas.recommendation import (
    OutfitFavoriteUpdate,
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
    OutfitWeatherInput,
    RecommendedOutfitResponse,
)
from app.schemas.user import AuthenticatedUser
from app.services.recommendation_service import RecommendationService

router = APIRouter(tags=["Recommendations & Outfits"])


def get_recommendation_service() -> RecommendationService:
    """Provide RecommendationService dependency."""
    return RecommendationService()


@router.post(
    "/recommendations",
    response_model=OutfitRecommendationResponse,
    summary="Generate and verify outfit recommendations from user's wardrobe",
)
async def create_recommendations(
    payload: OutfitRecommendationRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecommendationService = Depends(get_recommendation_service),
) -> OutfitRecommendationResponse:
    """Generate, independently verify, and persist outfit recommendations."""
    return service.generate_and_save(current_user, payload)


@router.get(
    "/outfits",
    response_model=List[RecommendedOutfitResponse],
    summary="List saved and recommended outfits",
)
async def list_outfits(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecommendationService = Depends(get_recommendation_service),
) -> List[RecommendedOutfitResponse]:
    """Return all outfits generated for the signed-in user."""
    return service.list_outfits(current_user.uid)


@router.get(
    "/outfits/{outfit_id}",
    response_model=RecommendedOutfitResponse,
    summary="Get outfit details",
)
async def get_outfit(
    outfit_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendedOutfitResponse:
    """Return hydrated details for a specific outfit."""
    return service.get_outfit(current_user.uid, outfit_id)


@router.post(
    "/outfits/{outfit_id}/verify",
    response_model=RecommendedOutfitResponse,
    summary="Re-verify a saved outfit independently",
)
async def verify_outfit(
    outfit_id: str,
    weather: Optional[OutfitWeatherInput] = Body(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendedOutfitResponse:
    """Run deterministic verification checks against current wardrobe, weather, and preferences."""
    return service.verify_saved_outfit(current_user, outfit_id, weather=weather)


@router.patch(
    "/outfits/{outfit_id}/favorite",
    response_model=RecommendedOutfitResponse,
    summary="Favorite or unfavorite an outfit",
)
async def update_outfit_favorite(
    outfit_id: str,
    payload: OutfitFavoriteUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendedOutfitResponse:
    """Toggle favorite status for a saved outfit."""
    return service.toggle_favorite(current_user.uid, outfit_id, payload.is_favorite)


@router.post(
    "/outfits/{outfit_id}/wear",
    response_model=RecommendedOutfitResponse,
    summary="Log wearing an outfit today",
)
async def log_outfit_wear(
    outfit_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendedOutfitResponse:
    """Increment wear count on the outfit and its underlying wardrobe items."""
    return service.log_outfit_wear(current_user.uid, outfit_id)
