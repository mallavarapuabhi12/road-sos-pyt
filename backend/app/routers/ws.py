from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.websocket_manager import ws_manager

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/requests/{request_id}")
async def ws_request_channel(websocket: WebSocket, request_id: str):
    channel = f"request:{request_id}"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)


@router.websocket("/ws/mechanics/{mechanic_id}")
async def ws_mechanic_channel(websocket: WebSocket, mechanic_id: str):
    channel = f"mechanic:{mechanic_id}"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)


@router.websocket("/ws/admin")
async def ws_admin_channel(websocket: WebSocket):
    channel = "admin:ops"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(channel, websocket)
