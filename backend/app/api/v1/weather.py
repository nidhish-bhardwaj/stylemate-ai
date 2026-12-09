"""Weather lookup endpoint for Dashboard and Outfit Stylist."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_current_user
from app.core.exceptions import StyleMateError
from app.schemas.user import AuthenticatedUser
from app.schemas.weather import WeatherReport
from app.services.user_service import UserService
from app.services.weather_service import WeatherService

router = APIRouter(prefix="/weather", tags=["Weather"])


def get_weather_service() -> WeatherService:
    """Provide WeatherService dependency."""
    return WeatherService()


def get_weather_user_service() -> UserService:
    """Provide UserService dependency for default city lookup."""
    return UserService()


@router.get("", response_model=WeatherReport, summary="Get live weather for a city")
async def get_weather(
    city: Optional[str] = Query(default=None, description="City name; defaults to user's saved default_city"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    weather_service: WeatherService = Depends(get_weather_service),
    user_service: UserService = Depends(get_weather_user_service),
) -> WeatherReport:
    """Fetch live temperature, rain, humidity, and styling advisory for the target city."""
    target_city = (city or "").strip()
    if not target_city:
        profile = user_service.get_or_create_profile(current_user)
        target_city = profile.preferences.default_city.strip()

    if not target_city:
        raise StyleMateError(
            "Provide a city query parameter or set your default city in Profile & Settings.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="CITY_REQUIRED",
        )

    return weather_service.get_current_weather(target_city)
