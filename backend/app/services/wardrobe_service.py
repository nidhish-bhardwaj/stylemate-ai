"""Firestore and Firebase Storage service for digital wardrobe management."""

from collections import Counter
from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Optional
import uuid

from fastapi import status
from google.api_core.exceptions import GoogleAPICallError, NotFound

from app.core.exceptions import StyleMateError
from app.core.firebase import get_firestore_client, get_storage_bucket
from app.models.domain import ClothingCategory, OccasionType, SeasonType
from app.schemas.wardrobe import (
    WardrobeItemCreate,
    WardrobeItemResponse,
    WardrobeItemUpdate,
    WardrobeListResponse,
)
from app.utils.image_validation import validate_clothing_image
from app.utils.signed_media import (
    create_local_signed_url,
    delete_local_media,
    read_local_media,
    save_local_media,
)

logger = logging.getLogger(__name__)
SIGNED_URL_TTL = timedelta(hours=2)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_str_list(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for val in values:
        cleaned = val.strip()
        key = cleaned.lower()
        if cleaned and key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


class WardrobeService:
    """Manages wardrobe clothing items in Firestore and private images in Storage."""

    def __init__(self, db: Any | None = None, bucket: Any | None = None) -> None:
        self._db = db
        self._bucket = bucket
        self._bucket_checked = bucket is not None
        self._bucket_available = bucket is not None

    @property
    def db(self) -> Any:
        if self._db is None:
            self._db = get_firestore_client()
        return self._db

    @property
    def bucket(self) -> Any:
        if self._bucket is None:
            self._bucket = get_storage_bucket()
        return self._bucket

    def _is_firebase_storage_available(self) -> bool:
        if self._bucket_checked:
            return self._bucket_available
        self._bucket_checked = True
        try:
            bucket = self.bucket
            self._bucket_available = bool(bucket.exists())
            if not self._bucket_available:
                logger.warning(
                    "Firebase Storage bucket '%s' does not exist yet; using private local signed-URL storage fallback.",
                    getattr(bucket, "name", "unknown"),
                )
        except Exception as exc:
            logger.warning("Firebase Storage availability check failed (%s); using local fallback.", exc)
            self._bucket_available = False
        return self._bucket_available

    def _collection(self, uid: str) -> Any:
        return self.db.collection("users").document(uid).collection("wardrobe")

    def _generate_signed_url(self, storage_path: str, storage_backend: str = "firebase") -> str:
        if not storage_path:
            return ""
        if storage_backend == "local":
            return create_local_signed_url(storage_path, ttl_seconds=int(SIGNED_URL_TTL.total_seconds()))
        blob = self.bucket.blob(storage_path)
        return blob.generate_signed_url(
            version="v4",
            expiration=SIGNED_URL_TTL,
            method="GET",
        )

    def _to_response(self, doc_id: str, uid: str, data: dict[str, Any]) -> WardrobeItemResponse:
        storage_path = data.get("storage_path", "")
        storage_backend = data.get("storage_backend", "firebase")
        image_url = self._generate_signed_url(storage_path, storage_backend=storage_backend) if storage_path else ""
        return WardrobeItemResponse(
            id=doc_id,
            uid=uid,
            category=data["category"],
            clothing_type=data["clothing_type"],
            main_color=data["main_color"],
            secondary_colors=data.get("secondary_colors") or [],
            pattern=data.get("pattern") or "solid",
            style=data.get("style") or "Casual",
            occasions=data.get("occasions") or [OccasionType.CASUAL_OUTING.value],
            seasons=data.get("seasons") or [SeasonType.ALL_SEASON.value],
            fabric_weight=data.get("fabric_weight") or "medium",
            brand=data.get("brand") or "",
            purchase_price=data.get("purchase_price"),
            notes=data.get("notes") or "",
            image_url=image_url,
            storage_path=storage_path,
            wear_count=int(data.get("wear_count", 0)),
            last_worn_at=data.get("last_worn_at"),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def create_item(
        self,
        uid: str,
        payload: WardrobeItemCreate,
        image_bytes: bytes,
    ) -> WardrobeItemResponse:
        """Validate and upload a clothing image privately, then store item metadata in Firestore."""
        validated = validate_clothing_image(image_bytes)
        item_id = f"item_{uuid.uuid4().hex[:12]}"
        storage_path = f"wardrobe/{uid}/{item_id}.{validated.extension}"

        storage_backend = "firebase"
        if self._is_firebase_storage_available():
            try:
                blob = self.bucket.blob(storage_path)
                blob.upload_from_string(validated.data, content_type=validated.mime_type)
            except (NotFound, GoogleAPICallError) as exc:
                logger.warning("Firebase Storage upload failed (%s); falling back to private local storage.", exc)
                storage_backend = "local"
                save_local_media(storage_path, validated.data)
        else:
            storage_backend = "local"
            save_local_media(storage_path, validated.data)

        now = _utc_now_iso()
        record = {
            "uid": uid,
            "category": payload.category.value,
            "clothing_type": payload.clothing_type.strip(),
            "main_color": payload.main_color.strip(),
            "secondary_colors": _normalize_str_list(payload.secondary_colors),
            "pattern": payload.pattern.strip(),
            "style": payload.style.strip(),
            "occasions": [o.value for o in payload.occasions] or [OccasionType.CASUAL_OUTING.value],
            "seasons": [s.value for s in payload.seasons] or [SeasonType.ALL_SEASON.value],
            "fabric_weight": payload.fabric_weight,
            "brand": payload.brand.strip(),
            "purchase_price": payload.purchase_price,
            "notes": payload.notes.strip(),
            "storage_path": storage_path,
            "storage_backend": storage_backend,
            "image_mime_type": validated.mime_type,
            "image_width": validated.width,
            "image_height": validated.height,
            "wear_count": 0,
            "last_worn_at": None,
            "created_at": now,
            "updated_at": now,
        }
        self._collection(uid).document(item_id).set(record)
        return self._to_response(item_id, uid, record)

    def list_items(
        self,
        uid: str,
        category: Optional[ClothingCategory] = None,
        color: Optional[str] = None,
        season: Optional[SeasonType] = None,
        occasion: Optional[OccasionType] = None,
        search: Optional[str] = None,
    ) -> WardrobeListResponse:
        """Return all wardrobe items for a user with optional deterministic filtering."""
        docs = self._collection(uid).stream()
        all_items: list[WardrobeItemResponse] = []
        for doc in docs:
            data = doc.to_dict() or {}
            all_items.append(self._to_response(doc.id, uid, data))

        all_items.sort(key=lambda item: item.created_at, reverse=True)
        categories_summary = dict(Counter(item.category.value for item in all_items))

        filtered = all_items
        if category is not None:
            filtered = [item for item in filtered if item.category == category]
        if color:
            target = color.strip().lower()
            filtered = [
                item
                for item in filtered
                if target in item.main_color.lower()
                or any(target in sec.lower() for sec in item.secondary_colors)
            ]
        if season is not None:
            filtered = [
                item
                for item in filtered
                if season in item.seasons or SeasonType.ALL_SEASON in item.seasons
            ]
        if occasion is not None:
            filtered = [item for item in filtered if occasion in item.occasions]
        if search:
            q = search.strip().lower()
            filtered = [
                item
                for item in filtered
                if q in item.clothing_type.lower()
                or q in item.main_color.lower()
                or q in item.style.lower()
                or q in item.pattern.lower()
                or q in item.brand.lower()
                or q in item.notes.lower()
            ]

        return WardrobeListResponse(
            items=filtered,
            total=len(filtered),
            categories_summary=categories_summary,
        )

    def get_item(self, uid: str, item_id: str) -> WardrobeItemResponse:
        """Retrieve a single wardrobe item belonging to the authenticated user."""
        snapshot = self._collection(uid).document(item_id).get()
        if not snapshot.exists:
            raise StyleMateError(
                "Wardrobe item not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="WARDROBE_ITEM_NOT_FOUND",
            )
        return self._to_response(snapshot.id, uid, snapshot.to_dict() or {})

    def get_item_image_bytes(self, uid: str, item_id: str) -> bytes:
        """Load raw image bytes for a user's wardrobe item from its active storage backend."""
        snapshot = self._collection(uid).document(item_id).get()
        if not snapshot.exists:
            raise StyleMateError(
                "Wardrobe item not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="WARDROBE_ITEM_NOT_FOUND",
            )
        data = snapshot.to_dict() or {}
        storage_path = data.get("storage_path", "")
        if not storage_path:
            raise StyleMateError(
                "Wardrobe item does not have an associated image.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="MEDIA_NOT_FOUND",
            )
        if data.get("storage_backend", "firebase") == "local":
            return read_local_media(storage_path)
        return self.bucket.blob(storage_path).download_as_bytes()

    def update_item(
        self,
        uid: str,
        item_id: str,
        payload: WardrobeItemUpdate,
    ) -> WardrobeItemResponse:
        """Update clothing metadata fields for an existing wardrobe item."""
        doc_ref = self._collection(uid).document(item_id)
        snapshot = doc_ref.get()
        if not snapshot.exists:
            raise StyleMateError(
                "Wardrobe item not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="WARDROBE_ITEM_NOT_FOUND",
            )

        existing = snapshot.to_dict() or {}
        updates: dict[str, Any] = {"updated_at": _utc_now_iso()}

        raw_updates = payload.model_dump(exclude_unset=True)
        for field, value in raw_updates.items():
            if field == "category" and value is not None:
                updates[field] = value.value
            elif field == "occasions" and value is not None:
                updates[field] = [o.value for o in value]
            elif field == "seasons" and value is not None:
                updates[field] = [s.value for s in value]
            elif field == "secondary_colors" and value is not None:
                updates[field] = _normalize_str_list(value)
            elif isinstance(value, str):
                updates[field] = value.strip()
            else:
                updates[field] = value

        doc_ref.set(updates, merge=True)
        merged = {**existing, **updates}
        return self._to_response(item_id, uid, merged)

    def log_wear(self, uid: str, item_id: str) -> WardrobeItemResponse:
        """Increment wear_count and update last_worn_at for a wardrobe item."""
        doc_ref = self._collection(uid).document(item_id)
        snapshot = doc_ref.get()
        if not snapshot.exists:
            raise StyleMateError(
                "Wardrobe item not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="WARDROBE_ITEM_NOT_FOUND",
            )

        existing = snapshot.to_dict() or {}
        now = _utc_now_iso()
        next_count = int(existing.get("wear_count", 0)) + 1
        updates = {
            "wear_count": next_count,
            "last_worn_at": now,
            "updated_at": now,
        }
        doc_ref.set(updates, merge=True)
        return self._to_response(item_id, uid, {**existing, **updates})

    def delete_item(self, uid: str, item_id: str) -> None:
        """Delete a wardrobe item from Firestore and remove its Storage image."""
        doc_ref = self._collection(uid).document(item_id)
        snapshot = doc_ref.get()
        if not snapshot.exists:
            raise StyleMateError(
                "Wardrobe item not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="WARDROBE_ITEM_NOT_FOUND",
            )

        data = snapshot.to_dict() or {}
        storage_path = data.get("storage_path", "")
        storage_backend = data.get("storage_backend", "firebase")
        if storage_path:
            try:
                if storage_backend == "local":
                    delete_local_media(storage_path)
                else:
                    blob = self.bucket.blob(storage_path)
                    blob.delete()
            except Exception as exc:
                logger.warning("Could not delete Storage blob %s: %s", storage_path, exc)

        doc_ref.delete()
