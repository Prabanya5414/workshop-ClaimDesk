
import jwt

from app.core.security import create_access_token
from app.core.config import SECRET_KEY, ALGORITHM
from app.core.security import verify_access_token   
# User information
user_data = {
    "sub": "prabanya@example.com",
    "role": "EMPLOYEE"
}

# Generate JWT
token = create_access_token(user_data)

print("Generated JWT:")
print(token)

# Decode JWT
decoded_token = jwt.decode(
    token,
    SECRET_KEY,
    algorithms=[ALGORITHM]
)
decoded_payload = verify_access_token(token)

print("\nVerified Token Payload:")
print(decoded_payload)
print("\nDecoded JWT:")
print(decoded_token)

print("\nUser Email:", decoded_token["sub"])
print("User Role:", decoded_token["role"])
