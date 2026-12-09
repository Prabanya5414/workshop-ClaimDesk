
from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.notification import NotificationResponse
from app.services.notification_service import get_user_notifications
from fastapi.responses import StreamingResponse
from app.services.notification_service import notification_stream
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
    current_user: dict = Depends(get_current_user)
):
    return StreamingResponse(
        notification_stream(current_user["email"]),
        media_type="text/event-stream"
    )