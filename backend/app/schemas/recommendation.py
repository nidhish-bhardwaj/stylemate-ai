"""Pydantic schemas for AI outfit recommendations, verification reports, and saved outfits."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.models.domain import ClothingCategory, OccasionType, VerificationStatus
from app.schemas.weather import WeatherReport


class OutfitWeatherInput(BaseModel):
    """Weather context passed manually or fetched via weather service."""

    temperature_c: Optional[float] = None
    condition: Optional[str] = Field(default=None, max_length=60)
    rain_expected: bool = False
    humidity_pct: Optional[int] = Field(default=None, ge=0, le=100)


class OutfitRecommendationRequest(BaseModel):
    """User parameters for generating outfit combinations from their wardrobe."""

    occasion: OccasionType
    preferred_style: Optional[str] = Field(default=None, max_length=60)
    dress_code: Optional[str] = Field(default=None, max_length=80)
    city: Optional[str] = Field(default=None, max_length=100)
    weather: Optional[OutfitWeatherInput] = None
    budget: Optional[float] = Field(default=None, ge=0)
    selected_item_ids: List[str] = Field(default_factory=list)
    num_outfits: int = Field(default=3, ge=1, le=5)


class GeminiOutfitItemSchema(BaseModel):
    """Single outfit returned by Gemini structured output referencing real item IDs."""

    topwear_id: Optional[str] = Field(
        default=None,
        description="Exact wardrobe item ID for topwear, or null if using a one_piece.",
    )
    bottomwear_id: Optional[str] = Field(
        default=None,
        description="Exact wardrobe item ID for bottomwear, or null if using a one_piece.",
    )
    one_piece_id: Optional[str] = Field(
        default=None,
        description="Exact wardrobe item ID for dress/jumpsuit/suit, or null when using topwear+bottomwear.",
    )
    outerwear_id: Optional[str] = Field(
        default=None,
        description="Optional exact wardrobe item ID for jacket/coat/blazer.",
    )
    footwear_id: Optional[str] = Field(
        default=None,
        description="Exact wardrobe item ID for footwear if available in the wardrobe.",
    )
    accessory_ids: List[str] = Field(
        default_factory=list,
        description="List of exact wardrobe item IDs for accessories, or empty list.",
    )
    color_combination: str = Field(
        description="Short description of the color palette (e.g., 'Navy, Crisp White & Tan')."
    )
    style_description: str = Field(
        description="Overall look summary (e.g., 'Clean Smart-Casual Layered Look')."
    )
    explanation: str = Field(
        description="Clear 1-3 sentence explanation of why these pieces work together for the occasion and weather."
    )


class GeminiOutfitGenerationResult(BaseModel):
    """Structured JSON schema enforced on Gemini outfit generation responses."""

    occasion: str
    style: str
    outfits: List[GeminiOutfitItemSchema]


class VerificationCheckResult(BaseModel):
    """Result of one deterministic verification rule check."""

    check_name: str
    passed: bool
    severity: Literal["info", "warning", "error"]
    message: str


class VerificationReport(BaseModel):
    """Complete independent verification audit attached to each outfit."""

    status: VerificationStatus
    checks: List[VerificationCheckResult] = Field(default_factory=list)
    corrections_applied: List[str] = Field(default_factory=list)
    rejection_reasons: List[str] = Field(default_factory=list)


class OutfitHydratedItem(BaseModel):
    """Resolved real wardrobe item metadata embedded in outfit responses."""

    id: str
    category: ClothingCategory
    clothing_type: str
    main_color: str
    style: str
    image_url: str = ""


class RecommendedOutfitResponse(BaseModel):
    """Persisted and hydrated outfit recommendation returned to the frontend."""

    id: str
    occasion: OccasionType
    style: str
    topwear_id: Optional[str] = None
    bottomwear_id: Optional[str] = None
    one_piece_id: Optional[str] = None
    outerwear_id: Optional[str] = None
    footwear_id: Optional[str] = None
    accessory_ids: List[str] = Field(default_factory=list)
    items: Dict[str, OutfitHydratedItem] = Field(default_factory=dict)
    color_combination: str
    style_description: str
    explanation: str
    verification_status: VerificationStatus = VerificationStatus.PENDING
    verification_report: Optional[VerificationReport] = None
    is_favorite: bool = False
    wear_count: int = 0
    created_at: str


class OutfitRecommendationResponse(BaseModel):
    """API response after generating new outfit recommendations."""

    occasion: OccasionType
    style: str
    outfits: List[RecommendedOutfitResponse]
    wardrobe_count: int
    weather_context: Optional[WeatherReport] = None
    rejected_count: int = 0
    rejection_notes: List[str] = Field(default_factory=list)


class OutfitFavoriteUpdate(BaseModel):
    """Request body to favorite/unfavorite an outfit."""

    is_favorite: bool
