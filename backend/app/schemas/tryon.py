"""Pydantic schemas for the capability-gated Virtual Try-On module."""

from typing import List
from pydantic import BaseModel


class VirtualTryOnStatusResponse(BaseModel):
    """Availability and setup requirements for Vertex AI Virtual Try-On."""

    available: bool
    model: str
    provider: str = "vertex-ai"
    reason: str
    setup_requirements: List[str]


class VirtualTryOnResponse(BaseModel):
    """Generated Virtual Try-On preview result."""

    job_id: str
    wardrobe_item_id: str
    wardrobe_item_name: str
    model: str
    preview_image_url: str
    created_at: str
