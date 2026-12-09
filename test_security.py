
from app.core.security import hash_password, verify_password

password = "MyPassword123"

# Hash the password
hashed = hash_password(password)

print("Original password:", password)
print("Hashed password:", hashed)

# Verify correct password
print("Correct password:", verify_password(password, hashed))

# Verify incorrect password
print("Wrong password:", verify_password("WrongPassword", hashed))
