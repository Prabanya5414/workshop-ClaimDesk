import asyncio


async def send_notification(recipient: str, message: str):
    print(f"Notification sent to: {recipient}")
    print(f"Message: {message}")

    await asyncio.sleep(1)

    return True