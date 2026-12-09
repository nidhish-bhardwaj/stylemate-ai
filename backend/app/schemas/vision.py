"""Pydantic schemas for Gemini Vision clothing analysis."""

from typing import List, Literal
from pydantic import BaseModel, Field

from app.models.domain import ClothingCategory, OccasionType, SeasonType


class ClothingAnalysisResult(BaseModel):
    """Structured garment attributes extracted by Gemini Vision."""

    category: ClothingCategory = Field(
        description="Primary slot: topwear, bottomwear, footwear, outerwear, one_piece, or accessory."
    )
    clothing_type: str = Field(
        description="Specific garment name such as 'Oxford Shirt', 'Slim Jeans', 'White Sneakers', or 'Denim Jacket'."
    )
    main_color: str = Field(description="Dominant visible color name (e.g. 'Navy Blue', 'Ivory').")
    secondary_colors: List[str] = Field(
        default_factory=list,
        description="Additional visible accent or trim colors; empty list if solid.",
    )
    pattern: str = Field(
        description="Visual pattern such as 'solid', 'striped', 'plaid', 'checked', 'floral', or 'graphic'."
    )
    style: str = Field(
        description="Primary fashion style such as 'Casual', 'Smart Casual', 'Formal', 'Minimalist', 'Streetwear', 'Ethnic & Festive', 'Athleisure', or 'Bohemian'."
    )
    occasions: List[OccasionType] = Field(
        description="Suitable occasions from: college, office, job_interview, party, wedding, casual_outing, travel, formal_meeting, festival."
    )
    seasons: List[SeasonType] = Field(
        description="Seasonal suitability from: spring, summer, autumn, winter, all_season."
    )
    fabric_weight: Literal["light", "medium", "heavy"] = Field(
        description="Estimated fabric weight: light, medium, or heavy."
    )
    notes: str = Field(
        default="",
        description="Concise 1-sentence description of fit, texture, or notable styling details.",
    )


class ClothingAnalyzeResponse(BaseModel):
    """API response wrapper returned after analyzing an uploaded clothing photo."""

    analysis: ClothingAnalysisResult
    model: str
    image_width: int
    image_height: int
