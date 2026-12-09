
from fastapi import APIRouter, HTTPException, status

from app.schemas.auth import UserRegister, UserResponse
from app.services.auth_service import register_user
from app.schemas.auth import UserRegister, UserResponse, UserLogin, TokenResponse
from app.services.auth_service import register_user, authenticate_user
from app.core.security import create_access_token
from fastapi import Depends
from app.core.dependencies import get_current_user
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
async def register(user_data: UserRegister):

    user = register_user(user_data)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    return UserResponse(
        user_id=user["user_id"],
        name=user["name"],
        email=user["email"],
        role=user["role"]
    )


@router.post(
    "/login",
    response_model=TokenResponse
)
async def login(user_data: UserLogin):

    user = authenticate_user(
        user_data.email,
        user_data.password
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={
            "sub": str(user["user_id"]),
            "email": user["email"],
            "role": user["role"]
        }
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer"
    )

@router.get(
    "/me",
    response_model=UserResponse
)
async def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return UserResponse(
        user_id=current_user["user_id"],
        name=current_user["name"],
        email=current_user["email"],
        role=current_user["role"]
    )
