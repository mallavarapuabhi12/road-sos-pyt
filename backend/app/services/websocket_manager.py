import asyncio
import json
from collections import defaultdict
from typing import Dict, Set

from fastapi import WebSocket


class ConnectionManager:
    """Manages real-time WebSocket channels for requests, users, mechanics, and admins."""

    def __init__(self) -> None:
        self._channels: Dict[str, Set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._channels[channel].add(websocket)

    async def disconnect(self, channel: str, websocket: WebSocket) -> None:
        async with self._lock:
            sockets = self._channels.get(channel)
            if sockets and websocket in sockets:
                sockets.remove(websocket)
                if not sockets:
                    self._channels.pop(channel, None)

    async def broadcast(self, channel: str, message: dict) -> None:
        async with self._lock:
            sockets = list(self._channels.get(channel, set()))
        if not sockets:
            return
        payload = json.dumps(message, default=str)
        dead = []
        for ws in sockets:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._channels.get(channel, set()).discard(ws)

    def broadcast_sync(self, channel: str, message: dict) -> None:
        """Fire-and-forget broadcast callable from sync FastAPI routes."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.broadcast(channel, message))
        except RuntimeError:
            pass


ws_manager = ConnectionManager()
