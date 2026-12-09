"""Shared domain enums used across wardrobe, recommendation, and verification modules."""

from enum import Enum


class ClothingCategory(str, Enum):
    """Standardized clothing slot categories."""

    TOPWEAR = "topwear"
    BOTTOMWEAR = "bottomwear"
    FOOTWEAR = "footwear"
    OUTERWEAR = "outerwear"
    ONE_PIECE = "one_piece"
    ACCESSORY = "accessory"


class OccasionType(str, Enum):
    """Supported styling occasions."""

    COLLEGE = "college"
    OFFICE = "office"
    JOB_INTERVIEW = "job_interview"
    PARTY = "party"
    WEDDING = "wedding"
    CASUAL_OUTING = "casual_outing"
    TRAVEL = "travel"
    FORMAL_MEETING = "formal_meeting"
    FESTIVAL = "festival"


class SeasonType(str, Enum):
    """Seasonal suitability tags."""

    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"
    ALL_SEASON = "all_season"


class VerificationStatus(str, Enum):
    """Outcome states produced by the independent verification engine."""

    PENDING = "pending"
    VERIFIED = "verified"
    CORRECTED = "corrected"
    REJECTED = "rejected"
