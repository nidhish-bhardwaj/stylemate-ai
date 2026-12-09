"""Pydantic schemas for the conversational AI Fashion Advisor."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.recommendation import OutfitHydratedItem


class AdvisorChatMessage(BaseModel):
    """Single message turn in an AI Fashion Advisor conversation."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=4000)
    referenced_items: List[OutfitHydratedItem] = Field(default_factory=list)
    follow_up_prompts: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None


class AdvisorChatRequest(BaseModel):
    """User message sent to the AI Fashion Advisor."""

    message: str = Field(..., min_length=1, max_length=2000)
    history: List[AdvisorChatMessage] = Field(default_factory=list)
    city: Optional[str] = Field(default=None, max_length=100)


class GeminiAdvisorStructuredResponse(BaseModel):
    """Structured JSON schema enforced on Gemini Fashion Advisor responses."""

    reply: str = Field(
        description="Helpful, personalized styling answer grounded strictly in the user's wardrobe catalog."
    )
    referenced_item_ids: List[str] = Field(
        default_factory=list,
        description="Exact wardrobe item IDs from wardrobe_catalog referenced in the reply.",
    )
    follow_up_prompts: List[str] = Field(
        default_factory=list,
        description="2 to 3 concise follow-up styling questions the user might ask next.",
    )


class AdvisorChatResponse(BaseModel):
    """Hydrated response returned by the AI Fashion Advisor endpoint."""

    reply: str
    referenced_items: List[OutfitHydratedItem] = Field(default_factory=list)
    follow_up_prompts: List[str] = Field(default_factory=list)
    wardrobe_count: int
