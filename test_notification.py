import asyncio

from app.services.notification_service import (
    create_notification,
    notification_subscribers
)


async def main():
    recipient = "employee@example.com"

    queue = asyncio.Queue()

    notification_subscribers[recipient] = {queue}

    await create_notification(
        recipient=recipient,
        message="Your claim has been approved!",
        claim_id=1
    )

    received_notification = await queue.get()

    print("\nSSE notification received:")
    print(received_notification)


asyncio.run(main())