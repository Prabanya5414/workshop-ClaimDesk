
from app.core.security import hash_password
from app.core.security import verify_password

# Temporary in-memory user storage
users_db = {}

# User ID generator
next_user_id = 1


def register_user(user_data):
    global next_user_id

    # Check whether email already exists
    for user in users_db.values():
        if user["email"] == user_data.email:
            return None

    # Hash the password before storing it
    hashed_password = hash_password(user_data.password)

    user = {
        "user_id": next_user_id,
        "name": user_data.name,
        "email": user_data.email,
        "hashed_password": hashed_password,
        "role": "EMPLOYEE"
    }

    users_db[next_user_id] = user
    next_user_id += 1

    return user

def authenticate_user(email: str, password: str):
    # Find user by email
    for user in users_db.values():
        if user["email"] == email:

            # Verify entered password against stored hash
            if verify_password(
                password,
                user["hashed_password"]
            ):
                return user

            return None

    return None
