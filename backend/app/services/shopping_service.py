"""Optional gap-driven Smart Shopping Assistant service."""

from typing import Optional

from fastapi import status

from app.core.exceptions import StyleMateError
from app.schemas.shopping import SmartShoppingRequest, SmartShoppingResponse
from app.schemas.user import AuthenticatedUser
from app.services.gemini_service import GeminiService
from app.services.recommendation_service import _to_compact_catalog
from app.services.user_service import UserService
from app.services.wardrobe_service import WardrobeService


class ShoppingService:
    """Identifies missing high-leverage wardrobe items grounded in user inventory and budget."""

    def __init__(
        self,
        wardrobe_service: Optional[WardrobeService] = None,
        user_service: Optional[UserService] = None,
        gemini_service: Optional[GeminiService] = None,
    ) -> None:
        self._wardrobe_service = wardrobe_service
        self._user_service = user_service
        self._gemini_service = gemini_service

    @property
    def wardrobe_service(self) -> WardrobeService:
        if self._wardrobe_service is None:
            self._wardrobe_service = WardrobeService()
        return self._wardrobe_service

    @property
    def user_service(self) -> UserService:
        if self._user_service is None:
            self._user_service = UserService()
        return self._user_service

    @property
    def gemini_service(self) -> GeminiService:
        if self._gemini_service is None:
            self._gemini_service = GeminiService()
        return self._gemini_service

    def get_gap_recommendations(
        self,
        auth_user: AuthenticatedUser,
        request: SmartShoppingRequest,
    ) -> SmartShoppingResponse:
        """Analyze the user's actual wardrobe to suggest optional, high-impact missing pieces."""
        wardrobe = self.wardrobe_service.list_items(auth_user.uid)
        if not wardrobe.items:
            raise StyleMateError(
                "Add a few items to your wardrobe first so we can identify real gaps.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="EMPTY_WARDROBE",
            )

        profile = self.user_service.get_or_create_profile(auth_user)
        brands = (
            [b.strip() for b in request.preferred_brands if b.strip()]
            or profile.preferences.preferred_brands
        )
        categories = [c.value for c in request.preferred_categories]

        ai_result = self.gemini_service.analyze_shopping_gaps(
            wardrobe_catalog=_to_compact_catalog(wardrobe.items[:80]),
            category_counts=wardrobe.categories_summary,
            user_preferences=profile.preferences.model_dump(),
            shopping_budget=request.shopping_budget,
            preferred_brands=brands,
            preferred_categories=categories,
        )

        return SmartShoppingResponse(
            wardrobe_summary=ai_result.wardrobe_summary,
            reuse_before_buying_tips=ai_result.reuse_before_buying_tips,
            suggestions=ai_result.suggestions[:4],
            wardrobe_count=len(wardrobe.items),
        )
