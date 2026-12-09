"""Wardrobe utilization, reuse, and sustainability analytics service."""

from typing import List, Optional

from app.schemas.shopping import CostPerWearItem, SustainabilityAnalyticsResponse
from app.schemas.wardrobe import WardrobeItemResponse
from app.services.wardrobe_service import WardrobeService


def _to_cost_per_wear_item(item: WardrobeItemResponse) -> CostPerWearItem:
    cpw: Optional[float] = None
    if item.purchase_price is not None:
        cpw = round(item.purchase_price / max(item.wear_count, 1), 2)
    return CostPerWearItem(
        id=item.id,
        clothing_type=item.clothing_type,
        category=item.category,
        main_color=item.main_color,
        image_url=item.image_url,
        wear_count=item.wear_count,
        purchase_price=item.purchase_price,
        cost_per_wear=cpw,
    )


class AnalyticsService:
    """Computes real sustainability metrics from Firestore wardrobe wear history."""

    def __init__(self, wardrobe_service: Optional[WardrobeService] = None) -> None:
        self._wardrobe_service = wardrobe_service

    @property
    def wardrobe_service(self) -> WardrobeService:
        if self._wardrobe_service is None:
            self._wardrobe_service = WardrobeService()
        return self._wardrobe_service

    def get_sustainability_analytics(self, uid: str) -> SustainabilityAnalyticsResponse:
        """Compute wardrobe utilization, least/most worn items, and reuse tips."""
        wardrobe = self.wardrobe_service.list_items(uid)
        items = wardrobe.items
        total = len(items)

        if total == 0:
            return SustainabilityAnalyticsResponse(
                total_items=0,
                worn_items_count=0,
                unworn_items_count=0,
                utilization_rate_pct=0.0,
                total_wears_logged=0,
                category_distribution={},
                most_worn_items=[],
                least_worn_items=[],
                reuse_suggestions=[
                    "Upload your existing wardrobe items first to track utilization and outfit reuse."
                ],
                estimated_wardrobe_value=0.0,
                cost_saving_tip="Digitizing what you already own helps prevent buying duplicate pieces.",
            )

        worn_items = [it for it in items if it.wear_count > 0]
        unworn_items = [it for it in items if it.wear_count == 0]
        utilization_pct = round((len(worn_items) / total) * 100, 1)
        total_wears = sum(it.wear_count for it in items)
        estimated_value = round(sum(it.purchase_price or 0.0 for it in items), 2)

        by_most_worn = sorted(items, key=lambda it: it.wear_count, reverse=True)
        by_least_worn = sorted(items, key=lambda it: (it.wear_count, it.created_at))

        suggestions: List[str] = []
        if unworn_items:
            sample = ", ".join(
                f"{it.main_color} {it.clothing_type}" for it in unworn_items[:3]
            )
            suggestions.append(
                f"You have {len(unworn_items)} unworn piece(s) ({sample}). Select one as an Anchor Piece in the Outfit Stylist to unlock new looks without shopping."
            )

        top_count = wardrobe.categories_summary.get("topwear", 0)
        bottom_count = wardrobe.categories_summary.get("bottomwear", 0)
        if top_count >= 2 and bottom_count >= 2:
            suggestions.append(
                f"Your {top_count} tops and {bottom_count} bottoms can already form up to {top_count * bottom_count} base outfit combinations."
            )

        if not suggestions:
            suggestions.append(
                "Log wears on your outfits to discover which pieces deliver the best cost-per-wear."
            )

        if utilization_pct < 50:
            cost_tip = "Focus on re-wearing your least-worn items twice this week before considering any new purchase."
        else:
            cost_tip = f"Great sustainability habit—{utilization_pct}% of your closet is actively in rotation."

        return SustainabilityAnalyticsResponse(
            total_items=total,
            worn_items_count=len(worn_items),
            unworn_items_count=len(unworn_items),
            utilization_rate_pct=utilization_pct,
            total_wears_logged=total_wears,
            category_distribution=wardrobe.categories_summary,
            most_worn_items=[_to_cost_per_wear_item(it) for it in by_most_worn[:4]],
            least_worn_items=[_to_cost_per_wear_item(it) for it in by_least_worn[:4]],
            reuse_suggestions=suggestions,
            estimated_wardrobe_value=estimated_value,
            cost_saving_tip=cost_tip,
        )
