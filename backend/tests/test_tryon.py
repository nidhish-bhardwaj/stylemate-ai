"""Tests for Phase 9 Virtual Try-On module (IDM-VTON & Vertex AI)."""

import asyncio
from pathlib import Path
import tempfile
from types import SimpleNamespace
from typing import Any

import httpx

from app.api.deps import get_current_user
from app.api.v1.tryon import get_tryon_service
from app.config import Settings
from app.main import app
from app.models.domain import ClothingCategory
from app.schemas.user import AuthenticatedUser
from app.schemas.wardrobe import WardrobeItemCreate
from app.services.tryon_service import VirtualTryOnService
from app.services.wardrobe_service import WardrobeService
from tests.test_recommendations import _FakeFirestoreDB, _make_test_png


class _TryOnFakeBlob:
    def __init__(self, blobs: dict[str, bytes], path: str) -> None:
        self._blobs = blobs
        self._path = path

    def upload_from_string(self, data: bytes, content_type: str = "") -> None:
        self._blobs[self._path] = data

    def download_as_bytes(self) -> bytes:
        return self._blobs[self._path]

    def generate_signed_url(self, **_kwargs: Any) -> str:
        return f"https://storage.local/signed/{self._path}"


class _TryOnFakeBucket:
    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}

    def exists(self) -> bool:
        return True

    def blob(self, path: str) -> _TryOnFakeBlob:
        return _TryOnFakeBlob(self.blobs, path)


async def _request(method: str, path: str, **kwargs: Any) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def test_tryon_requires_auth() -> None:
    app.dependency_overrides.clear()
    resp = asyncio.run(_request("GET", "/api/v1/tryon/status"))
    assert resp.status_code == 401


def test_tryon_disabled_returns_unavailable_and_never_fakes_output() -> None:
    fake_user = AuthenticatedUser(uid="user_t9", email="t@example.com")
    svc = VirtualTryOnService(
        settings=Settings(enable_virtual_tryon=False, virtual_tryon_provider="idm-vton")
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_tryon_service] = lambda: svc
    try:
        status_resp = asyncio.run(_request("GET", "/api/v1/tryon/status"))
        assert status_resp.status_code == 200
        assert status_resp.json()["available"] is False

        preview_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/tryon/preview",
                files={"person_image": ("me.png", _make_test_png(), "image/png")},
                data={"wardrobe_item_id": "item_1"},
            )
        )
        assert preview_resp.status_code == 503
        assert preview_resp.json()["error"]["code"] == "VIRTUAL_TRYON_UNAVAILABLE"
    finally:
        app.dependency_overrides.clear()


def test_tryon_idm_vton_calls_gradio_and_returns_signed_url() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _TryOnFakeBucket()
    fake_user = AuthenticatedUser(uid="user_idm", email="idm@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)

    png = _make_test_png()
    blazer = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.OUTERWEAR,
            clothing_type="Maroon Blazer",
            main_color="Maroon",
            style="Smart Casual",
        ),
        png,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / "tryon_result.png"
        out_path.write_bytes(png)

        class _FakeGradioClient:
            def __init__(self) -> None:
                self.called_with: dict[str, Any] = {}

            def predict(self, **kwargs: Any) -> tuple[str, str]:
                self.called_with = kwargs
                return (str(out_path), str(out_path))

        fake_gradio = _FakeGradioClient()
        svc = VirtualTryOnService(
            settings=Settings(
                enable_virtual_tryon=True,
                virtual_tryon_provider="idm-vton",
                idm_vton_space="yisol/IDM-VTON",
            ),
            wardrobe_service=wardrobe_svc,
            bucket=fake_bucket,
            gradio_client=fake_gradio,
        )

        app.dependency_overrides[get_current_user] = lambda: fake_user
        app.dependency_overrides[get_tryon_service] = lambda: svc
        try:
            status_resp = asyncio.run(_request("GET", "/api/v1/tryon/status"))
            assert status_resp.status_code == 200
            assert status_resp.json()["available"] is True
            assert status_resp.json()["provider"] == "idm-vton"

            preview_resp = asyncio.run(
                _request(
                    "POST",
                    "/api/v1/tryon/preview",
                    files={"person_image": ("person.png", png, "image/png")},
                    data={
                        "wardrobe_item_id": blazer.id,
                        "garment_description": "Maroon tailored blazer",
                        "auto_crop": "true",
                    },
                )
            )
            assert preview_resp.status_code == 200
            data = preview_resp.json()
            assert data["wardrobe_item_id"] == blazer.id
            assert data["model"] == "yisol/IDM-VTON"
            assert data["preview_image_url"].startswith(
                "https://storage.local/signed/tryon/user_idm/"
            )
            assert fake_gradio.called_with["api_name"] == "/tryon"
            assert fake_gradio.called_with["garment_des"] == "Maroon tailored blazer"
            assert fake_gradio.called_with["is_checked_crop"] is True
        finally:
            app.dependency_overrides.clear()


def test_tryon_vertex_enabled_calls_recontext_and_returns_signed_url() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _TryOnFakeBucket()
    fake_user = AuthenticatedUser(uid="user_t9_ok", email="t9@example.com")
    wardrobe_svc = WardrobeService(db=fake_db, bucket=fake_bucket)

    png = _make_test_png()
    jacket = wardrobe_svc.create_item(
        fake_user.uid,
        WardrobeItemCreate(
            category=ClothingCategory.OUTERWEAR,
            clothing_type="Denim Jacket",
            main_color="Indigo",
        ),
        png,
    )

    class _FakeVertexClient:
        def __init__(self) -> None:
            self.models = self
            self.called_with: dict[str, Any] = {}

        def recontext_image(self, **kwargs: Any) -> Any:
            self.called_with = kwargs
            return SimpleNamespace(
                generated_images=[SimpleNamespace(image=SimpleNamespace(image_bytes=png))]
            )

    fake_vertex = _FakeVertexClient()
    svc = VirtualTryOnService(
        settings=Settings(
            enable_virtual_tryon=True,
            virtual_tryon_provider="vertex-ai",
            google_cloud_project="demo-gcp-project",
            google_cloud_location="us-central1",
        ),
        wardrobe_service=wardrobe_svc,
        bucket=fake_bucket,
        vertex_client=fake_vertex,
    )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_tryon_service] = lambda: svc
    try:
        preview_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/tryon/preview",
                files={"person_image": ("person.png", png, "image/png")},
                data={"wardrobe_item_id": jacket.id},
            )
        )
        assert preview_resp.status_code == 200
        assert preview_resp.json()["model"] == "virtual-try-on-001"
        assert fake_vertex.called_with["model"] == "virtual-try-on-001"
    finally:
        app.dependency_overrides.clear()
