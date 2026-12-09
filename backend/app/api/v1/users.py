"""Authenticated user profile and fashion preference endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.user import AuthenticatedUser, UserProfileResponse, UserProfileUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


def get_user_service() -> UserService:
    """Provide UserService dependency."""
    return UserService()


@router.get("/me", response_model=UserProfileResponse, summary="Get current user profile")
async def read_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserProfileResponse:
    """Return the authenticated user's profile, creating defaults on first sign-in."""
    return user_service.get_or_create_profile(current_user)


@router.put("/me", response_model=UserProfileResponse, summary="Update current user profile")
async def update_my_profile(
    payload: UserProfileUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserProfileResponse:
    """Update the authenticated user's display name and fashion preferences."""
    return user_service.update_profile(current_user, payload)
