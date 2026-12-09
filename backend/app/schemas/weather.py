"""Pydantic schemas for live weather intelligence."""

from pydantic import BaseModel


class WeatherReport(BaseModel):
    """Normalized live weather snapshot for outfit styling and verification."""

    city: str
    country: str = ""
    latitude: float
    longitude: float
    temperature_c: float
    apparent_temperature_c: float
    humidity_pct: int
    precipitation_mm: float
    rain_expected: bool
    wind_kmh: float
    weather_code: int
    condition: str
    advisory: str
    fetched_at_utc: str
