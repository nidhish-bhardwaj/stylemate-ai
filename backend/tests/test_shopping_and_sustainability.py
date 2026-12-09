"""Tests for Phase 10 sustainability utilization analytics, wear logging, and smart shopping."""

import asyncio
from types import SimpleNamespace
from typing import Any

import httpx

from app.api.deps import get_current_user
from app.api.v1.analytics import get_analytics_service
from app.api.v1.recommendations import get_recommendation_service
from app.api.v1.shopping import get_shopping_service
from app.api.v1.wardrobe import get_wardrobe_service
from app.config import Settings
from app.main import app
from app.models.domain import ClothingCategory
from app.schemas.recommendation import (
    GeminiOutfitGenerationResult,
    GeminiOutfitItemSchema,
)
from app.schemas.shopping import (
    GeminiShoppingAnalysisResult,
    ShoppingGapSuggestion,
)
from app.schemas.user import AuthenticatedUser
from app.schemas.wardrobe import WardrobeItemCreate
from app.services.analytics_service import AnalyticsService
from app.services.gemini_service import GeminiService
from app.services.recommendation_service import RecommendationService
from app.services.shopping_service import ShoppingService
from app.services.user_service import UserService
from app.services.wardrobe_service import WardrobeService
from tests.test_recommendations import _FakeBucket, _FakeFirestoreDB, _make_test_png


async def _request(method: str, path: str, json_body: dict[str, Any] | None = None) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, json=json_body)


def test_sustainability_and_shopping_require_auth() -> None:
    app.dependency_overrides.clear()
    assert asyncio.run(_request("GET", "/api/v1/analytics/sustainability")).status_code == 401
    assert (
        asyncio.run(
            _request("POST", "/api/v1/shopping/recommendations", json_body={})
        ).status_code
        == 401
    )


def test_wear_logging_sustainability_analytics_and_smart_shopping() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_s10", email="s10@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)
    analytics_svc = AnalyticsService(wardrobe_service=wardrobe_svc)
    png = _make_test_png()

    shirt = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.TOPWEAR,
            clothing_type="White Linen Shirt",
            main_color="White",
            purchase_price=40.0,
        ),
        png,
    )
    jeans = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.BOTTOMWEAR,
            clothing_type="Charcoal Chinos",
            main_color="Charcoal",
            purchase_price=60.0,
        ),
        png,
    )

    class _FakeMultiAI:
        def __init__(self) -> None:
            self.models = self

        def generate_content(self, **kwargs: Any) -> Any:
            schema = kwargs["config"].response_schema
            if schema is GeminiOutfitGenerationResult:
                return SimpleNamespace(
                    parsed=GeminiOutfitGenerationResult(
                        occasion="casual_outing",
                        style="Smart Casual",
                        outfits=[
                            GeminiOutfitItemSchema(
                                topwear_id=shirt.id,
                                bottomwear_id=jeans.id,
                                color_combination="White & Charcoal",
                                style_description="Clean Casual",
                                explanation="Balanced neutral tones.",
                            )
                        ],
                    ),
                    text=None,
                )
            return SimpleNamespace(
                parsed=GeminiShoppingAnalysisResult(
                    wardrobe_summary="You have neutral tops and bottoms but lack versatile footwear.",
                    reuse_before_buying_tips=[
                        "Pair your White Linen Shirt with Charcoal Chinos for daytime outings."
                    ],
                    suggestions=[
                        ShoppingGapSuggestion(
                            recommended_item="White Leather Sneakers",
                            category=ClothingCategory.FOOTWEAR,
                            priority="high",
                            gap_reason="No footwear is currently cataloged in your wardrobe.",
                            pairing_potential="Pairs effortlessly with both your linen shirt and chinos.",
                            estimated_price_range="$60 - $110",
                            suggested_brands=["Veja", "Adidas"],
                        )
                    ],
                ),
                text=None,
            )

    gemini_svc = GeminiService(
        settings=Settings(gemini_api_key="test", gemini_model="gemini-3.5-flash-lite"),
        client=_FakeMultiAI(),
    )
    rec_svc = RecommendationService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=gemini_svc,
        db=fake_db,
    )
    shopping_svc = ShoppingService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=gemini_svc,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_wardrobe_service] = lambda: wardrobe_svc
    app.dependency_overrides[get_recommendation_service] = lambda: rec_svc
    app.dependency_overrides[get_analytics_service] = lambda: analytics_svc
    app.dependency_overrides[get_shopping_service] = lambda: shopping_svc

    try:
        # Initially 0% utilization
        init_stats = asyncio.run(_request("GET", "/api/v1/analytics/sustainability"))
        assert init_stats.status_code == 200
        assert init_stats.json()["utilization_rate_pct"] == 0.0
        assert init_stats.json()["unworn_items_count"] == 2
        assert init_stats.json()["estimated_wardrobe_value"] == 100.0

        # Log direct wear on shirt
        wear_item = asyncio.run(_request("POST", f"/api/v1/wardrobe/{shirt.id}/wear"))
        assert wear_item.status_code == 200
        assert wear_item.json()["wear_count"] == 1

        # Generate outfit and log outfit wear -> increments both outfit & items
        gen = asyncio.run(
            _request(
                "POST",
                "/api/v1/recommendations",
                json_body={"occasion": "casual_outing", "num_outfits": 1},
            )
        )
        assert gen.status_code == 200
        outfit_id = gen.json()["outfits"][0]["id"]

        wear_outfit = asyncio.run(_request("POST", f"/api/v1/outfits/{outfit_id}/wear"))
        assert wear_outfit.status_code == 200
        assert wear_outfit.json()["wear_count"] == 1

        # Now utilization is 100%, total wears logged = 3 (shirt 2 + jeans 1)
        stats_after = asyncio.run(_request("GET", "/api/v1/analytics/sustainability"))
        assert stats_after.status_code == 200
        stats_data = stats_after.json()
        assert stats_data["utilization_rate_pct"] == 100.0
        assert stats_data["total_wears_logged"] == 3
        assert stats_data["most_worn_items"][0]["id"] == shirt.id
        assert stats_data["most_worn_items"][0]["cost_per_wear"] == 20.0

        # Smart shopping gap recommendation
        shop_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/shopping/recommendations",
                json_body={
                    "shopping_budget": 120.0,
                    "preferred_brands": ["Veja"],
                    "preferred_categories": ["footwear"],
                },
            )
        )
        assert shop_resp.status_code == 200
        shop_data = shop_resp.json()
        assert shop_data["wardrobe_count"] == 2
        assert shop_data["suggestions"][0]["recommended_item"] == "White Leather Sneakers"
        assert "optional" in shop_data["optional_notice"].lower()
    finally:
        app.dependency_overrides.clear()
