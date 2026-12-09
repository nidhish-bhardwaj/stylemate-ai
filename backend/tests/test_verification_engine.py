"""Tests for Phase 6 Independent Outfit Verification Engine."""

import asyncio
from types import SimpleNamespace
from typing import Any

import httpx

from app.api.deps import get_current_user
from app.api.v1.recommendations import get_recommendation_service
from app.config import Settings
from app.main import app
from app.models.domain import ClothingCategory, OccasionType, SeasonType, VerificationStatus
from app.schemas.recommendation import (
    GeminiOutfitGenerationResult,
    GeminiOutfitItemSchema,
    OutfitWeatherInput,
)
from app.schemas.user import AuthenticatedUser, FashionPreferences
from app.schemas.wardrobe import WardrobeItemResponse
from app.services.gemini_service import GeminiService
from app.services.recommendation_service import RecommendationService
from app.services.user_service import UserService
from app.services.verification_engine import VerificationEngine
from app.services.wardrobe_service import WardrobeService
from tests.test_recommendations import _FakeBucket, _FakeFirestoreDB, _make_test_png
from app.schemas.wardrobe import WardrobeItemCreate


def _item(
    item_id: str,
    category: ClothingCategory,
    clothing_type: str,
    main_color: str = "Black",
    occasions: list[OccasionType] | None = None,
    seasons: list[SeasonType] | None = None,
    fabric_weight: str = "medium",
    style: str = "Smart Casual",
) -> WardrobeItemResponse:
    return WardrobeItemResponse(
        id=item_id,
        uid="u1",
        category=category,
        clothing_type=clothing_type,
        main_color=main_color,
        secondary_colors=[],
        pattern="solid",
        style=style,
        occasions=occasions or [OccasionType.OFFICE],
        seasons=seasons or [SeasonType.ALL_SEASON],
        fabric_weight=fabric_weight,  # type: ignore[arg-type]
        image_url="https://example.com/img.png",
        storage_path=f"wardrobe/u1/{item_id}.png",
        created_at="2026-12-09T00:00:00Z",
        updated_at="2026-12-09T00:00:00Z",
    )


def test_verifier_repairs_missing_footwear_and_strips_hallucinated_ids() -> None:
    engine = VerificationEngine()
    wardrobe = {
        "top_1": _item("top_1", ClothingCategory.TOPWEAR, "White Dress Shirt", "White"),
        "bot_1": _item("bot_1", ClothingCategory.BOTTOMWEAR, "Navy Trousers", "Navy"),
        "shoe_1": _item("shoe_1", ClothingCategory.FOOTWEAR, "Brown Oxfords", "Brown"),
    }
    candidate = GeminiOutfitItemSchema(
        topwear_id="top_1",
        bottomwear_id="bot_1",
        footwear_id=None,
        accessory_ids=["fake_watch_99"],
        color_combination="White & Navy",
        style_description="Office Classic",
        explanation="Clean look",
    )
    outcome = engine.verify_outfit(
        candidate=candidate,
        wardrobe_map=wardrobe,
        occasion=OccasionType.OFFICE,
        weather=None,
        preferences=FashionPreferences(),
    )
    assert outcome.report.status == VerificationStatus.CORRECTED
    assert outcome.outfit.footwear_id == "shoe_1"
    assert outcome.outfit.accessory_ids == []
    assert any("Brown Oxfords" in c for c in outcome.report.corrections_applied)


def test_verifier_rejects_formal_occasion_violation_without_replacement() -> None:
    engine = VerificationEngine()
    wardrobe = {
        "top_1": _item("top_1", ClothingCategory.TOPWEAR, "White Dress Shirt", "White", [OccasionType.JOB_INTERVIEW]),
        "bot_1": _item("bot_1", ClothingCategory.BOTTOMWEAR, "Charcoal Trousers", "Charcoal", [OccasionType.JOB_INTERVIEW]),
        "shoe_1": _item("shoe_1", ClothingCategory.FOOTWEAR, "Rubber Flip-Flops", "Black", [OccasionType.CASUAL_OUTING], style="Casual"),
    }
    candidate = GeminiOutfitItemSchema(
        topwear_id="top_1",
        bottomwear_id="bot_1",
        footwear_id="shoe_1",
        color_combination="Neutral",
        style_description="Interview",
        explanation="Test",
    )
    outcome = engine.verify_outfit(
        candidate=candidate,
        wardrobe_map=wardrobe,
        occasion=OccasionType.JOB_INTERVIEW,
        weather=None,
        preferences=FashionPreferences(),
    )
    assert outcome.report.status == VerificationStatus.REJECTED
    assert any("Flip-Flops" in r for r in outcome.report.rejection_reasons)


