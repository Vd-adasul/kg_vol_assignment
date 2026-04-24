"""WebSocket + DB notification service."""
import json
from typing import Dict, Set
from fastapi import WebSocket
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.notification import Notification
import uuid
from datetime import datetime

# In-memory connection registry: user_id → set of websocket connections
_connections: Dict[str, Set[WebSocket]] = {}


async def connect(user_id: str, websocket: WebSocket):
    await websocket.accept()
    _connections.setdefault(user_id, set()).add(websocket)


async def disconnect(user_id: str, websocket: WebSocket):
    if user_id in _connections:
        _connections[user_id].discard(websocket)
        if not _connections[user_id]:
            del _connections[user_id]


async def push(user_id: str, event_type: str, payload: dict, db: AsyncSession):
    notification = Notification(
        id=str(uuid.uuid4()),
        user_id=user_id,
        type=event_type,
        payload_json=payload,
        read=False,
        created_at=datetime.utcnow(),
    )
    db.add(notification)
    await db.commit()

    message = json.dumps({"type": event_type, "payload": payload, "id": notification.id})
    dead = set()
    for ws in _connections.get(user_id, set()):
        try:
            await ws.send_text(message)
        except Exception:
            dead.add(ws)
    for ws in dead:
        await disconnect(user_id, ws)


async def broadcast(user_ids: list[str], event_type: str, payload: dict, db: AsyncSession):
    for uid in user_ids:
        await push(uid, event_type, payload, db)


async def get_unread(user_id: str, db: AsyncSession) -> list:
    result = await db.execute(
        select(Notification)
        .where(Notification.user_id == user_id, Notification.read == False)
        .order_by(Notification.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()


async def mark_read(notification_id: str, user_id: str, db: AsyncSession):
    await db.execute(
        update(Notification)
        .where(Notification.id == notification_id, Notification.user_id == user_id)
        .values(read=True)
    )
    await db.commit()
