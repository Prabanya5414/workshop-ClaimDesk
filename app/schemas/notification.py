
from datetime import datetime

from pydantic import BaseModel


class NotificationResponse(BaseModel):
    notification_id: int
    recipient: str
    claim_id: int
    message: str
    created_at: datetime
    is_read: bool
