"""Tests for Phase 5 AI outfit recommendations and saved outfit endpoints."""

import asyncio
from io import BytesIO
from types import SimpleNamespace
from typing import Any

import httpx
from PIL import Image

from app.api.deps import get_current_user
from app.api.v1.recommendations import get_recommendation_service
from app.config import Settings
from app.main import app
from app.models.domain import ClothingCategory, OccasionType, SeasonType
from app.schemas.recommendation import (
    GeminiOutfitGenerationResult,
    GeminiOutfitItemSchema,
)
from app.schemas.user import AuthenticatedUser
from app.schemas.wardrobe import WardrobeItemCreate
from app.services.gemini_service import GeminiService
from app.services.recommendation_service import RecommendationService
from app.services.user_service import UserService
from app.services.wardrobe_service import WardrobeService


def _make_test_png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (60, 60), color=(20, 30, 40)).save(buf, format="PNG")
    return buf.getvalue()


class _FakeBlob:
    def __init__(self, blobs: dict[str, bytes], path: str) -> None:
        self._blobs = blobs
        self._path = path

    def upload_from_string(self, data: bytes, content_type: str = "") -> None:
        self._blobs[self._path] = data

    def generate_signed_url(self, **_kwargs: Any) -> str:
        return f"https://storage.local/signed/{self._path}"


class _FakeBucket:
    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}

    def blob(self, path: str) -> _FakeBlob:
        return _FakeBlob(self.blobs, path)


class _FakeDocSnapshot:
    def __init__(self, doc_id: str, data: dict[str, Any] | None) -> None:
        self.id = doc_id
        self._data = data

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return dict(self._data) if self._data is not None else None


class _FakeSubDocRef:
    def __init__(self, store: dict[str, dict[str, Any]], doc_id: str) -> None:
        self._store = store
        self._doc_id = doc_id

    def get(self) -> _FakeDocSnapshot:
        return _FakeDocSnapshot(self._doc_id, self._store.get(self._doc_id))

    def set(self, data: dict[str, Any], merge: bool = False) -> None:
        if merge and self._doc_id in self._store:
            self._store[self._doc_id].update(data)
        else:
            self._store[self._doc_id] = dict(data)

    def delete(self) -> None:
        self._store.pop(self._doc_id, None)


class _FakeSubCollection:
    def __init__(self, store: dict[str, dict[str, Any]]) -> None:
        self._store = store

    def document(self, doc_id: str) -> _FakeSubDocRef:
        return _FakeSubDocRef(self._store, doc_id)

    def stream(self) -> list[_FakeDocSnapshot]:
        return [_FakeDocSnapshot(doc_id, data) for doc_id, data in self._store.items()]


class _FakeUserDoc:
    def __init__(self, user_store: dict[str, Any], uid: str) -> None:
        self._user_store = user_store
        self._uid = uid

    def get(self) -> _FakeDocSnapshot:
        return _FakeDocSnapshot(self._uid, self._user_store.get("profile"))

    def set(self, data: dict[str, Any], merge: bool = False) -> None:
        if merge and "profile" in self._user_store:
            self._user_store["profile"].update(data)
        else:
            self._user_store["profile"] = dict(data)

    def collection(self, name: str) -> _FakeSubCollection:
        sub = self._user_store.setdefault("sub", {}).setdefault(name, {})
        return _FakeSubCollection(sub)


class _FakeUsersCollection:
    def __init__(self, root: dict[str, dict[str, Any]]) -> None:
        self._root = root

    def document(self, uid: str) -> _FakeUserDoc:
        user_store = self._root.setdefault(uid, {})
        return _FakeUserDoc(user_store, uid)


class _FakeFirestoreDB:
    def __init__(self) -> None:
        self._root: dict[str, dict[str, Any]] = {}

    def collection(self, _name: str) -> _FakeUsersCollection:
        return _FakeUsersCollection(self._root)


class _FakeGenAIClient:
    def __init__(self, result_factory: Any) -> None:
        self._factory = result_factory
        self.models = self

    def generate_content(self, **_kwargs: Any) -> Any:
        return SimpleNamespace(parsed=self._factory(), text=None)


async def _request(method: str, path: str, json_body: dict[str, Any] | None = None) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, json=json_body)


def test_recommendations_require_auth() -> None:
    app.dependency_overrides.clear()
    resp = asyncio.run(
        _request("POST", "/api/v1/recommendations", json_body={"occasion": "college"})
    )
    assert resp.status_code == 401


