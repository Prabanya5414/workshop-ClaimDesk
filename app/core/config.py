
import os

SECRET_KEY = os.getenv("CLAIMDESK_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("CLAIMDESK_SECRET_KEY must be configured")
if len(SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError("CLAIMDESK_SECRET_KEY must contain at least 32 bytes")

ALGORITHM = "HS256"

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("CLAIMDESK_ACCESS_TOKEN_EXPIRE_MINUTES", "480")
    )
except ValueError as error:
    raise RuntimeError(
        "CLAIMDESK_ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer"
    ) from error
if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError(
        "CLAIMDESK_ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer"
    )
