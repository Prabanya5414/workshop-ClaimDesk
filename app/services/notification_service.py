
from datetime import datetime, timezone

from claims_domain.notifier import send_notification

import asyncio
import json

notification_subscribers = {}
# Temporary notification storage
notifications_db = []

next_notification_id = 1


async def create_notification(recipient: str, message: str, claim_id: int):
    global next_notification_id

    await send_notification(recipient, message)

    notification = {
        "notification_id": next_notification_id,
        "recipient": recipient,
        "claim_id": claim_id,
        "message": message,
        "created_at": datetime.now(timezone.utc),
        "is_read": False
    }

    notifications_db.append(notification)
    next_notification_id += 1

    # Send the notification to active SSE connections
    if recipient in notification_subscribers:
        for queue in notification_subscribers[recipient]:
            await queue.put(notification)

    return notification

def get_user_notifications(recipient: str):
    return [
        notification
        for notification in notifications_db
        if notification["recipient"] == recipient
    ]

async def notification_stream(recipient: str):

    queue = asyncio.Queue()

    if recipient not in notification_subscribers:
        notification_subscribers[recipient] = set()

    notification_subscribers[recipient].add(queue)

    try:
        while True:
            notification = await queue.get()

            yield f"data: {json.dumps({
                'notification_id': notification['notification_id'],
                'claim_id': notification['claim_id'],
                'message': notification['message'],
                'created_at': notification['created_at'].isoformat(),
                'is_read': notification['is_read']
            })}\n\n"

    finally:
        notification_subscribers[recipient].discard(queue)

        if not notification_subscribers[recipient]:
            del notification_subscribers[recipient]