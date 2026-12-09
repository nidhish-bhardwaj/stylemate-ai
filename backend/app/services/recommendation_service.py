"""Outfit recommendation orchestration, independent verification, and Firestore persistence."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
import uuid

from fastapi import status

from app.core.exceptions import StyleMateError
from app.core.firebase import get_firestore_client
from app.models.domain import OccasionType, VerificationStatus
from app.schemas.recommendation import (
    GeminiOutfitItemSchema,
    OutfitHydratedItem,
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
    OutfitWeatherInput,
    RecommendedOutfitResponse,
    VerificationReport,
)
from app.schemas.user import AuthenticatedUser
from app.schemas.wardrobe import WardrobeItemResponse
from app.schemas.weather import WeatherReport
from app.services.gemini_service import GeminiService
from app.services.user_service import UserService
from app.services.verification_engine import VerificationEngine, VerifiedOutfitOutcome
from app.services.wardrobe_service import WardrobeService
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_compact_catalog(items: List[WardrobeItemResponse]) -> List[dict[str, Any]]:
    return [
        {
            "id": item.id,
            "category": item.category.value,
            "clothing_type": item.clothing_type,
            "main_color": item.main_color,
            "secondary_colors": item.secondary_colors,
            "pattern": item.pattern,
            "style": item.style,
            "occasions": [o.value for o in item.occasions],
            "seasons": [s.value for s in item.seasons],
            "fabric_weight": item.fabric_weight,
            "wear_count": item.wear_count,
        }
        for item in items
    ]


def _hydrate_item(item: WardrobeItemResponse) -> OutfitHydratedItem:
    return OutfitHydratedItem(
        id=item.id,
        category=item.category,
        clothing_type=item.clothing_type,
        main_color=item.main_color,
        style=item.style,
        image_url=item.image_url,
    )


class RecommendationService:
    """Generates AI outfit recommendations strictly from a user's real wardrobe and verifies every look."""

    def __init__(
        self,
        wardrobe_service: Optional[WardrobeService] = None,
        user_service: Optional[UserService] = None,
        gemini_service: Optional[GeminiService] = None,
        verification_engine: Optional[VerificationEngine] = None,
        weather_service: Optional[WeatherService] = None,
        db: Any | None = None,
    ) -> None:
        self._wardrobe_service = wardrobe_service
        self._user_service = user_service
        self._gemini_service = gemini_service
        self._verification_engine = verification_engine or VerificationEngine()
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

    def _outfits_collection(self, uid: str) -> Any:
        return self.db.collection("users").document(uid).collection("outfits")

    def _resolve_outfit(
        self,
        outfit_id: str,
        raw_outfit: dict[str, Any],
        wardrobe_map: Dict[str, WardrobeItemResponse],
    ) -> RecommendedOutfitResponse:
        candidate_ids = [
            raw_outfit.get("topwear_id"),
            raw_outfit.get("bottomwear_id"),
            raw_outfit.get("one_piece_id"),
            raw_outfit.get("outerwear_id"),
            raw_outfit.get("footwear_id"),
            *(raw_outfit.get("accessory_ids") or []),
        ]

        hydrated: Dict[str, OutfitHydratedItem] = {}
        for item_id in candidate_ids:
            if item_id and item_id in wardrobe_map and item_id not in hydrated:
                hydrated[item_id] = _hydrate_item(wardrobe_map[item_id])

        def _valid_id(val: Optional[str]) -> Optional[str]:
            return val if val and val in wardrobe_map else None

        valid_accessories = [
            aid for aid in (raw_outfit.get("accessory_ids") or []) if aid in wardrobe_map
        ]

        raw_report = raw_outfit.get("verification_report")
        report = VerificationReport.model_validate(raw_report) if raw_report else None

        return RecommendedOutfitResponse(
            id=outfit_id,
            occasion=raw_outfit["occasion"],
            style=raw_outfit["style"],
            topwear_id=_valid_id(raw_outfit.get("topwear_id")),
            bottomwear_id=_valid_id(raw_outfit.get("bottomwear_id")),
            one_piece_id=_valid_id(raw_outfit.get("one_piece_id")),
            outerwear_id=_valid_id(raw_outfit.get("outerwear_id")),
            footwear_id=_valid_id(raw_outfit.get("footwear_id")),
            accessory_ids=valid_accessories,
            items=hydrated,
            color_combination=raw_outfit.get("color_combination", ""),
            style_description=raw_outfit.get("style_description", ""),
            explanation=raw_outfit.get("explanation", ""),
            verification_status=VerificationStatus(
                raw_outfit.get("verification_status", VerificationStatus.PENDING.value)
            ),
            verification_report=report,
            is_favorite=bool(raw_outfit.get("is_favorite", False)),
            wear_count=int(raw_outfit.get("wear_count", 0)),
            created_at=raw_outfit["created_at"],
        )

    def _verify_batch(
        self,
        candidates: List[GeminiOutfitItemSchema],
        wardrobe_map: Dict[str, WardrobeItemResponse],
        occasion: OccasionType,
        weather: Optional[OutfitWeatherInput],
        preferences: Any,
    ) -> tuple[List[VerifiedOutfitOutcome], List[str]]:
        accepted: List[VerifiedOutfitOutcome] = []
        rejection_notes: List[str] = []

        for candidate in candidates:
            outcome = self._verification_engine.verify_outfit(
                candidate=candidate,
                wardrobe_map=wardrobe_map,
                occasion=occasion,
                weather=weather,
                preferences=preferences,
            )
            if outcome.report.status == VerificationStatus.REJECTED:
                rejection_notes.extend(outcome.report.rejection_reasons)
            else:
                accepted.append(outcome)

        return accepted, rejection_notes

    def generate_and_save(
        self,
        auth_user: AuthenticatedUser,
        request: OutfitRecommendationRequest,
    ) -> OutfitRecommendationResponse:
        """Generate outfits from the user's wardrobe, verify deterministically, and persist valid looks."""
        wardrobe_resp = self.wardrobe_service.list_items(auth_user.uid)
        if not wardrobe_resp.items:
            raise StyleMateError(
                "Your wardrobe is empty. Add clothing items before generating outfit recommendations.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="EMPTY_WARDROBE",
            )

        counts = wardrobe_resp.categories_summary
        has_top_bottom = counts.get("topwear", 0) > 0 and counts.get("bottomwear", 0) > 0
        has_one_piece = counts.get("one_piece", 0) > 0
        if not (has_top_bottom or has_one_piece):
            missing_parts: List[str] = []
            if counts.get("topwear", 0) == 0:
                missing_parts.append("topwear (e.g., shirt or t-shirt)")
            if counts.get("bottomwear", 0) == 0:
                missing_parts.append("bottomwear (e.g., jeans or trousers)")
            summary_str = ", ".join(f"{v} {k}" for k, v in counts.items())
            raise StyleMateError(
                f"Cannot build a complete outfit yet—your wardrobe has {summary_str}, "
                f"and needs {' and '.join(missing_parts)} (or a one_piece item like a suit/dress). "
                "Add a missing piece or edit an existing item's category in My Wardrobe.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INCOMPLETE_WARDROBE_SLOTS",
            )

        wardrobe_map = {item.id: item for item in wardrobe_resp.items}
        for selected_id in request.selected_item_ids:
            if selected_id not in wardrobe_map:
                raise StyleMateError(
                    f"Selected item '{selected_id}' was not found in your wardrobe.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    error_code="INVALID_SELECTED_ITEM",
                )

        profile = self.user_service.get_or_create_profile(auth_user)
        effective_style = (
            request.preferred_style.strip()
            if request.preferred_style and request.preferred_style.strip()
            else (
                profile.preferences.preferred_styles[0]
                if profile.preferences.preferred_styles
                else "Smart Casual"
            )
        )

        effective_weather: Optional[OutfitWeatherInput] = request.weather
        weather_report: Optional[WeatherReport] = None
        if effective_weather is None:
            target_city = (request.city or profile.preferences.default_city or "").strip()
            if target_city:
                try:
                    weather_report = self._weather_service.get_current_weather(target_city)
                    effective_weather = self._weather_service.to_outfit_weather_input(
                        weather_report
                    )
                except StyleMateError as exc:
                    if request.city and request.city.strip():
                        raise
                    logger.warning(
                        "Skipping default_city weather lookup for '%s': %s",
                        target_city,
                        exc.message,
                    )

        prioritized = sorted(
            wardrobe_resp.items,
            key=lambda item: (
                item.id in request.selected_item_ids,
                request.occasion in item.occasions,
            ),
            reverse=True,
        )[:60]
        compact_catalog = _to_compact_catalog(prioritized)
        normalized_request = request.model_copy(
            update={"preferred_style": effective_style, "weather": effective_weather}
        )

        ai_result = self.gemini_service.generate_outfits(
            wardrobe_catalog=compact_catalog,
            user_preferences=profile.preferences.model_dump(),
            request=normalized_request,
        )

        accepted, rejection_notes = self._verify_batch(
            candidates=ai_result.outfits[: request.num_outfits],
            wardrobe_map=wardrobe_map,
            occasion=request.occasion,
            weather=effective_weather,
            preferences=profile.preferences,
        )

        # Single corrective retry if any outfits were rejected
        if rejection_notes and len(accepted) < min(request.num_outfits, len(ai_result.outfits)):
            retry_result = self.gemini_service.generate_outfits(
                wardrobe_catalog=compact_catalog,
                user_preferences=profile.preferences.model_dump(),
                request=normalized_request,
                corrective_feedback=rejection_notes,
            )
            retry_accepted, retry_rejections = self._verify_batch(
                candidates=retry_result.outfits[: request.num_outfits],
                wardrobe_map=wardrobe_map,
                occasion=request.occasion,
                weather=effective_weather,
                preferences=profile.preferences,
            )
            if retry_accepted:
                accepted = retry_accepted
                rejection_notes = retry_rejections
                ai_result = retry_result

        if not accepted:
            unique_reasons = list(dict.fromkeys(rejection_notes))
            raise StyleMateError(
                "No outfits passed independent verification: "
                + "; ".join(unique_reasons or ["Incompatible wardrobe combination."]),
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                error_code="NO_VERIFIED_OUTFITS",
            )

        saved_outfits: List[RecommendedOutfitResponse] = []
        now = _utc_now_iso()
        for outcome in accepted[: request.num_outfits]:
            outfit_id = f"outfit_{uuid.uuid4().hex[:12]}"
            record = self._build_record(
                outcome=outcome,
                occasion=request.occasion.value,
                style=ai_result.style or effective_style,
                created_at=now,
            )
            self._outfits_collection(auth_user.uid).document(outfit_id).set(record)
            saved_outfits.append(self._resolve_outfit(outfit_id, record, wardrobe_map))

        unique_notes = list(dict.fromkeys(rejection_notes))
        return OutfitRecommendationResponse(
            occasion=request.occasion,
            style=ai_result.style or effective_style,
            outfits=saved_outfits,
            wardrobe_count=len(wardrobe_resp.items),
            weather_context=weather_report,
            rejected_count=len(unique_notes),
            rejection_notes=unique_notes,
        )

    def _build_record(
        self,
        outcome: VerifiedOutfitOutcome,
        occasion: str,
        style: str,
        created_at: str,
    ) -> dict[str, Any]:
        ai_outfit = outcome.outfit
        return {
            "occasion": occasion,
            "style": style,
            "topwear_id": ai_outfit.topwear_id,
            "bottomwear_id": ai_outfit.bottomwear_id,
            "one_piece_id": ai_outfit.one_piece_id,
            "outerwear_id": ai_outfit.outerwear_id,
            "footwear_id": ai_outfit.footwear_id,
            "accessory_ids": ai_outfit.accessory_ids,
            "color_combination": ai_outfit.color_combination,
            "style_description": ai_outfit.style_description,
            "explanation": ai_outfit.explanation,
            "verification_status": outcome.report.status.value,
            "verification_report": outcome.report.model_dump(),
            "is_favorite": False,
            "wear_count": 0,
            "created_at": created_at,
        }

    def list_outfits(self, uid: str) -> List[RecommendedOutfitResponse]:
        """List saved/generated outfits for the user, hydrated with fresh signed image URLs."""
        wardrobe_resp = self.wardrobe_service.list_items(uid)
        wardrobe_map = {item.id: item for item in wardrobe_resp.items}

        docs = self._outfits_collection(uid).stream()
        outfits = [
            self._resolve_outfit(doc.id, doc.to_dict() or {}, wardrobe_map) for doc in docs
        ]
        outfits.sort(key=lambda o: o.created_at, reverse=True)
        return outfits

    def get_outfit(self, uid: str, outfit_id: str) -> RecommendedOutfitResponse:
        """Retrieve a single outfit owned by the user."""
        snapshot = self._outfits_collection(uid).document(outfit_id).get()
        if not snapshot.exists:
            raise StyleMateError(
                "Outfit not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="OUTFIT_NOT_FOUND",
            )
        wardrobe_resp = self.wardrobe_service.list_items(uid)
        wardrobe_map = {item.id: item for item in wardrobe_resp.items}
        return self._resolve_outfit(snapshot.id, snapshot.to_dict() or {}, wardrobe_map)

    def verify_saved_outfit(
        self,
        auth_user: AuthenticatedUser,
        outfit_id: str,
        weather: Optional[OutfitWeatherInput] = None,
    ) -> RecommendedOutfitResponse:
        """Re-run independent verification on a saved outfit against current wardrobe and preferences."""
        doc_ref = self._outfits_collection(auth_user.uid).document(outfit_id)
        snapshot = doc_ref.get()
        if not snapshot.exists:
            raise StyleMateError(
                "Outfit not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="OUTFIT_NOT_FOUND",
            )

        data = snapshot.to_dict() or {}
        wardrobe_resp = self.wardrobe_service.list_items(auth_user.uid)
        wardrobe_map = {item.id: item for item in wardrobe_resp.items}
        profile = self.user_service.get_or_create_profile(auth_user)

        candidate = GeminiOutfitItemSchema(
            topwear_id=data.get("topwear_id"),
            bottomwear_id=data.get("bottomwear_id"),
            one_piece_id=data.get("one_piece_id"),
            outerwear_id=data.get("outerwear_id"),
            footwear_id=data.get("footwear_id"),
            accessory_ids=data.get("accessory_ids") or [],
            color_combination=data.get("color_combination", ""),
            style_description=data.get("style_description", ""),
            explanation=data.get("explanation", ""),
        )
        outcome = self._verification_engine.verify_outfit(
            candidate=candidate,
            wardrobe_map=wardrobe_map,
            occasion=OccasionType(data["occasion"]),
            weather=weather,
            preferences=profile.preferences,
        )

        updates = {
            "topwear_id": outcome.outfit.topwear_id,
            "bottomwear_id": outcome.outfit.bottomwear_id,
            "one_piece_id": outcome.outfit.one_piece_id,
            "outerwear_id": outcome.outfit.outerwear_id,
            "footwear_id": outcome.outfit.footwear_id,
            "accessory_ids": outcome.outfit.accessory_ids,
            "verification_status": outcome.report.status.value,
            "verification_report": outcome.report.model_dump(),
        }
        doc_ref.set(updates, merge=True)
        return self.get_outfit(auth_user.uid, outfit_id)

    def toggle_favorite(
        self, uid: str, outfit_id: str, is_favorite: bool
    ) -> RecommendedOutfitResponse:
        """Mark or unmark an outfit as a favorite."""
        doc_ref = self._outfits_collection(uid).document(outfit_id)
        snapshot = doc_ref.get()
        if not snapshot.exists:
            raise StyleMateError(
                "Outfit not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="OUTFIT_NOT_FOUND",
            )
        doc_ref.set({"is_favorite": is_favorite}, merge=True)
        return self.get_outfit(uid, outfit_id)

    def log_outfit_wear(self, uid: str, outfit_id: str) -> RecommendedOutfitResponse:
        """Increment wear_count on the outfit and each included garment."""
        doc_ref = self._outfits_collection(uid).document(outfit_id)
        snapshot = doc_ref.get()
        if not snapshot.exists:
            raise StyleMateError(
                "Outfit not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="OUTFIT_NOT_FOUND",
            )
        data = snapshot.to_dict() or {}
        next_count = int(data.get("wear_count", 0)) + 1
        doc_ref.set({"wear_count": next_count}, merge=True)

        item_ids = {
            iid
            for iid in [
                data.get("topwear_id"),
                data.get("bottomwear_id"),
                data.get("one_piece_id"),
                data.get("outerwear_id"),
                data.get("footwear_id"),
                *(data.get("accessory_ids") or []),
            ]
            if iid
        }
        for iid in item_ids:
            try:
                self.wardrobe_service.log_wear(uid, iid)
            except StyleMateError:
                pass

        return self.get_outfit(uid, outfit_id)
