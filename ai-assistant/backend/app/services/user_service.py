from fastapi import HTTPException, status
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserRegisterRequest, UserLoginRequest, UserResponse, TokenResponse, UserProfileUpdateRequest
from app.models.user import User
from app.core.security import hash_password, verify_password, create_access_token


class UserService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    async def register_user(self, req: UserRegisterRequest) -> UserResponse:
        """Business logic for user registration with duplicate email validation"""
        existing_user = await self.user_repo.get_by_email(req.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email is already registered."
            )

        hashed_pwd = hash_password(req.password)
        new_user = User(
            email=req.email.lower(),
            hashed_password=hashed_pwd,
            first_name=req.first_name,
            last_name=req.last_name,
            date_of_birth=req.date_of_birth,
            phone=req.phone
        )

        saved_user = await self.user_repo.create(new_user)
        return UserResponse.model_validate(saved_user)

    async def authenticate_user(self, req: UserLoginRequest) -> TokenResponse:
        """Business logic for credential validation and JWT generation"""
        user = await self.user_repo.get_by_email(req.email)
        if not user or not verify_password(req.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"}
            )

        token = create_access_token(user_id=user.id, email=user.email)
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            user=UserResponse.model_validate(user)
        )

    async def get_user_by_id(self, user_id: str) -> UserResponse:
        """Retrieve user profile by ID"""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )
        return UserResponse.model_validate(user)

    async def update_user_profile(self, user_id: str, req: UserProfileUpdateRequest) -> UserResponse:
        """Update non-email fields (first_name, last_name, phone, date_of_birth) for a user"""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found."
            )

        if req.first_name is not None:
            user.first_name = req.first_name.strip()
        if req.last_name is not None:
            user.last_name = req.last_name.strip()
        if req.phone is not None:
            user.phone = req.phone.strip() if req.phone else None
        if req.date_of_birth is not None:
            user.date_of_birth = req.date_of_birth

        updated_user = await self.user_repo.update(user)
        return UserResponse.model_validate(updated_user)
