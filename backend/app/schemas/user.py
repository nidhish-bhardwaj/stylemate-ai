"""Pydantic schemas for authentication and user fashion profiles."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


BudgetTier = Literal["budget", "mid_range", "luxury"]
FitPreference = Literal["slim", "regular", "relaxed", "oversized"]


class AuthenticatedUser(BaseModel):
    """Identity extracted from a verified Firebase ID token."""

    uid: str
    email: Optional[str] = None
    name: Optional[str] = None
    picture: Optional[str] = None
    email_verified: bool = False


class FashionPreferences(BaseModel):
    """User fashion profile settings used for personalized styling."""

    preferred_styles: List[str] = Field(default_factory=lambda: ["Smart Casual"])
    favorite_colors: List[str] = Field(default_factory=list)
    avoid_colors: List[str] = Field(default_factory=list)
    default_city: str = Field(default="", max_length=100)
    budget_tier: BudgetTier = "mid_range"
    preferred_brands: List[str] = Field(default_factory=list)
    fit_preference: FitPreference = "regular"
    gender_presentation: str = Field(default="", max_length=50)


class UserProfileResponse(BaseModel):
    """Complete user profile stored in Firestore."""

    uid: str
    email: str = ""
    display_name: str = ""
    photo_url: str = ""
    preferences: FashionPreferences = Field(default_factory=FashionPreferences)
    created_at: str
    updated_at: str


class UserProfileUpdate(BaseModel):
    """Editable user profile and preference fields."""

    display_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    preferences: Optional[FashionPreferences] = None
