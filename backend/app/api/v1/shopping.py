"""Optional Smart Shopping Assistant endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.shopping import SmartShoppingRequest, SmartShoppingResponse
from app.schemas.user import AuthenticatedUser
from app.services.shopping_service import ShoppingService

router = APIRouter(prefix="/shopping", tags=["Smart Shopping"])


def get_shopping_service() -> ShoppingService:
    """Provide ShoppingService dependency."""
    return ShoppingService()


@router.post(
    "/recommendations",
    response_model=SmartShoppingResponse,
    summary="Analyze wardrobe gaps for optional smart shopping picks",
)
async def recommend_shopping_gaps(
    payload: SmartShoppingRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: ShoppingService = Depends(get_shopping_service),
) -> SmartShoppingResponse:
    """Identify useful missing wardrobe items filtered by optional budget, brands, and categories."""
    return service.get_gap_recommendations(current_user, payload)
