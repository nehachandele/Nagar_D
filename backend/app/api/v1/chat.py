import asyncio
import json
import uuid
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.config import settings
from app.database import SessionLocal, get_db
from app.models.user import User
from app.schemas.chat import ChatContext, ChatRequest, ChatResponse
from app.services.chatbot_service import get_starter_suggestions, process_chat_message
from app.services.realtime_hub import realtime_hub

router = APIRouter(prefix="/chat", tags=["AI Chatbot"])


def _authenticate_ws_token(token: Optional[str]) -> Optional[User]:
    """Validate JWT token for WebSocket handshakes using a short-lived DB session."""
    if not token:
        return None
    db = SessionLocal()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            return None
        user = db.query(User).filter(User.id == int(user_id)).first()
        if user is None or not user.is_active:
            return None
        # Detach scalar attributes needed across socket lifetime
        db.expunge(user)
        return user
    except (JWTError, ValueError):
        return None
    finally:
        db.close()


@router.post("", response_model=ChatResponse)
def send_chat_message(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Role-aware Nagar Sahayak chatbot REST endpoint (works alongside /chat/ws).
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


@router.websocket("/ws")
async def chat_websocket(
    websocket: WebSocket,
    token: Optional[str] = Query(default=None),
):
    """
    Real-time bidirectional WebSocket channel for Nagar Sahayak.
    Supports live typing indicators, progressive reply streaming, multi-turn pending
    draft state, and real-time complaint lifecycle push notifications.
    """
    if not token:
        auth_header = websocket.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()

    user = _authenticate_ws_token(token)
    if user is None:
        await websocket.close(code=4001, reason="Invalid or missing authentication token")
        return

    entry = await realtime_hub.connect(websocket, user_id=user.id, role=user.role)
    session_pending_draft: Optional[Dict[str, Any]] = None

    try:
        await realtime_hub.send_json(
            websocket,
            {
                "type": "connected",
                "user": {"id": user.id, "full_name": user.full_name, "role": user.role},
                "suggestions": get_starter_suggestions(user.role),
            },
        )

        while True:
            raw = await websocket.receive_text()
            try:
                envelope = json.loads(raw)
            except json.JSONDecodeError:
                envelope = {"type": "message", "message": raw}

            msg_type = envelope.get("type", "message")
            if msg_type == "ping":
                await realtime_hub.send_json(websocket, {"type": "pong"})
                continue

            text = str(envelope.get("message") or "").strip()
            if not text:
                continue

            ctx_raw = envelope.get("context") or {}
            if "pending_draft" not in ctx_raw and session_pending_draft is not None:
                ctx_raw["pending_draft"] = session_pending_draft
            context = ChatContext(**ctx_raw)

            message_id = f"rt_{uuid.uuid4().hex[:10]}"
            await realtime_hub.send_json(websocket, {"type": "typing", "is_typing": True})

            db = SessionLocal()
            try:
                res = process_chat_message(
                    db=db,
                    current_user=user,
                    message=text,
                    context=context,
                )
            finally:
                db.close()

            if res.data and res.data.get("clear_pending_draft"):
                session_pending_draft = None
            elif res.data and res.data.get("pending_draft"):
                session_pending_draft = res.data["pending_draft"]

            # Progressive real-time streaming chunks
            words = res.reply.split(" ")
            chunk_size = max(4, len(words) // 4) if len(words) > 8 else len(words)
            assembled = []
            for idx in range(0, len(words), chunk_size):
                assembled.extend(words[idx : idx + chunk_size])
                await realtime_hub.send_json(
                    websocket,
                    {
                        "type": "stream_chunk",
                        "message_id": message_id,
                        "partial_text": " ".join(assembled),
                    },
                )
                if idx + chunk_size < len(words):
                    await asyncio.sleep(0.02)

            await realtime_hub.send_json(websocket, {"type": "typing", "is_typing": False})
            await realtime_hub.send_json(
                websocket,
                {
                    "type": "chat_response",
                    "message_id": message_id,
                    "payload": res.model_dump(),
                },
            )

    except WebSocketDisconnect:
        realtime_hub.disconnect(entry)
    except Exception:
        realtime_hub.disconnect(entry)
