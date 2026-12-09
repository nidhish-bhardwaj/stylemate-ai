"""Pydantic schemas for digital wardrobe items."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.models.domain import ClothingCategory, OccasionType, SeasonType

FabricWeight = Literal["light", "medium", "heavy"]


class WardrobeItemBase(BaseModel):
    """Core structured attributes for a wardrobe clothing item."""

    category: ClothingCategory
    clothing_type: str = Field(..., min_length=1, max_length=80)
    main_color: str = Field(..., min_length=1, max_length=40)
    secondary_colors: List[str] = Field(default_factory=list)
    pattern: str = Field(default="solid", min_length=1, max_length=50)
    style: str = Field(default="Casual", min_length=1, max_length=60)
    occasions: List[OccasionType] = Field(default_factory=lambda: [OccasionType.CASUAL_OUTING])
    seasons: List[SeasonType] = Field(default_factory=lambda: [SeasonType.ALL_SEASON])
    fabric_weight: FabricWeight = "medium"
    brand: str = Field(default="", max_length=80)
    purchase_price: Optional[float] = Field(default=None, ge=0)
    notes: str = Field(default="", max_length=300)


class WardrobeItemCreate(WardrobeItemBase):
    """Payload when adding a new item to the wardrobe."""


class WardrobeItemUpdate(BaseModel):
    """Partial update payload for an existing wardrobe item."""

    category: Optional[ClothingCategory] = None
    clothing_type: Optional[str] = Field(default=None, min_length=1, max_length=80)
    main_color: Optional[str] = Field(default=None, min_length=1, max_length=40)
    secondary_colors: Optional[List[str]] = None
    pattern: Optional[str] = Field(default=None, min_length=1, max_length=50)
    style: Optional[str] = Field(default=None, min_length=1, max_length=60)
    occasions: Optional[List[OccasionType]] = None
    seasons: Optional[List[SeasonType]] = None
    fabric_weight: Optional[FabricWeight] = None
    brand: Optional[str] = Field(default=None, max_length=80)
    purchase_price: Optional[float] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default=None, max_length=300)


class WardrobeItemResponse(WardrobeItemBase):
    """Persisted wardrobe item returned by the API."""

    id: str
    uid: str
    image_url: str
    storage_path: str
    wear_count: int = 0
    last_worn_at: Optional[str] = None
    created_at: str
    updated_at: str


class WardrobeListResponse(BaseModel):
    """Filtered wardrobe items with category counts."""

    items: List[WardrobeItemResponse]
    total: int
    categories_summary: Dict[str, int]