def test_verifier_enforces_weather_and_avoid_colors() -> None:
    engine = VerificationEngine()
    wardrobe = {
        "top_1": _item("top_1", ClothingCategory.TOPWEAR, "Linen Shirt", "White", fabric_weight="light", seasons=[SeasonType.SUMMER]),
        "bot_1": _item("bot_1", ClothingCategory.BOTTOMWEAR, "Chinos", "Khaki"),
        "out_1": _item("out_1", ClothingCategory.OUTERWEAR, "Wool Blazer", "Navy", fabric_weight="heavy", seasons=[SeasonType.WINTER]),
        "shoe_neon": _item("shoe_neon", ClothingCategory.FOOTWEAR, "Sneakers", "Neon Green"),
        "shoe_safe": _item("shoe_safe", ClothingCategory.FOOTWEAR, "Leather Loafers", "Brown"),
    }
    candidate = GeminiOutfitItemSchema(
        topwear_id="top_1",
        bottomwear_id="bot_1",
        outerwear_id=None,
        footwear_id="shoe_neon",
        color_combination="Test",
        style_description="Cold commute",
        explanation="Test",
    )
    outcome = engine.verify_outfit(
        candidate=candidate,
        wardrobe_map=wardrobe,
        occasion=OccasionType.OFFICE,
        weather=OutfitWeatherInput(temperature_c=10.0, condition="Chilly", rain_expected=False),
        preferences=FashionPreferences(avoid_colors=["Neon Green"]),
    )
    assert outcome.report.status == VerificationStatus.CORRECTED
    assert outcome.outfit.outerwear_id == "out_1"
    assert outcome.outfit.footwear_id == "shoe_safe"


def test_recommendation_service_retries_on_rejection_and_rejects_unfixable() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_v6", email="verify@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)
    png = _make_test_png()

    shirt = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.TOPWEAR,
            clothing_type="Crisp White Shirt",
            main_color="White",
            occasions=[OccasionType.JOB_INTERVIEW],
        ),
        png,
    )
    trousers = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.BOTTOMWEAR,
            clothing_type="Tailored Black Trousers",
            main_color="Black",
            occasions=[OccasionType.JOB_INTERVIEW],
        ),
        png,
    )
    oxfords = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.FOOTWEAR,
            clothing_type="Black Leather Oxfords",
            main_color="Black",
            occasions=[OccasionType.JOB_INTERVIEW],
        ),
        png,
    )

    calls = {"count": 0}

    class _RetryingClient:
        def __init__(self) -> None:
            self.models = self

        def generate_content(self, **_kwargs: Any) -> Any:
            calls["count"] += 1
            if calls["count"] == 1:
                # First response misses core bottomwear AND passes non-existent topwear -> rejected
                return SimpleNamespace(
                    parsed=GeminiOutfitGenerationResult(
                        occasion="job_interview",
                        style="Formal",
                        outfits=[
                            GeminiOutfitItemSchema(
                                topwear_id="nonexistent_top",
                                bottomwear_id=None,
                                footwear_id=oxfords.id,
                                color_combination="Black",
                                style_description="Broken look",
                                explanation="Invalid",
                            )
                        ],
                    ),
                    text=None,
                )
            # Corrective retry returns valid complete look
            return SimpleNamespace(
                parsed=GeminiOutfitGenerationResult(
                    occasion="job_interview",
                    style="Formal",
                    outfits=[
                        GeminiOutfitItemSchema(
                            topwear_id=shirt.id,
                            bottomwear_id=trousers.id,
                            footwear_id=oxfords.id,
                            color_combination="Monochrome",
                            style_description="Executive Interview Look",
                            explanation="Crisp tailored formal wear.",
                        )
                    ],
                ),
                text=None,
            )

    rec_svc = RecommendationService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=GeminiService(
            settings=Settings(gemini_api_key="test", gemini_model="gemini-3.5-flash-lite"),
            client=_RetryingClient(),
        ),
        db=fake_db,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_recommendation_service] = lambda: rec_svc

    async def _post(path: str, body: dict[str, Any] | None = None) -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await client.post(path, json=body)

    try:
        resp = asyncio.run(
            _post("/api/v1/recommendations", {"occasion": "job_interview", "num_outfits": 1})
        )
        assert resp.status_code == 200
        assert calls["count"] == 2
        outfit = resp.json()["outfits"][0]
        assert outfit["verification_status"] == "verified"
        assert outfit["topwear_id"] == shirt.id
        assert outfit["bottomwear_id"] == trousers.id
        assert outfit["footwear_id"] == oxfords.id

        reverify = asyncio.run(
            _post(f"/api/v1/outfits/{outfit['id']}/verify", {"temperature_c": 22.0})
        )
        assert reverify.status_code == 200
        assert reverify.json()["verification_status"] == "verified"
    finally:
        app.dependency_overrides.clear()
