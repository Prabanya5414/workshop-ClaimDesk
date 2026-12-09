
import os

SECRET_KEY = os.getenv(
    "CLAIMDESK_SECRET_KEY",
    "development-only-change-this-secret-key"
)

ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 30
