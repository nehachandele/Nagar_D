from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chatbot_service import get_starter_suggestions, process_chat_message

router = APIRouter(prefix="/chat", tags=["AI Chatbot"])


@router.post("", response_model=ChatResponse)
def send_chat_message(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Role-aware Nagar Sahayak chatbot endpoint.
    Supports citizen issue drafting, live complaint status lookup, nearby scans,
    and municipal authority queue/analytics queries.
    """
    return process_chat_message(
        db=db,
        current_user=current_user,
        message=payload.message,
        context=payload.context,
    )


@router.get("/suggestions", response_model=List[str])
def list_chat_suggestions(current_user: User = Depends(get_current_user)):
    """Return starter quick-prompt chips based on the authenticated user's role."""
    return get_starter_suggestions(current_user.role)
