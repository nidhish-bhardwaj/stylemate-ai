"""Conversational AI Fashion Advisor service grounded in user's wardrobe and Firestore chat history."""

from datetime import datetime, timezone
import logging
from typing import Any, List, Optional
import uuid

from app.core.exceptions import StyleMateError
from app.core.firebase import get_firestore_client
from app.schemas.advisor import (
    AdvisorChatMessage,
    AdvisorChatRequest,
    AdvisorChatResponse,
)
from app.schemas.recommendation import OutfitHydratedItem
from app.schemas.user import AuthenticatedUser
from app.services.gemini_service import GeminiService
from app.services.recommendation_service import _hydrate_item, _to_compact_catalog
from app.services.user_service import UserService
from app.services.wardrobe_service import WardrobeService
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AdvisorService:
    """Provides conversational fashion advice strictly grounded in the user's wardrobe."""

    def __init__(
        self,
        wardrobe_service: Optional[WardrobeService] = None,
        user_service: Optional[UserService] = None,
        gemini_service: Optional[GeminiService] = None,
        weather_service: Optional[WeatherService] = None,
        db: Any | None = None,
    ) -> None:
        self._wardrobe_service = wardrobe_service
        self._user_service = user_service
        self._gemini_service = gemini_service
        self._weather_service = weather_service or WeatherService()
        self._db = db

    @property
    def db(self) -> Any:
        if self._db is None:
            self._db = get_firestore_client()
        return self._db

    @property
    def wardrobe_service(self) -> WardrobeService:
        if self._wardrobe_service is None:
            self._wardrobe_service = WardrobeService(db=self.db)
        return self._wardrobe_service

    @property
    def user_service(self) -> UserService:
        if self._user_service is None:
            self._user_service = UserService(db=self.db)
        return self._user_service

    @property
    def gemini_service(self) -> GeminiService:
        if self._gemini_service is None:
            self._gemini_service = GeminiService()
        return self._gemini_service

    def _messages_collection(self, uid: str) -> Any:
        return self.db.collection("users").document(uid).collection("advisor_messages")

    def chat(
        self,
        auth_user: AuthenticatedUser,
        request: AdvisorChatRequest,
    ) -> AdvisorChatResponse:
        """Respond to a fashion question using the user's actual wardrobe and preferences."""
        wardrobe_resp = self.wardrobe_service.list_items(auth_user.uid)
        wardrobe_map = {item.id: item for item in wardrobe_resp.items}
        profile = self.user_service.get_or_create_profile(auth_user)

        weather_dict: Optional[dict[str, Any]] = None
        target_city = (request.city or profile.preferences.default_city or "").strip()
        if target_city:
            try:
                weather_report = self._weather_service.get_current_weather(target_city)
                weather_dict = weather_report.model_dump()
            except StyleMateError as exc:
                logger.debug("Advisor skipping weather lookup for '%s': %s", target_city, exc.message)

        compact_history = [
            {"role": msg.role, "content": msg.content} for msg in request.history[-10:]
        ]

        ai_resp = self.gemini_service.chat_fashion_advisor(
            message=request.message.strip(),
            history=compact_history,
            wardrobe_catalog=_to_compact_catalog(wardrobe_resp.items[:80]),
            user_preferences=profile.preferences.model_dump(),
            weather_context=weather_dict,
        )

        # Hydrate only valid existing wardrobe items (never invent items)
        referenced_items: List[OutfitHydratedItem] = []
        seen_ids: set[str] = set()
        for item_id in ai_resp.referenced_item_ids:
            if item_id in wardrobe_map and item_id not in seen_ids:
                seen_ids.add(item_id)
                referenced_items.append(_hydrate_item(wardrobe_map[item_id]))

        user_ts = _utc_now_iso()
        assistant_ts = _utc_now_iso()
        col = self._messages_collection(auth_user.uid)

        col.document(f"msg_{uuid.uuid4().hex[:12]}").set(
            {
                "role": "user",
                "content": request.message.strip(),
                "referenced_item_ids": [],
                "follow_up_prompts": [],
                "created_at": user_ts,
            }
        )
        col.document(f"msg_{uuid.uuid4().hex[:12]}").set(
            {
                "role": "assistant",
                "content": ai_resp.reply,
                "referenced_item_ids": [it.id for it in referenced_items],
                "follow_up_prompts": ai_resp.follow_up_prompts[:3],
                "created_at": assistant_ts,
            }
        )

        return AdvisorChatResponse(
            reply=ai_resp.reply,
            referenced_items=referenced_items,
            follow_up_prompts=ai_resp.follow_up_prompts[:3],
            wardrobe_count=len(wardrobe_resp.items),
        )

    def get_history(self, uid: str) -> List[AdvisorChatMessage]:
        """Return saved advisor chat messages ordered chronologically with hydrated items."""
        wardrobe_resp = self.wardrobe_service.list_items(uid)
        wardrobe_map = {item.id: item for item in wardrobe_resp.items}

        docs = self._messages_collection(uid).stream()
        messages: List[AdvisorChatMessage] = []
        for doc in docs:
            data = doc.to_dict() or {}
            hydrated = [
                _hydrate_item(wardrobe_map[iid])
                for iid in (data.get("referenced_item_ids") or [])
                if iid in wardrobe_map
            ]
            messages.append(
                AdvisorChatMessage(
                    role=data.get("role", "user"),
                    content=data.get("content", ""),
                    referenced_items=hydrated,
                    follow_up_prompts=data.get("follow_up_prompts") or [],
                    created_at=data.get("created_at"),
                )
            )
        messages.sort(key=lambda m: m.created_at or "")
        return messages

    def clear_history(self, uid: str) -> None:
        """Delete all saved advisor chat messages for the user."""
        col = self._messages_collection(uid)
        for doc in col.stream():
            col.document(doc.id).delete()
