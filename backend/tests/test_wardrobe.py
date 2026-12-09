"""Tests for Phase 3 image validation and digital wardrobe CRUD endpoints."""

import asyncio
from io import BytesIO
import json
from typing import Any

import httpx
from PIL import Image

from app.api.deps import get_current_user
from app.api.v1.wardrobe import get_wardrobe_service
from app.main import app
from app.schemas.user import AuthenticatedUser
from app.services.wardrobe_service import WardrobeService
from app.utils.image_validation import MAX_IMAGE_SIZE_BYTES, validate_clothing_image


def _make_test_png(color: tuple[int, int, int] = (30, 60, 120)) -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", (64, 64), color=color)
    img.save(buf, format="PNG")
    return buf.getvalue()


class _FakeBlob:
    def __init__(self, blobs: dict[str, bytes], path: str) -> None:
        self._blobs = blobs
        self._path = path
        self.deleted = False

    def upload_from_string(self, data: bytes, content_type: str = "") -> None:
        self._blobs[self._path] = data

    def generate_signed_url(self, **_kwargs: Any) -> str:
        return f"https://storage.local/signed/{self._path}"

    def delete(self) -> None:
        self._blobs.pop(self._path, None)
        self.deleted = True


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


class _FakeDocRef:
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

    def document(self, doc_id: str) -> _FakeDocRef:
        return _FakeDocRef(self._store, doc_id)

    def stream(self) -> list[_FakeDocSnapshot]:
        return [_FakeDocSnapshot(doc_id, data) for doc_id, data in self._store.items()]


class _FakeUserDoc:
    def __init__(self, subcollections: dict[str, dict[str, dict[str, Any]]]) -> None:
        self._subcollections = subcollections

    def collection(self, name: str) -> _FakeSubCollection:
        store = self._subcollections.setdefault(name, {})
        return _FakeSubCollection(store)


class _FakeUsersCollection:
    def __init__(self, root: dict[str, dict[str, dict[str, dict[str, Any]]]]) -> None:
        self._root = root

    def document(self, uid: str) -> _FakeUserDoc:
        sub = self._root.setdefault(uid, {})
        return _FakeUserDoc(sub)


class _FakeFirestoreDB:
    def __init__(self) -> None:
        self._root: dict[str, dict[str, dict[str, dict[str, Any]]]] = {}

    def collection(self, _name: str) -> _FakeUsersCollection:
        return _FakeUsersCollection(self._root)


async def _request(method: str, path: str, **kwargs: Any) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def test_image_validation_rejects_non_images_and_oversized_files() -> None:
    valid = validate_clothing_image(_make_test_png())
    assert valid.mime_type == "image/png"
    assert valid.extension == "png"

    try:
        validate_clothing_image(b"not-an-image")
        assert False, "Expected invalid image error"
    except Exception as exc:
        assert getattr(exc, "error_code", None) == "INVALID_IMAGE"

    try:
        validate_clothing_image(b"x" * (MAX_IMAGE_SIZE_BYTES + 1))
        assert False, "Expected oversized image error"
    except Exception as exc:
        assert getattr(exc, "error_code", None) == "IMAGE_TOO_LARGE"


