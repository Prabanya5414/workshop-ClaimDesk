
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notification_id: int
    recipient: str
    claim_id: int
    message: str
    created_at: datetime
    is_read: bool
