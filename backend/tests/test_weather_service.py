"""Tests for Phase 7 Open-Meteo weather integration and recommendation weather lookup."""

import asyncio
from types import SimpleNamespace
from typing import Any

import httpx

from app.api.deps import get_current_user
from app.api.v1.recommendations import get_recommendation_service
from app.api.v1.weather import get_weather_service, get_weather_user_service
from app.config import Settings
from app.core.exceptions import StyleMateError
from app.main import app
from app.models.domain import ClothingCategory, OccasionType, SeasonType
from app.schemas.recommendation import (
    GeminiOutfitGenerationResult,
    GeminiOutfitItemSchema,
)
from app.schemas.user import AuthenticatedUser, FashionPreferences, UserProfileUpdate
from app.schemas.wardrobe import WardrobeItemCreate
from app.services.gemini_service import GeminiService
from app.services.recommendation_service import RecommendationService
from app.services.user_service import UserService
from app.services.wardrobe_service import WardrobeService
from app.services.weather_service import WeatherService
from tests.test_recommendations import _FakeBucket, _FakeFirestoreDB, _make_test_png


def _mock_open_meteo_client(
    temp_c: float = 21.5,
    weather_code: int = 61,
    precipitation: float = 1.4,
    city_found: bool = True,
) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if "geocoding-api.open-meteo.com" in str(request.url):
            if not city_found:
                return httpx.Response(200, json={"results": []})
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "name": "Bengaluru",
                            "country": "India",
                            "latitude": 12.97,
                            "longitude": 77.59,
                        }
                    ]
                },
            )
        return httpx.Response(
            200,
            json={
                "current": {
                    "temperature_2m": temp_c,
                    "apparent_temperature": temp_c - 0.5,
                    "relative_humidity_2m": 82,
                    "precipitation": precipitation,
                    "rain": precipitation,
                    "weather_code": weather_code,
                    "wind_speed_10m": 12.4,
                }
            },
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


async def _request(method: str, path: str, json_body: dict[str, Any] | None = None) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, json=json_body)


def test_weather_requires_auth() -> None:
    app.dependency_overrides.clear()
    resp = asyncio.run(_request("GET", "/api/v1/weather?city=Bengaluru"))
    assert resp.status_code == 401


def test_weather_service_parses_rainy_forecast_and_handles_missing_city() -> None:
    weather_svc = WeatherService(http_client=_mock_open_meteo_client(temp_c=19.0, weather_code=61))
    report = weather_svc.get_current_weather("Bengaluru")
    assert report.city == "Bengaluru"
    assert report.condition == "Slight Rain"
    assert report.rain_expected is True
    assert "Rain expected" in report.advisory

    not_found_svc = WeatherService(http_client=_mock_open_meteo_client(city_found=False))
    try:
        not_found_svc.get_current_weather("AtlantisXYZ")
        assert False, "Expected CITY_NOT_FOUND"
    except StyleMateError as exc:
        assert exc.status_code == 404
        assert exc.error_code == "CITY_NOT_FOUND"


def test_weather_endpoint_uses_profile_default_city() -> None:
    fake_db = _FakeFirestoreDB()
    fake_user = AuthenticatedUser(uid="user_w7", email="w@example.com")
    user_svc = UserService(db=fake_db)
    user_svc.update_profile(
        fake_user,
        UserProfileUpdate(preferences=FashionPreferences(default_city="Bengaluru")),
    )
    weather_svc = WeatherService(http_client=_mock_open_meteo_client(temp_c=26.0, weather_code=0, precipitation=0.0))

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_weather_service] = lambda: weather_svc
    app.dependency_overrides[get_weather_user_service] = lambda: user_svc

    try:
        resp = asyncio.run(_request("GET", "/api/v1/weather"))
        assert resp.status_code == 200
        data = resp.json()
        assert data["city"] == "Bengaluru"
        assert data["condition"] == "Clear Sky"
        assert data["rain_expected"] is False
    finally:
        app.dependency_overrides.clear()


def test_recommendations_autofetch_city_weather_for_verifier() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_rw7", email="rw@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)
    png = _make_test_png()

    shirt = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(category=ClothingCategory.TOPWEAR, clothing_type="Oxford Shirt", main_color="White"),
        png,
    )
    jeans = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(category=ClothingCategory.BOTTOMWEAR, clothing_type="Navy Chinos", main_color="Navy"),
        png,
    )
    jacket = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.OUTERWEAR,
            clothing_type="Wool Trench",
            main_color="Camel",
            fabric_weight="heavy",
            seasons=[SeasonType.WINTER],
        ),
        png,
    )
    shoes = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(category=ClothingCategory.FOOTWEAR, clothing_type="Leather Boots", main_color="Brown"),
        png,
    )

    class _FakeAI:
        def __init__(self) -> None:
            self.models = self

        def generate_content(self, **_kwargs: Any) -> Any:
            return SimpleNamespace(
                parsed=GeminiOutfitGenerationResult(
                    occasion="office",
                    style="Smart Casual",
                    outfits=[
                        GeminiOutfitItemSchema(
                            topwear_id=shirt.id,
                            bottomwear_id=jeans.id,
                            outerwear_id=None,
                            footwear_id=shoes.id,
                            color_combination="White & Navy",
                            style_description="Commute Look",
                            explanation="Layered office combo.",
                        )
                    ],
                ),
                text=None,
            )

    cold_weather_svc = WeatherService(
        http_client=_mock_open_meteo_client(temp_c=10.0, weather_code=2, precipitation=0.0)
    )
    rec_svc = RecommendationService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=GeminiService(settings=Settings(gemini_api_key="test"), client=_FakeAI()),
        weather_service=cold_weather_svc,
        db=fake_db,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_recommendation_service] = lambda: rec_svc

    try:
        resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/recommendations",
                json_body={"occasion": "office", "city": "Bengaluru", "num_outfits": 1},
            )
        )
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["weather_context"]["temperature_c"] == 10.0
        # Cold weather rule automatically attached the Wool Trench jacket!
        assert payload["outfits"][0]["outerwear_id"] == jacket.id
        assert payload["outfits"][0]["verification_status"] == "corrected"
    finally:
        app.dependency_overrides.clear()
