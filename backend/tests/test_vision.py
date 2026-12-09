"""Tests for Phase 4 Gemini Vision clothing attribute extraction."""

import asyncio
from io import BytesIO
from types import SimpleNamespace
from typing import Any

import httpx
from PIL import Image

from app.api.deps import get_current_user
from app.api.v1.wardrobe import get_gemini_service
from app.config import Settings
from app.core.exceptions import StyleMateError
from app.main import app
from app.models.domain import ClothingCategory, OccasionType, SeasonType
from app.schemas.user import AuthenticatedUser
from app.schemas.vision import ClothingAnalysisResult
from app.services.gemini_service import GeminiService


def _make_test_png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (80, 80), color=(25, 45, 90)).save(buf, format="PNG")
    return buf.getvalue()


class _FakeModels:
    def __init__(self, response: Any) -> None:
        self._response = response
        self.calls: list[dict[str, Any]] = []

    def generate_content(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        return self._response


class _FakeGenAIClient:
    def __init__(self, response: Any) -> None:
        self.models = _FakeModels(response)


async def _request(method: str, path: str, **kwargs: Any) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def test_analyze_requires_auth() -> None:
    app.dependency_overrides.clear()
    response = asyncio.run(
        _request(
            "POST",
            "/api/v1/wardrobe/analyze",
            files={"image": ("shirt.png", _make_test_png(), "image/png")},
        )
    )
    assert response.status_code == 401


def test_gemini_service_parses_structured_output() -> None:
    expected = ClothingAnalysisResult(
        category=ClothingCategory.TOPWEAR,
        clothing_type="Navy Oxford Shirt",
        main_color="Navy Blue",
        secondary_colors=["White"],
        pattern="solid",
        style="Smart Casual",
        occasions=[OccasionType.OFFICE, OccasionType.COLLEGE],
        seasons=[SeasonType.ALL_SEASON],
        fabric_weight="medium",
        notes="Crisp tailored button-down shirt suitable for layered looks.",
    )
    fake_client = _FakeGenAIClient(SimpleNamespace(parsed=expected, text=None))
    service = GeminiService(
        settings=Settings(gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite"),
        client=fake_client,
    )

    result = service.analyze_clothing_image(_make_test_png())
    assert result.analysis.category == ClothingCategory.TOPWEAR
    assert result.analysis.clothing_type == "Navy Oxford Shirt"
    assert result.model == "gemini-3.5-flash-lite"
    assert result.image_width == 80
    assert len(fake_client.models.calls) == 1


def test_gemini_service_missing_key_raises_503() -> None:
    service = GeminiService(settings=Settings(gemini_api_key=""))
    try:
        service.analyze_clothing_image(_make_test_png())
        assert False, "Expected GEMINI_NOT_CONFIGURED error"
    except StyleMateError as exc:
        assert exc.status_code == 503
        assert exc.error_code == "GEMINI_NOT_CONFIGURED"


def test_analyze_endpoint_rejects_invalid_image_and_returns_analysis() -> None:
    expected = ClothingAnalysisResult(
        category=ClothingCategory.FOOTWEAR,
        clothing_type="White Low-Top Sneakers",
        main_color="White",
        secondary_colors=["Gum"],
        pattern="solid",
        style="Casual",
        occasions=[OccasionType.CASUAL_OUTING, OccasionType.COLLEGE],
        seasons=[SeasonType.ALL_SEASON],
        fabric_weight="medium",
        notes="Clean minimalist sneakers with versatile everyday appeal.",
    )
    fake_client = _FakeGenAIClient(SimpleNamespace(parsed=expected, text=None))
    fake_service = GeminiService(
        settings=Settings(gemini_api_key="test-key", gemini_model="gemini-3.5-flash-lite"),
        client=fake_client,
    )

    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(uid="user_v1")
    app.dependency_overrides[get_gemini_service] = lambda: fake_service

    try:
        bad_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/wardrobe/analyze",
                files={"image": ("bad.txt", b"not-an-image", "text/plain")},
            )
        )
        assert bad_resp.status_code == 400
        assert bad_resp.json()["error"]["code"] == "INVALID_IMAGE"

        ok_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/wardrobe/analyze",
                files={"image": ("shoes.png", _make_test_png(), "image/png")},
            )
        )
        assert ok_resp.status_code == 200
        payload = ok_resp.json()
        assert payload["analysis"]["category"] == "footwear"
        assert payload["analysis"]["clothing_type"] == "White Low-Top Sneakers"
    finally:
        app.dependency_overrides.clear()
