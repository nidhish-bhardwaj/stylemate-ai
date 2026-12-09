"""Pydantic schemas for sustainability analytics and optional smart shopping assistance."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.models.domain import ClothingCategory


class CostPerWearItem(BaseModel):
    """Wardrobe item summary with wear-count and cost-per-wear metrics."""

    id: str
    clothing_type: str
    category: ClothingCategory
    main_color: str
    image_url: str = ""
    wear_count: int = 0
    purchase_price: Optional[float] = None
    cost_per_wear: Optional[float] = None


class SustainabilityAnalyticsResponse(BaseModel):
    """Real wardrobe utilization, reuse, and cost-saving statistics."""

    total_items: int
    worn_items_count: int
    unworn_items_count: int
    utilization_rate_pct: float
    total_wears_logged: int
    category_distribution: Dict[str, int]
    most_worn_items: List[CostPerWearItem]
    least_worn_items: List[CostPerWearItem]
    reuse_suggestions: List[str]
    estimated_wardrobe_value: float
    cost_saving_tip: str


class SmartShoppingRequest(BaseModel):
    """Optional filters for gap-based shopping suggestions."""

    shopping_budget: Optional[float] = Field(default=None, ge=0)
    preferred_brands: List[str] = Field(default_factory=list)
    preferred_categories: List[ClothingCategory] = Field(default_factory=list)


class ShoppingGapSuggestion(BaseModel):
    """Single optional wardrobe gap recommendation."""

    recommended_item: str = Field(
        description="Specific versatile garment or footwear item to fill a real wardrobe gap."
    )
    category: ClothingCategory
    priority: Literal["high", "medium", "low"]
    gap_reason: str = Field(
        description="Why this item is helpful given the user's current wardrobe distribution."
    )
    pairing_potential: str = Field(
        description="How this item pairs with clothes the user already owns."
    )
    estimated_price_range: str = Field(
        description="Realistic price range respecting the user's shopping budget or tier."
    )
    suggested_brands: List[str] = Field(default_factory=list)


class GeminiShoppingAnalysisResult(BaseModel):
    """Structured Gemini response schema for optional smart shopping gap analysis."""

    wardrobe_summary: str
    reuse_before_buying_tips: List[str]
    suggestions: List[ShoppingGapSuggestion]


class SmartShoppingResponse(BaseModel):
    """Response returned by the optional Smart Shopping Assistant."""

    wardrobe_summary: str
    reuse_before_buying_tips: List[str]
    suggestions: List[ShoppingGapSuggestion]
    wardrobe_count: int
    optional_notice: str = (
        "Shopping suggestions are optional—StyleMate AI prioritizes reusing your existing wardrobe first."
    )