def test_recommendations_empty_wardrobe_returns_400() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_empty", email="empty@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)
    rec_svc = RecommendationService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=GeminiService(settings=Settings(gemini_api_key="test")),
        db=fake_db,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_recommendation_service] = lambda: rec_svc
    try:
        resp = asyncio.run(
            _request("POST", "/api/v1/recommendations", json_body={"occasion": "college"})
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "EMPTY_WARDROBE"
    finally:
        app.dependency_overrides.clear()


def test_recommendations_incomplete_slots_returns_actionable_400() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_incomplete", email="inc@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)
    wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.BOTTOMWEAR,
            clothing_type="Pleated Trousers",
            main_color="Cream",
        ),
        _make_test_png(),
    )
    rec_svc = RecommendationService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=GeminiService(settings=Settings(gemini_api_key="test")),
        db=fake_db,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_recommendation_service] = lambda: rec_svc
    try:
        resp = asyncio.run(
            _request("POST", "/api/v1/recommendations", json_body={"occasion": "college"})
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INCOMPLETE_WARDROBE_SLOTS"
        assert "topwear" in resp.json()["error"]["message"].lower()
    finally:
        app.dependency_overrides.clear()


def test_generate_persist_hydrate_and_favorite_outfits() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_r1", email="stylist@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)
    user_svc = UserService(db=fake_db)

    png = _make_test_png()
    shirt = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.TOPWEAR,
            clothing_type="White Oxford Shirt",
            main_color="White",
            occasions=[OccasionType.COLLEGE, OccasionType.PARTY],
            seasons=[SeasonType.ALL_SEASON],
        ),
        png,
    )
    jeans = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.BOTTOMWEAR,
            clothing_type="Black Slim Jeans",
            main_color="Black",
            occasions=[OccasionType.COLLEGE, OccasionType.PARTY],
            seasons=[SeasonType.ALL_SEASON],
        ),
        png,
    )
    shoes = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.FOOTWEAR,
            clothing_type="White Sneakers",
            main_color="White",
            occasions=[OccasionType.COLLEGE, OccasionType.PARTY],
            seasons=[SeasonType.ALL_SEASON],
        ),
        png,
    )

    fake_ai = _FakeGenAIClient(
        lambda: GeminiOutfitGenerationResult(
            occasion="party",
            style="Smart Casual",
            outfits=[
                GeminiOutfitItemSchema(
                    topwear_id=shirt.id,
                    bottomwear_id=jeans.id,
                    footwear_id=shoes.id,
                    accessory_ids=["hallucinated_id_999"],
                    color_combination="Crisp White & Monochrome Black",
                    style_description="Effortless Smart-Casual Party Look",
                    explanation="White shirt and sneakers balance sleek black jeans cleanly.",
                )
            ],
        )
    )
    gemini_svc = GeminiService(
        settings=Settings(gemini_api_key="test", gemini_model="gemini-3.5-flash-lite"),
        client=fake_ai,
    )
    rec_svc = RecommendationService(
        wardrobe_service=wardrobe_svc,
        user_service=user_svc,
        gemini_service=gemini_svc,
        db=fake_db,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_recommendation_service] = lambda: rec_svc

    try:
        gen_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/recommendations",
                json_body={"occasion": "party", "preferred_style": "Smart Casual", "num_outfits": 1},
            )
        )
        assert gen_resp.status_code == 200
        payload = gen_resp.json()
        assert payload["wardrobe_count"] == 3
        assert len(payload["outfits"]) == 1
        outfit = payload["outfits"][0]
        assert outfit["topwear_id"] == shirt.id
        assert outfit["bottomwear_id"] == jeans.id
        assert outfit["footwear_id"] == shoes.id
        # Hallucinated IDs are stripped cleanly
        assert outfit["accessory_ids"] == []
        assert shirt.id in outfit["items"]

        # List outfits & get single outfit
        list_resp = asyncio.run(_request("GET", "/api/v1/outfits"))
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 1

        detail_resp = asyncio.run(_request("GET", f"/api/v1/outfits/{outfit['id']}"))
        assert detail_resp.status_code == 200
        assert detail_resp.json()["id"] == outfit["id"]

        # Toggle favorite
        fav_resp = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/outfits/{outfit['id']}/favorite",
                json_body={"is_favorite": True},
            )
        )
        assert fav_resp.status_code == 200
        assert fav_resp.json()["is_favorite"] is True
    finally:
        app.dependency_overrides.clear()
