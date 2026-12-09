"""Open-Meteo weather integration service for StyleMate AI."""

from datetime import datetime, timezone
import logging
from typing import Optional

from fastapi import status
import httpx

from app.core.exceptions import StyleMateError
from app.schemas.recommendation import OutfitWeatherInput
from app.schemas.weather import WeatherReport

logger = logging.getLogger(__name__)

_GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

_WMO_CONDITIONS = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing Rime Fog",
    51: "Light Drizzle",
    53: "Moderate Drizzle",
    55: "Dense Drizzle",
    61: "Slight Rain",
    63: "Moderate Rain",
    65: "Heavy Rain",
    71: "Slight Snow",
    73: "Moderate Snow",
    75: "Heavy Snow",
    80: "Rain Showers",
    81: "Moderate Rain Showers",
    82: "Violent Rain Showers",
    95: "Thunderstorm",
    96: "Thunderstorm with Hail",
    99: "Severe Thunderstorm",
}

_RAIN_WEATHER_CODES = {51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99}


def map_wmo_condition(code: int) -> str:
    """Translate a WMO weather code into a readable condition label."""
    return _WMO_CONDITIONS.get(code, "Variable Conditions")


def build_weather_advisory(temp_c: float, rain_expected: bool, humidity_pct: int) -> str:
    """Generate a concise practical clothing advisory from weather metrics."""
    notes: list[str] = []
    if rain_expected:
        notes.append("Rain expected — avoid suede or open footwear and prefer water-resistant layers.")
    if temp_c <= 14:
        notes.append("Cool temperatures — add outerwear or layered knitwear.")
    elif temp_c >= 28:
        notes.append("Warm weather — stick to breathable lightweight fabrics.")
    if humidity_pct >= 75 and temp_c >= 22:
        notes.append("High humidity — natural breathable cotton or linen works best.")
    return " ".join(notes) if notes else "Mild, comfortable conditions — versatile layering works well."


class WeatherService:
    """Fetches geocoded city weather from Open-Meteo without requiring an API key."""

    def __init__(self, http_client: Optional[httpx.Client] = None) -> None:
        self._http_client = http_client

    def _get_json(self, url: str, params: dict[str, object]) -> dict:
        try:
            if self._http_client is not None:
                resp = self._http_client.get(url, params=params, timeout=8.0)
            else:
                with httpx.Client(timeout=8.0) as client:
                    resp = client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as exc:
            logger.warning("Open-Meteo HTTP error for %s: %s", url, exc)
            raise StyleMateError(
                "Weather service is temporarily unavailable.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="WEATHER_API_ERROR",
            ) from exc

    def get_current_weather(self, city: str) -> WeatherReport:
        """Geocode a city name and retrieve current temperature, humidity, rain, and conditions."""
        cleaned_city = city.strip()
        if not cleaned_city:
            raise StyleMateError(
                "City name is required to fetch weather.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="CITY_REQUIRED",
            )

        geo_data = self._get_json(
            _GEOCODING_URL,
            {"name": cleaned_city, "count": 1, "language": "en", "format": "json"},
        )
        results = geo_data.get("results") or []
        if not results:
            raise StyleMateError(
                f"Could not find weather location for '{cleaned_city}'.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="CITY_NOT_FOUND",
            )

        place = results[0]
        lat = float(place["latitude"])
        lon = float(place["longitude"])

        forecast = self._get_json(
            _FORECAST_URL,
            {
                "latitude": lat,
                "longitude": lon,
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "precipitation,rain,weather_code,wind_speed_10m"
                ),
                "timezone": "auto",
            },
        )
        current = forecast.get("current") or {}
        if "temperature_2m" not in current:
            raise StyleMateError(
                "Weather provider returned an incomplete forecast payload.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="WEATHER_INVALID_PAYLOAD",
            )

        temp_c = float(current["temperature_2m"])
        apparent_c = float(current.get("apparent_temperature", temp_c))
        humidity_pct = int(current.get("relative_humidity_2m", 50))
        precip_mm = float(current.get("precipitation", 0.0))
        rain_mm = float(current.get("rain", 0.0))
        weather_code = int(current.get("weather_code", 0))
        wind_kmh = float(current.get("wind_speed_10m", 0.0))

        rain_expected = (
            weather_code in _RAIN_WEATHER_CODES or precip_mm > 0.2 or rain_mm > 0.1
        )
        condition = map_wmo_condition(weather_code)
        advisory = build_weather_advisory(temp_c, rain_expected, humidity_pct)

        return WeatherReport(
            city=place.get("name", cleaned_city),
            country=place.get("country", ""),
            latitude=lat,
            longitude=lon,
            temperature_c=round(temp_c, 1),
            apparent_temperature_c=round(apparent_c, 1),
            humidity_pct=humidity_pct,
            precipitation_mm=round(precip_mm, 2),
            rain_expected=rain_expected,
            wind_kmh=round(wind_kmh, 1),
            weather_code=weather_code,
            condition=condition,
            advisory=advisory,
            fetched_at_utc=datetime.now(timezone.utc).isoformat(),
        )

    @staticmethod
    def to_outfit_weather_input(report: WeatherReport) -> OutfitWeatherInput:
        """Convert a WeatherReport into OutfitWeatherInput for recommendations and verification."""
        return OutfitWeatherInput(
            temperature_c=report.temperature_c,
            condition=report.condition,
            rain_expected=report.rain_expected,
            humidity_pct=report.humidity_pct,
        )
