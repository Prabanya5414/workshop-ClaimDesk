
from app.services.auth_service import users_db
from app.core.security import hash_password


def seed_test_users():
    users_db[100] = {
        "user_id": 100,
        "name": "Test Manager",
        "email": "manager@claimdesk.com",
        "hashed_password": hash_password("Manager@123"),
        "role": "MANAGER"
    }

    users_db[101] = {
        "user_id": 101,
        "name": "Test Finance",
        "email": "finance@claimdesk.com",
        "hashed_password": hash_password("Finance@123"),
        "role": "FINANCE"
    }

    print("Test Manager and Finance users created!")
