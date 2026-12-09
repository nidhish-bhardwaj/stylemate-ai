"""Firestore service for user profiles and fashion preferences."""

from datetime import datetime, timezone
from typing import Any

from app.core.firebase import get_firestore_client
from app.schemas.user import (
    AuthenticatedUser,
    FashionPreferences,
    UserProfileResponse,
    UserProfileUpdate,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_list(items: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in items:
        trimmed = item.strip()
        lowered = trimmed.lower()
        if trimmed and lowered not in seen:
            seen.add(lowered)
            cleaned.append(trimmed)
    return cleaned


def _clean_preferences(prefs: FashionPreferences) -> FashionPreferences:
    return FashionPreferences(
        preferred_styles=_normalize_list(prefs.preferred_styles) or ["Smart Casual"],
        favorite_colors=_normalize_list(prefs.favorite_colors),
        avoid_colors=_normalize_list(prefs.avoid_colors),
        default_city=prefs.default_city.strip(),
        budget_tier=prefs.budget_tier,
        preferred_brands=_normalize_list(prefs.preferred_brands),
        fit_preference=prefs.fit_preference,
        gender_presentation=prefs.gender_presentation.strip(),
    )


class UserService:
    """Handles reading and updating user profile documents in Firestore."""

    def __init__(self, db: Any | None = None) -> None:
        self._db = db

    @property
    def db(self) -> Any:
        if self._db is None:
            self._db = get_firestore_client()
        return self._db

    def _user_doc(self, uid: str) -> Any:
        return self.db.collection("users").document(uid)

    def get_or_create_profile(self, auth_user: AuthenticatedUser) -> UserProfileResponse:
        """Fetch an existing Firestore user profile or create one on first sign-in."""
        doc_ref = self._user_doc(auth_user.uid)
        snapshot = doc_ref.get()

        if snapshot.exists:
            data = snapshot.to_dict() or {}
            prefs = FashionPreferences(**(data.get("preferences") or {}))
            now = _utc_now_iso()
            return UserProfileResponse(
                uid=auth_user.uid,
                email=data.get("email") or auth_user.email or "",
                display_name=data.get("display_name") or auth_user.name or "",
                photo_url=data.get("photo_url") or auth_user.picture or "",
                preferences=prefs,
                created_at=data.get("created_at") or now,
                updated_at=data.get("updated_at") or now,
            )

        now = _utc_now_iso()
        default_prefs = FashionPreferences()
        profile = UserProfileResponse(
            uid=auth_user.uid,
            email=auth_user.email or "",
            display_name=auth_user.name or (auth_user.email.split("@")[0] if auth_user.email else "StyleMate User"),
            photo_url=auth_user.picture or "",
            preferences=default_prefs,
            created_at=now,
            updated_at=now,
        )
        doc_ref.set(profile.model_dump())
        return profile

    def update_profile(
        self,
        auth_user: AuthenticatedUser,
        payload: UserProfileUpdate,
    ) -> UserProfileResponse:
        """Update display name and/or fashion preferences for the authenticated user."""
        current = self.get_or_create_profile(auth_user)
        now = _utc_now_iso()

        updates: dict[str, Any] = {"updated_at": now}
        next_display_name = current.display_name
        next_prefs = current.preferences

        if payload.display_name is not None:
            next_display_name = payload.display_name.strip()
            updates["display_name"] = next_display_name

        if payload.preferences is not None:
            next_prefs = _clean_preferences(payload.preferences)
            updates["preferences"] = next_prefs.model_dump()

        self._user_doc(auth_user.uid).set(updates, merge=True)

        return UserProfileResponse(
            uid=current.uid,
            email=current.email,
            display_name=next_display_name,
            photo_url=current.photo_url,
            preferences=next_prefs,
            created_at=current.created_at,
            updated_at=now,
        )
