"""Versioned API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    advisor,
    analytics,
    health,
    recommendations,
    shopping,
    tryon,
    users,
    wardrobe,
    weather,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(users.router)
api_router.include_router(wardrobe.router)
api_router.include_router(recommendations.router)
api_router.include_router(weather.router)
api_router.include_router(advisor.router)
api_router.include_router(tryon.router)
api_router.include_router(analytics.router)
api_router.include_router(shopping.router)
