"""Health and system capability schemas."""

from typing import Dict
from pydantic import BaseModel


class ServiceReadiness(BaseModel):
    """Non-secret configuration readiness flags for external integrations."""

    gemini_configured: bool
    firebase_configured: bool
    weather_provider: str
    virtual_tryon_configured: bool


class HealthResponse(BaseModel):
    """Response returned by the backend health endpoint."""

    status: str
    app_name: str
    version: str
    environment: str
    timestamp_utc: str
    services: ServiceReadiness
    phase_status: Dict[str, str]
