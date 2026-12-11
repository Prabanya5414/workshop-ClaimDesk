
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)
    role: Literal["EMPLOYEE", "MANAGER", "FINANCE"] = "EMPLOYEE"
    department: str = Field(default="General", min_length=1, max_length=100)
    invitation_code: str | None = Field(default=None, min_length=20, max_length=256)


class UserResponse(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    role: str
    department: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
