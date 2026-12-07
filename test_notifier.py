import asyncio
from claims_domain.notifier import send_notification


async def main():
    result = await send_notification(
        "prabanyakaruppasamy@gmail.com",
        "Your claim has been submitted successfully."
    )

    print("Notification status:", result)


asyncio.run(main())