from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.postgres import get_db_session
from app.repositories.user_repository import UserRepository
from app.services.user_service import UserService
from app.schemas.user import UserRegisterRequest, UserLoginRequest, UserResponse, TokenResponse, UserProfileUpdateRequest
from app.core.security import decode_access_token

router = APIRouter(prefix="/auth", tags=["User Authentication & Account Management"])
security = HTTPBearer()


def get_user_service(db: AsyncSession = Depends(get_db_session)) -> UserService:
    """Dependency injection factory for UserService"""
    repo = UserRepository(db)
    return UserService(repo)


def get_authenticated_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """Extract and validate user ID from Bearer token"""
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    return payload["sub"]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register New User Account",
    description="Registers a new user into PostgreSQL database with unique email constraint and encrypted password."
)
async def register_user(
    payload: UserRegisterRequest,
    user_service: UserService = Depends(get_user_service)
):
    return await user_service.register_user(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="User Login & Authentication",
    description="Authenticates user credentials against stored bcrypt password and returns a JWT access token."
)
async def login_user(
    payload: UserLoginRequest,
    user_service: UserService = Depends(get_user_service)
):
    return await user_service.authenticate_user(payload)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Authenticated User Profile",
    description="Fetches current logged-in user profile details using the Bearer JWT token."
)
async def get_current_user_profile(
    user_id: str = Depends(get_authenticated_user_id),
    user_service: UserService = Depends(get_user_service)
):
    return await user_service.get_user_by_id(user_id)


@router.patch(
    "/profile",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update User Profile Details",
    description="Updates non-email profile fields (first_name, last_name, phone, date_of_birth) for the authenticated user."
)
async def update_user_profile(
    payload: UserProfileUpdateRequest,
    user_id: str = Depends(get_authenticated_user_id),
    user_service: UserService = Depends(get_user_service)
):
    return await user_service.update_user_profile(user_id, payload)
