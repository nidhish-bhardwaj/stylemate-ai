"""Tests for Phase 8 AI Fashion Advisor conversational grounding and history."""

import asyncio
from types import SimpleNamespace
from typing import Any

import httpx

from app.api.deps import get_current_user
from app.api.v1.advisor import get_advisor_service
from app.config import Settings
from app.main import app
from app.models.domain import ClothingCategory
from app.schemas.advisor import GeminiAdvisorStructuredResponse
from app.schemas.user import AuthenticatedUser
from app.schemas.wardrobe import WardrobeItemCreate
from app.services.advisor_service import AdvisorService
from app.services.gemini_service import GeminiService
from app.services.user_service import UserService
from app.services.wardrobe_service import WardrobeService
from tests.test_recommendations import _FakeBucket, _FakeFirestoreDB, _make_test_png


async def _request(method: str, path: str, json_body: dict[str, Any] | None = None) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, json=json_body)


def test_advisor_requires_auth() -> None:
    app.dependency_overrides.clear()
    resp = asyncio.run(
        _request("POST", "/api/v1/advisor/chat", json_body={"message": "What matches black jeans?"})
    )
    assert resp.status_code == 401


def test_advisor_grounded_chat_history_and_clear() -> None:
    fake_db = _FakeFirestoreDB()
    # Add delete support to _FakeSubDocRef via monkeypatch/subclass if needed; let's check _FakeSubDocRef
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_adv8", email="adv@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)
    png = _make_test_png()

    jeans = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.BOTTOMWEAR,
            clothing_type="Black Slim Jeans",
            main_color="Black",
        ),
        png,
    )
    jacket = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.OUTERWEAR,
            clothing_type="Blue Denim Jacket",
            main_color="Indigo",
        ),
        png,
    )

    class _FakeAdvisorAI:
        def __init__(self) -> None:
            self.models = self

        def generate_content(self, **_kwargs: Any) -> Any:
            return SimpleNamespace(
                parsed=GeminiAdvisorStructuredResponse(
                    reply="Pair your Black Slim Jeans with your Blue Denim Jacket for a sharp layered look.",
                    referenced_item_ids=[jeans.id, jacket.id, "invented_id_404"],
                    follow_up_prompts=[
                        "Which shoes from my closet finish this look?",
                        "How can I dress this up for a party?",
                    ],
                ),
                text=None,
            )

    advisor_svc = AdvisorService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=GeminiService(
            settings=Settings(gemini_api_key="test", gemini_model="gemini-3.5-flash-lite"),
            client=_FakeAdvisorAI(),
        ),
        db=fake_db,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_advisor_service] = lambda: advisor_svc

    try:
        chat_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/advisor/chat",
                json_body={"message": "How can I style my black jeans?"},
            )
        )
        assert chat_resp.status_code == 200
        payload = chat_resp.json()
        assert "Black Slim Jeans" in payload["reply"]
        assert payload["wardrobe_count"] == 2
        # Hallucinated ID stripped; only real items hydrated
        returned_ids = [it["id"] for it in payload["referenced_items"]]
        assert returned_ids == [jeans.id, jacket.id]
        assert len(payload["follow_up_prompts"]) == 2

        hist_resp = asyncio.run(_request("GET", "/api/v1/advisor/history"))
        assert hist_resp.status_code == 200
        history = hist_resp.json()
        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"
        assert len(history[1]["referenced_items"]) == 2

        del_resp = asyncio.run(_request("DELETE", "/api/v1/advisor/history"))
        assert del_resp.status_code == 204
        after_del = asyncio.run(_request("GET", "/api/v1/advisor/history"))
        assert after_del.status_code == 200
        assert after_del.json() == []
    finally:
        app.dependency_overrides.clear()
