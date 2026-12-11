import asyncio
import json
from collections.abc import AsyncIterator

from sqlalchemy import select

from app.db.models import Notification
from app.db.session import SessionLocal


def get_user_notifications(recipient: str) -> list[dict]:
    with SessionLocal() as db:
        notifications = db.scalars(
            select(Notification)
            .where(Notification.recipient == recipient)
            .order_by(Notification.notification_id)
        ).all()
        return [
            {
                "notification_id": item.notification_id,
                "recipient": item.recipient,
                "claim_id": item.claim_id,
                "message": item.message,
                "created_at": item.created_at,
                "is_read": item.is_read,
            }
            for item in notifications
        ]


async def notification_stream(
    recipient: str,
    last_event_id: int = 0,
) -> AsyncIterator[str]:
    # Flush the connection immediately, even when there are no pending events.
    # Proxies may otherwise withhold headers until the first keep-alive.
    yield ": connected\n\n"
    last_notification_id = last_event_id
    keepalive_count = 0

    while True:
        with SessionLocal() as db:
            notifications = db.scalars(
                select(Notification)
                .where(
                    Notification.recipient == recipient,
                    Notification.notification_id > last_notification_id,
                )
                .order_by(Notification.notification_id)
                .limit(100)
            ).all()

            events = [
                {
                    "notification_id": item.notification_id,
                    "claim_id": item.claim_id,
                    "message": item.message,
                    "created_at": item.created_at.isoformat(),
                    "is_read": item.is_read,
                }
                for item in notifications
            ]

        if events:
            for notification in events:
                last_notification_id = notification["notification_id"]
                yield (
                    f"id: {last_notification_id}\n"
                    f"data: {json.dumps(notification)}\n\n"
                )
            keepalive_count = 0
        else:
            keepalive_count += 1
            if keepalive_count >= 15:
                yield ": keep-alive\n\n"
                keepalive_count = 0
            await asyncio.sleep(1)
