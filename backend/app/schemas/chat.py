from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ChatContext(BaseModel):
    """Optional UI and multi-turn context sent with each chatbot message."""

    current_screen: Optional[str] = None
    complaint_id: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    pending_draft: Optional[Dict[str, Any]] = None


class ChatRequest(BaseModel):
    """Incoming user message payload for Nagar Sahayak chatbot."""

    message: str = Field(..., min_length=1, max_length=1000)
    context: Optional[ChatContext] = None


class ChatAction(BaseModel):
    """Structured UI action returned so mobile/web clients can deep-link, prefill, or execute."""

    type: Literal[
        "NAVIGATE",
        "OPEN_COMPLAINT",
        "PREFILL_DRAFT",
        "FILTER_QUEUE",
        "CONFIRM_SUBMIT",
        "REFRESH_DATA",
    ]
    label: str
    screen: Optional[str] = None
    params: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Chatbot response payload with reply text, detected intent, and optional action."""

    reply: str
    intent: str
    role_scope: str
    suggestions: List[str] = []
    action: Optional[ChatAction] = None
    secondary_action: Optional[ChatAction] = None
    data: Optional[Dict[str, Any]] = None
