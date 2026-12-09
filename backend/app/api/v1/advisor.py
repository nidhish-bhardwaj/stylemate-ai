"""Conversational AI Fashion Advisor endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_current_user
from app.schemas.advisor import (
    AdvisorChatMessage,
    AdvisorChatRequest,
    AdvisorChatResponse,
)
from app.schemas.user import AuthenticatedUser
from app.services.advisor_service import AdvisorService

router = APIRouter(prefix="/advisor", tags=["AI Fashion Advisor"])


def get_advisor_service() -> AdvisorService:
    """Provide AdvisorService dependency."""
    return AdvisorService()


@router.post("/chat", response_model=AdvisorChatResponse, summary="Ask the AI Fashion Advisor")
async def chat_with_advisor(
    payload: AdvisorChatRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AdvisorService = Depends(get_advisor_service),
) -> AdvisorChatResponse:
    """Answer fashion questions using the user's real wardrobe inventory and preferences."""
    return service.chat(current_user, payload)


@router.get(
    "/history",
    response_model=List[AdvisorChatMessage],
    summary="Get saved advisor chat history",
)
async def get_advisor_history(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AdvisorService = Depends(get_advisor_service),
) -> List[AdvisorChatMessage]:
    """Retrieve persisted conversational history for the signed-in user."""
    return service.get_history(current_user.uid)


@router.delete(
    "/history",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Clear advisor chat history",
)
async def clear_advisor_history(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: AdvisorService = Depends(get_advisor_service),
) -> Response:
    """Remove all saved advisor messages for the signed-in user."""
    service.clear_history(current_user.uid)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
