"""Independent deterministic Outfit Verification Engine.

Validates AI-generated outfit combinations against real Firestore wardrobe inventory,
category slot rules, required components, occasion appropriateness, weather constraints,
and user color preferences without relying on LLM confidence scores.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from app.models.domain import ClothingCategory, OccasionType, SeasonType, VerificationStatus
from app.schemas.recommendation import (
    GeminiOutfitItemSchema,
    OutfitWeatherInput,
    VerificationCheckResult,
    VerificationReport,
)
from app.schemas.user import FashionPreferences
from app.schemas.wardrobe import WardrobeItemResponse

_FORMAL_OCCASIONS = {
    OccasionType.JOB_INTERVIEW,
    OccasionType.FORMAL_MEETING,
    OccasionType.WEDDING,
}

_CASUAL_BANNED_FOR_FORMAL_KEYWORDS = (
    "flip-flop",
    "flip flop",
    "slides",
    "slipper",
    "gym short",
    "athletic short",
    "sweatpant",
    "jogger",
    "track pant",
    "hoodie",
    "tank top",
    "crocs",
)

_OPEN_TOE_FOOTWEAR_KEYWORDS = ("sandal", "flip-flop", "flip flop", "slides", "slipper")
_RAIN_SENSITIVE_KEYWORDS = ("suede", "velvet", "silk", "satin", "espadrille")


@dataclass
class VerifiedOutfitOutcome:
    """Sanitized outfit slots paired with its independent verification report."""

    outfit: GeminiOutfitItemSchema
    report: VerificationReport


class VerificationEngine:
    """Deterministic validator and auto-repair engine for outfit recommendations."""

    def verify_outfit(
        self,
        candidate: GeminiOutfitItemSchema,
        wardrobe_map: Dict[str, WardrobeItemResponse],
        occasion: OccasionType,
        weather: Optional[OutfitWeatherInput],
        preferences: FashionPreferences,
    ) -> VerifiedOutfitOutcome:
        """Run all independent deterministic checks and return verified, corrected, or rejected status."""
        checks: List[VerificationCheckResult] = []
        corrections: List[str] = []
        rejections: List[str] = []

        avoid_colors = {c.strip().lower() for c in preferences.avoid_colors if c.strip()}

        slots: Dict[str, Optional[str]] = {
            "topwear_id": candidate.topwear_id,
            "bottomwear_id": candidate.bottomwear_id,
            "one_piece_id": candidate.one_piece_id,
            "outerwear_id": candidate.outerwear_id,
            "footwear_id": candidate.footwear_id,
        }
        accessory_ids = list(candidate.accessory_ids or [])

        # 1 & 2. Existence + Slot-to-Category Consistency
        slot_category_map = {
            "topwear_id": ClothingCategory.TOPWEAR,
            "bottomwear_id": ClothingCategory.BOTTOMWEAR,
            "one_piece_id": ClothingCategory.ONE_PIECE,
            "outerwear_id": ClothingCategory.OUTERWEAR,
            "footwear_id": ClothingCategory.FOOTWEAR,
        }
        category_to_slot = {v: k for k, v in slot_category_map.items()}

        hallucinated_ids: List[str] = []
        mismatched_slots: List[str] = []

        for slot_name, expected_cat in slot_category_map.items():
            item_id = slots[slot_name]
            if not item_id:
                continue
            item = wardrobe_map.get(item_id)
            if item is None:
                hallucinated_ids.append(f"{slot_name}={item_id}")
                slots[slot_name] = None
                corrections.append(f"Removed non-existent item ID '{item_id}' from {slot_name}.")
                continue

            if item.category != expected_cat:
                mismatched_slots.append(f"{item.clothing_type} ({item.category.value}) in {slot_name}")
                target_slot = category_to_slot.get(item.category)
                if target_slot and not slots[target_slot]:
                    slots[target_slot] = item_id
                    corrections.append(
                        f"Moved '{item.clothing_type}' from {slot_name} to {target_slot}."
                    )
                else:
                    corrections.append(
                        f"Removed mismatched item '{item.clothing_type}' ({item.category.value}) from {slot_name}."
                    )
                slots[slot_name] = None

        valid_accessories: List[str] = []
        for aid in accessory_ids:
            item = wardrobe_map.get(aid)
            if item is None:
                hallucinated_ids.append(f"accessory_ids={aid}")
                corrections.append(f"Removed non-existent accessory ID '{aid}'.")
            elif item.category != ClothingCategory.ACCESSORY:
                mismatched_slots.append(f"{item.clothing_type} in accessory_ids")
                corrections.append(
                    f"Removed non-accessory '{item.clothing_type}' from accessory_ids."
                )
            elif aid not in valid_accessories:
                valid_accessories.append(aid)

        checks.append(
            VerificationCheckResult(
                check_name="inventory_existence",
                passed=len(hallucinated_ids) == 0,
                severity="warning" if hallucinated_ids else "info",
                message=(
                    "All recommended item IDs exist in your Firestore wardrobe."
                    if not hallucinated_ids
                    else f"Stripped unknown IDs: {', '.join(hallucinated_ids)}."
                ),
            )
        )

        checks.append(
            VerificationCheckResult(
                check_name="slot_category_validity",
                passed=len(mismatched_slots) == 0,
                severity="warning" if mismatched_slots else "info",
                message=(
                    "Every item matches its assigned garment slot."
                    if not mismatched_slots
                    else f"Resolved slot mismatches: {', '.join(mismatched_slots)}."
                ),
            )
        )

        # Helper to pick a valid replacement item from the real wardrobe
        def _find_replacement(category: ClothingCategory, exclude_ids: set[str]) -> Optional[WardrobeItemResponse]:
            candidates = [
                item
                for item in wardrobe_map.values()
                if item.category == category
                and item.id not in exclude_ids
                and not self._violates_avoid_colors(item, avoid_colors)
                and not self._violates_formal_keywords(item, occasion)
                and not self._violates_weather_item(item, weather)
            ]
            if not candidates:
                return None
            candidates.sort(key=lambda it: (occasion in it.occasions,), reverse=True)
            return candidates[0]

        used_ids = {v for v in slots.values() if v} | set(valid_accessories)

        # 3. User Preferences Check (Avoid Colors)
        pref_violations: List[str] = []
        for slot_name in list(slots.keys()):
            item_id = slots[slot_name]
            if not item_id:
                continue
            item = wardrobe_map[item_id]
            if self._violates_avoid_colors(item, avoid_colors):
                replacement = _find_replacement(item.category, used_ids)
                if replacement:
                    slots[slot_name] = replacement.id
                    used_ids.add(replacement.id)
                    corrections.append(
                        f"Replaced '{item.clothing_type}' ({item.main_color}) with '{replacement.clothing_type}' to respect avoided colors."
                    )
                else:
                    pref_violations.append(f"{item.clothing_type} ({item.main_color})")
                    if slot_name == "outerwear_id":
                        slots[slot_name] = None
                        corrections.append(
                            f"Removed optional '{item.clothing_type}' due to avoided color preference."
                        )
                    else:
                        rejections.append(
                            f"Item '{item.clothing_type}' uses an avoided color ({item.main_color}) and no alternative is available."
                        )

        checks.append(
            VerificationCheckResult(
                check_name="user_preferences",
                passed=len(pref_violations) == 0,
                severity="error" if any("avoided color" in r for r in rejections) else "info",
                message=(
                    "Respects your color preferences."
                    if not pref_violations
                    else f"Preference conflict on: {', '.join(pref_violations)}."
                ),
            )
        )

        # 4. Occasion Suitability Check
        occasion_issues: List[str] = []
        for slot_name in list(slots.keys()):
            item_id = slots[slot_name]
            if not item_id:
                continue
            item = wardrobe_map[item_id]
            if self._violates_formal_keywords(item, occasion):
                replacement = _find_replacement(item.category, used_ids)
                if replacement:
                    slots[slot_name] = replacement.id
                    used_ids.add(replacement.id)
                    corrections.append(
                        f"Replaced casual '{item.clothing_type}' with '{replacement.clothing_type}' for {occasion.value}."
                    )
                else:
                    occasion_issues.append(item.clothing_type)
                    if slot_name == "outerwear_id":
                        slots[slot_name] = None
                        corrections.append(
                            f"Removed casual outerwear '{item.clothing_type}' for {occasion.value}."
                        )
                    else:
                        rejections.append(
                            f"'{item.clothing_type}' is too casual for {occasion.value}."
                        )

        checks.append(
            VerificationCheckResult(
                check_name="occasion_suitability",
                passed=len(occasion_issues) == 0,
                severity="error" if occasion_issues and rejections else "info",
                message=(
                    f"Appropriate for {occasion.value.replace('_', ' ')}."
                    if not occasion_issues
                    else f"Occasion mismatch: {', '.join(occasion_issues)}."
                ),
            )
        )

        # 5. Weather Suitability Check & Auto-Layering
        weather_issues: List[str] = []
        if weather is not None:
            temp = weather.temperature_c
            cond = (weather.condition or "").lower()
            is_rainy = weather.rain_expected or ("rain" in cond) or ("storm" in cond)

            for slot_name in list(slots.keys()):
                item_id = slots[slot_name]
                if not item_id:
                    continue
                item = wardrobe_map[item_id]
                reason = self._violates_weather_item(item, weather)
                if reason:
                    if slot_name == "outerwear_id":
                        slots[slot_name] = None
                        corrections.append(f"Removed '{item.clothing_type}': {reason}")
                    else:
                        replacement = _find_replacement(item.category, used_ids)
                        if replacement:
                            slots[slot_name] = replacement.id
                            used_ids.add(replacement.id)
                            corrections.append(
                                f"Swapped '{item.clothing_type}' for '{replacement.clothing_type}' ({reason})."
                            )
                        else:
                            weather_issues.append(f"{item.clothing_type}: {reason}")
                            rejections.append(f"Weather conflict on '{item.clothing_type}': {reason}")

            # Cold weather layering: attach outerwear if available and missing
            if temp is not None and temp <= 14 and not slots["outerwear_id"]:
                outerwear_pick = _find_replacement(ClothingCategory.OUTERWEAR, used_ids)
                if outerwear_pick:
                    slots["outerwear_id"] = outerwear_pick.id
                    used_ids.add(outerwear_pick.id)
                    corrections.append(
                        f"Added '{outerwear_pick.clothing_type}' for cold weather ({temp}°C)."
                    )
                else:
                    top = wardrobe_map.get(slots["topwear_id"] or "")
                    if top and top.fabric_weight == "light" and SeasonType.WINTER not in top.seasons:
                        weather_issues.append(f"Light topwear at {temp}°C without outerwear")
                        rejections.append(
                            f"Temperature is {temp}°C and your wardrobe lacks suitable outerwear for light topwear."
                        )

            if is_rainy and slots["footwear_id"]:
                shoe = wardrobe_map[slots["footwear_id"]]
                shoe_text = f"{shoe.clothing_type} {shoe.notes}".lower()
                if any(k in shoe_text for k in _RAIN_SENSITIVE_KEYWORDS):
                    weather_issues.append(f"Rain-sensitive footwear ({shoe.clothing_type})")

        checks.append(
            VerificationCheckResult(
                check_name="weather_suitability",
                passed=len(weather_issues) == 0,
                severity="error" if any("Weather conflict" in r or "Temperature" in r for r in rejections) else ("warning" if weather_issues else "info"),
                message=(
                    "Suitable for current weather conditions."
                    if not weather_issues
                    else "; ".join(weather_issues)
                ),
            )
        )

        # 6. Required Outfit Components Check (with deterministic footwear repair)
        has_footwear_in_closet = any(
            it.category == ClothingCategory.FOOTWEAR for it in wardrobe_map.values()
        )
        if has_footwear_in_closet and not slots["footwear_id"]:
            shoe_pick = _find_replacement(ClothingCategory.FOOTWEAR, used_ids)
            if shoe_pick:
                slots["footwear_id"] = shoe_pick.id
                used_ids.add(shoe_pick.id)
                corrections.append(f"Added missing footwear '{shoe_pick.clothing_type}'.")

        has_top_bottom = bool(slots["topwear_id"] and slots["bottomwear_id"])
        has_one_piece = bool(slots["one_piece_id"])

        # Repair missing topwear or bottomwear if possible
        if not has_one_piece and not has_top_bottom:
            if slots["topwear_id"] and not slots["bottomwear_id"]:
                bottom_pick = _find_replacement(ClothingCategory.BOTTOMWEAR, used_ids)
                if bottom_pick:
                    slots["bottomwear_id"] = bottom_pick.id
                    corrections.append(f"Added missing bottomwear '{bottom_pick.clothing_type}'.")
            elif slots["bottomwear_id"] and not slots["topwear_id"]:
                top_pick = _find_replacement(ClothingCategory.TOPWEAR, used_ids)
                if top_pick:
                    slots["topwear_id"] = top_pick.id
                    corrections.append(f"Added missing topwear '{top_pick.clothing_type}'.")

        has_core_outfit = bool((slots["topwear_id"] and slots["bottomwear_id"]) or slots["one_piece_id"])
        if not has_core_outfit:
            rejections.append(
                "Required outfit components missing: need a valid topwear + bottomwear pair or a one-piece item."
            )

        checks.append(
            VerificationCheckResult(
                check_name="required_components",
                passed=has_core_outfit,
                severity="info" if has_core_outfit else "error",
                message=(
                    "All required outfit components are present."
                    if has_core_outfit
                    else "Missing core topwear/bottomwear or one-piece component."
                ),
            )
        )

        if rejections:
            final_status = VerificationStatus.REJECTED
        elif corrections:
            final_status = VerificationStatus.CORRECTED
        else:
            final_status = VerificationStatus.VERIFIED

        sanitized = candidate.model_copy(
            update={
                "topwear_id": slots["topwear_id"],
                "bottomwear_id": slots["bottomwear_id"],
                "one_piece_id": slots["one_piece_id"],
                "outerwear_id": slots["outerwear_id"],
                "footwear_id": slots["footwear_id"],
                "accessory_ids": valid_accessories,
            }
        )
        return VerifiedOutfitOutcome(
            outfit=sanitized,
            report=VerificationReport(
                status=final_status,
                checks=checks,
                corrections_applied=corrections,
                rejection_reasons=rejections,
            ),
        )

    @staticmethod
    def _violates_avoid_colors(item: WardrobeItemResponse, avoid_colors: set[str]) -> bool:
        if not avoid_colors:
            return False
        item_colors = [item.main_color.lower(), *(c.lower() for c in item.secondary_colors)]
        return any(avoid in color for avoid in avoid_colors for color in item_colors)

    @staticmethod
    def _violates_formal_keywords(item: WardrobeItemResponse, occasion: OccasionType) -> bool:
        if occasion not in _FORMAL_OCCASIONS:
            return False
        text = f"{item.clothing_type} {item.style} {item.notes}".lower()
        return any(kw in text for kw in _CASUAL_BANNED_FOR_FORMAL_KEYWORDS)

    @staticmethod
    def _violates_weather_item(
        item: WardrobeItemResponse,
        weather: Optional[OutfitWeatherInput],
    ) -> Optional[str]:
        if weather is None:
            return None
        temp = weather.temperature_c
        cond = (weather.condition or "").lower()
        is_rainy = weather.rain_expected or ("rain" in cond) or ("storm" in cond)
        text = f"{item.clothing_type} {item.notes}".lower()

        if temp is not None and temp >= 28:
            if item.category == ClothingCategory.OUTERWEAR and item.fabric_weight == "heavy":
                return f"heavy outerwear is unsuitable at {temp}°C"
            if item.fabric_weight == "heavy" and set(item.seasons) == {SeasonType.WINTER}:
                return f"winter-only heavy fabric is too warm at {temp}°C"

        if temp is not None and temp <= 14:
            if item.category == ClothingCategory.FOOTWEAR and any(
                kw in text for kw in _OPEN_TOE_FOOTWEAR_KEYWORDS
            ):
                return f"open-toe footwear is unsuitable at {temp}°C"

        if is_rainy and item.category == ClothingCategory.FOOTWEAR:
            if any(kw in text for kw in _RAIN_SENSITIVE_KEYWORDS):
                return "rain-sensitive footwear material"

        return None
