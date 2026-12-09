"""Digital wardrobe CRUD and image upload endpoints."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from pydantic import ValidationError

from app.api.deps import get_current_user
from app.core.exceptions import StyleMateError
from app.models.domain import ClothingCategory, OccasionType, SeasonType
from app.schemas.user import AuthenticatedUser
from app.schemas.vision import ClothingAnalyzeResponse
from app.schemas.wardrobe import (
    WardrobeItemCreate,
    WardrobeItemResponse,
    WardrobeItemUpdate,
    WardrobeListResponse,
)
from app.services.gemini_service import GeminiService
from app.services.wardrobe_service import WardrobeService
from app.utils.image_validation import validate_clothing_image
from app.utils.signed_media import read_local_media, verify_local_signed_url

router = APIRouter(prefix="/wardrobe", tags=["Wardrobe"])


def get_wardrobe_service() -> WardrobeService:
    """Provide WardrobeService dependency."""
    return WardrobeService()


def get_gemini_service() -> GeminiService:
    """Provide GeminiService dependency."""
    return GeminiService()


@router.post(
    "/analyze",
    response_model=ClothingAnalyzeResponse,
    summary="Analyze a clothing image using Gemini Vision",
)
async def analyze_clothing_image(
    image: UploadFile = File(...),
    _current_user: AuthenticatedUser = Depends(get_current_user),
    gemini_service: GeminiService = Depends(get_gemini_service),
) -> ClothingAnalyzeResponse:
    """Extract structured clothing attributes from an uploaded garment photo."""
    image_bytes = await image.read()
    return gemini_service.analyze_clothing_image(image_bytes)


@router.post(
    "",
    response_model=WardrobeItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a clothing image and save wardrobe item",
)
async def create_wardrobe_item(
    image: UploadFile = File(...),
    metadata: str = Form(..., description="JSON-encoded WardrobeItemCreate payload"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    wardrobe_service: WardrobeService = Depends(get_wardrobe_service),
) -> WardrobeItemResponse:
    """Validate an uploaded clothing image, store it privately, and create the Firestore record."""
    try:
        raw_meta = json.loads(metadata)
        payload = WardrobeItemCreate.model_validate(raw_meta)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise StyleMateError(
            f"Invalid clothing metadata payload: {exc}",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="INVALID_WARDROBE_METADATA",
        ) from exc

    image_bytes = await image.read()
    return wardrobe_service.create_item(current_user.uid, payload, image_bytes)


@router.get("", response_model=WardrobeListResponse, summary="List user's wardrobe items")
async def list_wardrobe_items(
    category: Optional[ClothingCategory] = Query(default=None),
    color: Optional[str] = Query(default=None),
    season: Optional[SeasonType] = Query(default=None),
    occasion: Optional[OccasionType] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    wardrobe_service: WardrobeService = Depends(get_wardrobe_service),
) -> WardrobeListResponse:
    """Return the signed-in user's wardrobe with optional category, color, season, and search filters."""
    return wardrobe_service.list_items(
        uid=current_user.uid,
        category=category,
        color=color,
        season=season,
        occasion=occasion,
        search=search,
    )


@router.get("/media", summary="Serve a private locally stored clothing image via signed URL")
async def get_signed_wardrobe_media(
    path: str = Query(...),
    expires: int = Query(...),
    sig: str = Query(...),
) -> Response:
    """Serve private fallback image bytes only when HMAC signature and expiry are valid."""
    if not verify_local_signed_url(path, expires, sig):
        raise StyleMateError(
            "Invalid or expired media signature.",
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="INVALID_MEDIA_SIGNATURE",
        )
    image_bytes = read_local_media(path)
    validated = validate_clothing_image(image_bytes)
    return Response(content=validated.data, media_type=validated.mime_type)


@router.get("/{item_id}", response_model=WardrobeItemResponse, summary="Get a wardrobe item")
async def get_wardrobe_item(
    item_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    wardrobe_service: WardrobeService = Depends(get_wardrobe_service),
) -> WardrobeItemResponse:
    """Retrieve details for a specific wardrobe item owned by the signed-in user."""
    return wardrobe_service.get_item(current_user.uid, item_id)


@router.patch("/{item_id}", response_model=WardrobeItemResponse, summary="Update a wardrobe item")
async def update_wardrobe_item(
    item_id: str,
    payload: WardrobeItemUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    wardrobe_service: WardrobeService = Depends(get_wardrobe_service),
) -> WardrobeItemResponse:
    """Update clothing attributes for an existing wardrobe item."""
    return wardrobe_service.update_item(current_user.uid, item_id, payload)


@router.post("/{item_id}/wear", response_model=WardrobeItemResponse, summary="Log a wear for a clothing item")
async def log_wardrobe_item_wear(
    item_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    wardrobe_service: WardrobeService = Depends(get_wardrobe_service),
) -> WardrobeItemResponse:
    """Increment wear count and update last_worn_at for sustainability tracking."""
    return wardrobe_service.log_wear(current_user.uid, item_id)


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a wardrobe item",
)
async def delete_wardrobe_item(
    item_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    wardrobe_service: WardrobeService = Depends(get_wardrobe_service),
) -> Response:
    """Remove a wardrobe item from Firestore and Firebase Storage."""
    wardrobe_service.delete_item(current_user.uid, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
