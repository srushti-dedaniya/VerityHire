"""Authenticated WebSocket room manager for WebRTC SDP & ICE signaling."""

from collections import defaultdict
import json
from typing import Any

from fastapi import WebSocket


class SignalingRoomManager:
    """In-memory peer relay scoped per interview UUID (SDP offer/answer/ICE candidates)."""

    def __init__(self) -> None:
        self._rooms: dict[str, dict[str, WebSocket]] = defaultdict(dict)

    async def join(self, room_id: str, user_id: str, websocket: WebSocket) -> list[str]:
        await websocket.accept()
        existing_peers = list(self._rooms[room_id].keys())
        self._rooms[room_id][user_id] = websocket
        await self.broadcast(
            room_id,
            sender_id=user_id,
            message={"type": "peer_joined", "user_id": user_id},
        )
        return existing_peers

    def leave(self, room_id: str, user_id: str) -> None:
        room = self._rooms.get(room_id)
        if not room:
            return
        room.pop(user_id, None)
        if not room:
            self._rooms.pop(room_id, None)

    async def broadcast(self, room_id: str, sender_id: str, message: dict[str, Any]) -> None:
        room = self._rooms.get(room_id, {})
        payload = json.dumps({**message, "from": sender_id})
        for uid, ws in list(room.items()):
            if uid == sender_id:
                continue
            try:
                await ws.send_text(payload)
            except Exception:
                room.pop(uid, None)


signaling_manager = SignalingRoomManager()