def test_wardrobe_crud_and_filtering() -> None:
    fake_db = _FakeFirestoreDB()
    fake_bucket = _FakeBucket()
    fake_user = AuthenticatedUser(uid="user_w1", email="wardrobe@example.com")

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_wardrobe_service] = lambda: WardrobeService(
        db=fake_db, bucket=fake_bucket
    )

    try:
        png_bytes = _make_test_png()
        meta_shirt = {
            "category": "topwear",
            "clothing_type": "Oxford Shirt",
            "main_color": "White",
            "secondary_colors": ["Light Blue"],
            "pattern": "solid",
            "style": "Smart Casual",
            "occasions": ["office", "college"],
            "seasons": ["all_season"],
            "fabric_weight": "light",
            "brand": "Uniqlo",
            "notes": "Crisp collar",
        }
        create_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/wardrobe",
                files={"image": ("shirt.png", png_bytes, "image/png")},
                data={"metadata": json.dumps(meta_shirt)},
            )
        )
        assert create_resp.status_code == 201
        shirt = create_resp.json()
        assert shirt["clothing_type"] == "Oxford Shirt"
        assert shirt["image_url"].startswith("https://storage.local/signed/wardrobe/user_w1/")
        assert shirt["storage_path"] in fake_bucket.blobs

        meta_jeans = {
            "category": "bottomwear",
            "clothing_type": "Slim Jeans",
            "main_color": "Black",
            "secondary_colors": [],
            "pattern": "solid",
            "style": "Casual",
            "occasions": ["casual_outing", "college"],
            "seasons": ["all_season"],
            "fabric_weight": "medium",
        }
        jeans_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/wardrobe",
                files={"image": ("jeans.png", png_bytes, "image/png")},
                data={"metadata": json.dumps(meta_jeans)},
            )
        )
        assert jeans_resp.status_code == 201

        # List all
        list_all = asyncio.run(_request("GET", "/api/v1/wardrobe"))
        assert list_all.status_code == 200
        assert list_all.json()["total"] == 2
        assert list_all.json()["categories_summary"] == {"topwear": 1, "bottomwear": 1}

        # Filter by category & color
        filtered = asyncio.run(_request("GET", "/api/v1/wardrobe?category=bottomwear&color=black"))
        assert filtered.status_code == 200
        assert filtered.json()["total"] == 1
        assert filtered.json()["items"][0]["clothing_type"] == "Slim Jeans"

        # Update shirt
        patch_resp = asyncio.run(
            _request(
                "PATCH",
                f"/api/v1/wardrobe/{shirt['id']}",
                json={"main_color": "Ivory", "notes": "Updated note"},
            )
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["main_color"] == "Ivory"
        assert patch_resp.json()["notes"] == "Updated note"

        # Delete shirt removes both Firestore doc and Storage blob
        del_resp = asyncio.run(_request("DELETE", f"/api/v1/wardrobe/{shirt['id']}"))
        assert del_resp.status_code == 204
        assert shirt["storage_path"] not in fake_bucket.blobs

        missing_resp = asyncio.run(_request("GET", f"/api/v1/wardrobe/{shirt['id']}"))
        assert missing_resp.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_wardrobe_local_signed_fallback_when_bucket_missing() -> None:
    class _MissingBucket:
        name = "missing-bucket"

        def exists(self) -> bool:
            return False

    fake_db = _FakeFirestoreDB()
    fake_user = AuthenticatedUser(uid="user_local_fb", email="local@example.com")
    svc = WardrobeService(db=fake_db, bucket=_MissingBucket())
    # Force re-check of missing bucket
    svc._bucket_checked = False
    svc._bucket_available = False

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_wardrobe_service] = lambda: svc
    try:
        png = _make_test_png()
        create_resp = asyncio.run(
            _request(
                "POST",
                "/api/v1/wardrobe",
                files={"image": ("blazer.png", png, "image/png")},
                data={
                    "metadata": json.dumps(
                        {
                            "category": "outerwear",
                            "clothing_type": "Maroon Blazer",
                            "main_color": "Maroon",
                        }
                    )
                },
            )
        )
        assert create_resp.status_code == 201
        created = create_resp.json()
        assert created["image_url"].startswith("/api/v1/wardrobe/media?")

        # Valid signed URL serves PNG bytes
        img_resp = asyncio.run(_request("GET", created["image_url"]))
        assert img_resp.status_code == 200
        assert img_resp.headers["content-type"] == "image/png"

        # Tampered signature is rejected with 403
        tampered = created["image_url"][:-4] + "0000"
        bad_img = asyncio.run(_request("GET", tampered))
        assert bad_img.status_code == 403

        # Cleanup deletes local file too
        del_resp = asyncio.run(_request("DELETE", f"/api/v1/wardrobe/{created['id']}"))
        assert del_resp.status_code == 204
    finally:
        app.dependency_overrides.clear()
