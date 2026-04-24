from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.postgres import get_db
from app.models.user import User
from app.middleware.auth import get_current_user
from app.services import notification_service as ns

router = APIRouter(tags=["notifications"])


@router.websocket("/ws/notifications/{user_id}")
async def websocket_notifications(websocket: WebSocket, user_id: str):
    await ns.connect(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ns.disconnect(user_id, websocket)


@router.get("/notifications/")
async def get_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    notifications = await ns.get_unread(current_user.id, db)
    return [
        {
            "id": n.id,
            "type": n.type,
            "payload": n.payload_json,
            "read": n.read,
            "created_at": n.created_at.isoformat(),
        }
        for n in notifications
    ]


@router.post("/notifications/{notification_id}/read")
async def mark_read(
    notification_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await ns.mark_read(notification_id, current_user.id, db)
    return {"message": "Marked as read"}
