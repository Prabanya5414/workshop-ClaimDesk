import asyncio

from claims_domain.notifier import send_notification


async def main():
    result = await send_notification(
        "employee@example.com",
        "Your claim has been approved.",
    )
    print("Notification delivered:", result)


asyncio.run(main())
