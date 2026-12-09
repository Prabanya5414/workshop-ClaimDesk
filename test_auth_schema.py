
from app.schemas.auth import UserRegister

user = UserRegister(
    name="Prabanya",
    email="prabanya@example.com",
    password="Password123"
)

print(user)
