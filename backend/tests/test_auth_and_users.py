"""Tests for Phase 2 Firebase token verification and user profile CRUD."""

import asyncio
from typing import Any

import httpx

from app.api.deps import get_current_user
from app.api.v1.users import get_user_service
from app.config import Settings
from app.core.exceptions import StyleMateError
from app.main import app
from app.schemas.user import AuthenticatedUser
from app.services.user_service import UserService


class _FakeSnapshot:
    def __init__(self, data: dict[str, Any] | None) -> None:
        self._data = data

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return dict(self._data) if self._data is not None else None


class _FakeDocumentRef:
    def __init__(self, store: dict[str, dict[str, Any]], doc_id: str) -> None:
        self._store = store
        self._doc_id = doc_id

    def get(self) -> _FakeSnapshot:
        return _FakeSnapshot(self._store.get(self._doc_id))

    def set(self, data: dict[str, Any], merge: bool = False) -> None:
        if merge and self._doc_id in self._store:
            self._store[self._doc_id].update(data)
        else:
            self._store[self._doc_id] = dict(data)


class _FakeCollection:
    def __init__(self, store: dict[str, dict[str, Any]]) -> None:
        self._store = store

    def document(self, doc_id: str) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id)


class _FakeFirestoreDB:
    def __init__(self) -> None:
        self.collections: dict[str, dict[str, dict[str, Any]]] = {}

    def collection(self, name: str) -> _FakeCollection:
        store = self.collections.setdefault(name, {})
        return _FakeCollection(store)


async def _request(
    method: str,
    path: str,
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, headers=headers, json=json_body)


def test_users_me_requires_authentication() -> None:
    app.dependency_overrides.clear()
    response = asyncio.run(_request("GET", "/api/v1/users/me"))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REQUIRED"


def test_get_and_update_user_profile() -> None:
    fake_db = _FakeFirestoreDB()
    fake_user = AuthenticatedUser(
        uid="user_123",
        email="alex@example.com",
        name="Alex Rivera",
        email_verified=True,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_user_service] = lambda: UserService(db=fake_db)

    try:
        # First GET auto-creates profile with sensible defaults
        get_resp = asyncio.run(_request("GET", "/api/v1/users/me"))
        assert get_resp.status_code == 200
        profile = get_resp.json()
        assert profile["uid"] == "user_123"
        assert profile["display_name"] == "Alex Rivera"
        assert profile["preferences"]["preferred_styles"] == ["Smart Casual"]

        # PUT updates display name and fashion preferences
        update_payload = {
            "display_name": "Alex R.",
            "preferences": {
                "preferred_styles": ["Minimalist", "Smart Casual", "minimalist"],
                "favorite_colors": ["Navy", "Cream", "navy"],
                "avoid_colors": ["Neon Green"],
                "default_city": "Bengaluru",
                "budget_tier": "mid_range",
                "preferred_brands": ["Uniqlo", "Zara"],
                "fit_preference": "relaxed",
                "gender_presentation": "Menswear",
            },
        }
        put_resp = asyncio.run(_request("PUT", "/api/v1/users/me", json_body=update_payload))
        assert put_resp.status_code == 200
        updated = put_resp.json()
        assert updated["display_name"] == "Alex R."
        assert updated["preferences"]["preferred_styles"] == ["Minimalist", "Smart Casual"]
        assert updated["preferences"]["favorite_colors"] == ["Navy", "Cream"]
        assert updated["preferences"]["avoid_colors"] == ["Neon Green"]
        assert updated["preferences"]["default_city"] == "Bengaluru"
        assert updated["preferences"]["fit_preference"] == "relaxed"

        # Subsequent GET reflects persisted changes
        second_get = asyncio.run(_request("GET", "/api/v1/users/me"))
        assert second_get.status_code == 200
        assert second_get.json()["display_name"] == "Alex R."
        assert second_get.json()["preferences"]["preferred_brands"] == ["Uniqlo", "Zara"]
    finally:
        app.dependency_overrides.clear()


def test_firebase_configured_accepts_json_env_var() -> None:
    s = Settings(
        firebase_credentials_json='{"type":"service_account"}',
        firebase_storage_bucket="demo-bucket",
    )
    assert s.firebase_configured is True
    assert StyleMateError("bad").status_code == 400
