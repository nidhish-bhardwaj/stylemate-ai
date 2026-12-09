"""Virtual Try-On endpoints (IDM-VTON and Vertex AI)."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.api.deps import get_current_user
from app.schemas.tryon import VirtualTryOnResponse, VirtualTryOnStatusResponse
from app.schemas.user import AuthenticatedUser
from app.services.tryon_service import VirtualTryOnService

router = APIRouter(prefix="/tryon", tags=["Virtual Try-On"])


def get_tryon_service() -> VirtualTryOnService:
    """Provide VirtualTryOnService dependency."""
    return VirtualTryOnService()


@router.get(
    "/status",
    response_model=VirtualTryOnStatusResponse,
    summary="Check Virtual Try-On availability and setup status",
)
async def get_tryon_status(
    _current_user: AuthenticatedUser = Depends(get_current_user),
    service: VirtualTryOnService = Depends(get_tryon_service),
) -> VirtualTryOnStatusResponse:
    """Report whether the configured Virtual Try-On provider is enabled and ready."""
    return service.get_status()


@router.post(
    "/preview",
    response_model=VirtualTryOnResponse,
    summary="Generate a realistic Virtual Try-On preview",
)
async def create_tryon_preview(
    person_image: UploadFile = File(...),
    wardrobe_item_id: str = Form(...),
    garment_description: Optional[str] = Form(default=None),
    auto_crop: bool = Form(default=False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: VirtualTryOnService = Depends(get_tryon_service),
) -> VirtualTryOnResponse:
    """Generate a virtual try-on preview pairing a user photograph with a real wardrobe item."""
    person_bytes = await person_image.read()
    return service.generate_preview(
        uid=current_user.uid,
        person_image_bytes=person_bytes,
        wardrobe_item_id=wardrobe_item_id,
        garment_description=garment_description,
        auto_crop=auto_crop,
    )
