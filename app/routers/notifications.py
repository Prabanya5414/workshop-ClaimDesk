
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.models import Notification
from app.db.session import get_db
from fastapi.responses import StreamingResponse
from app.schemas.notification import NotificationResponse
from app.services.notification_service import (
    get_user_notifications,
    notification_stream,
)

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"]
)


@router.get("", response_model=list[NotificationResponse])
async def get_notifications(
    current_user: dict = Depends(get_current_user)
):
    return get_user_notifications(current_user["email"])


@router.get("/stream")
async def stream_notifications(
    current_user: dict = Depends(get_current_user),
    last_event_id: int = Header(default=0, alias="Last-Event-ID"),
):
    return StreamingResponse(
        notification_stream(current_user["email"], last_event_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notification = db.scalar(
        select(Notification).where(
            Notification.notification_id == notification_id,
            Notification.recipient == current_user["email"],
        )
    )
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    db.commit()
    return NotificationResponse.model_validate(notification)
