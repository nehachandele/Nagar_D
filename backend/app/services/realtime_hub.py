import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from fastapi import WebSocket


class ConnectionEntry:
    """Represents a single active WebSocket client connection."""

    def __init__(self, websocket: WebSocket, user_id: int, role: str):
        self.websocket = websocket
        self.user_id = user_id
        self.role = role


class RealtimeChatHub:
    """
    Thread-safe in-memory WebSocket connection hub for Nagar Sahayak.
    Supports:
    - Personal push notifications to specific citizens (e.g., complaint status updates)
    - Broadcast alerts to municipal officers/admins (e.g., new or critical complaints)
    - Safe dispatching from both async routes and sync FastAPI worker threads
    """

    def __init__(self):
        self._connections: Set[ConnectionEntry] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def register_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def connect(self, websocket: WebSocket, user_id: int, role: str) -> ConnectionEntry:
        await websocket.accept()
        self._loop = asyncio.get_running_loop()
        entry = ConnectionEntry(websocket=websocket, user_id=user_id, role=role)
        self._connections.add(entry)
        return entry

    def disconnect(self, entry: Optional[ConnectionEntry]) -> None:
        if entry and entry in self._connections:
            self._connections.discard(entry)

    async def send_json(self, websocket: WebSocket, payload: Dict[str, Any]) -> None:
        await websocket.send_text(json.dumps(payload, default=str))

    async def _broadcast_async(
        self,
        payload: Dict[str, Any],
        target_user_ids: Optional[Set[int]] = None,
        target_roles: Optional[Set[str]] = None,
    ) -> None:
        stale: List[ConnectionEntry] = []
        for entry in list(self._connections):
            user_match = target_user_ids is not None and entry.user_id in target_user_ids
            role_match = target_roles is not None and entry.role in target_roles
            if target_user_ids is None and target_roles is None:
                should_send = True
            else:
                should_send = user_match or role_match

            if not should_send:
                continue

            try:
                await self.send_json(entry.websocket, payload)
            except Exception:
                stale.append(entry)

        for entry in stale:
            self.disconnect(entry)

    def emit_event(
        self,
        event_name: str,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        target_user_ids: Optional[Set[int]] = None,
        target_roles: Optional[Set[str]] = None,
        action: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Dispatch a real-time complaint or system event from either sync or async endpoints.
        """
        if not self._connections:
            return

        payload = {
            "type": "live_event",
            "event": event_name,
            "message": message,
            "data": data or {},
            "action": action,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }

        try:
            running_loop = asyncio.get_running_loop()
            running_loop.create_task(
                self._broadcast_async(payload, target_user_ids=target_user_ids, target_roles=target_roles)
            )
            return
        except RuntimeError:
            pass

        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._broadcast_async(payload, target_user_ids=target_user_ids, target_roles=target_roles),
                self._loop,
            )


def notify_complaint_created(complaint: Any) -> None:
    """Broadcast real-time alert to officers/admins and confirmation to citizen."""
    dup_note = (
        f" (Potential duplicate of #{complaint.duplicate_of_id})"
        if getattr(complaint, "is_potential_duplicate", False) and getattr(complaint, "duplicate_of_id", None)
        else ""
    )
    realtime_hub.emit_event(
        event_name="complaint_created",
        message=(
            f"New {str(complaint.severity).upper()} {complaint.category} complaint #{complaint.id}: "
            f"{complaint.title}{dup_note}"
        ),
        data={"complaint_id": complaint.id, "status": complaint.status, "severity": complaint.severity},
        target_roles={"officer", "admin"},
        action={
            "type": "OPEN_COMPLAINT",
            "label": f"Inspect #{complaint.id}",
            "params": {"complaintId": complaint.id},
        },
    )


def notify_complaint_status_changed(complaint: Any, prev_status: str, comment: Optional[str] = None) -> None:
    """Push real-time status transition notification to complaint owner & authority portals."""
    status_label = str(complaint.status).replace("_", " ").upper()
    note_suffix = f' — "{comment}"' if comment else ""
    realtime_hub.emit_event(
        event_name="complaint_status_updated",
        message=f"Live Update: Complaint #{complaint.id} ({complaint.title}) moved from {prev_status} to {status_label}{note_suffix}",
        data={"complaint_id": complaint.id, "previous_status": prev_status, "status": complaint.status},
        target_user_ids={complaint.citizen_id},
        action={
            "type": "NAVIGATE",
            "label": f"Track #{complaint.id}",
            "screen": "Tracking",
            "params": {"complaintId": complaint.id},
        },
    )
    realtime_hub.emit_event(
        event_name="complaint_status_updated",
        message=f"Queue Sync: Complaint #{complaint.id} updated to {status_label}.",
        data={"complaint_id": complaint.id, "previous_status": prev_status, "status": complaint.status},
        target_roles={"officer", "admin"},
        action={
            "type": "OPEN_COMPLAINT",
            "label": f"Inspect #{complaint.id}",
            "params": {"complaintId": complaint.id},
        },
    )


realtime_hub = RealtimeChatHub()
