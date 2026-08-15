from datetime import date, datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class UserRegisterRequest(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100, json_schema_extra={"example": "Jane"})
    last_name: str = Field(..., min_length=1, max_length=100, json_schema_extra={"example": "Doe"})
    email: EmailStr = Field(..., json_schema_extra={"example": "jane.doe@example.com"})
    date_of_birth: date | None = Field(default=None, json_schema_extra={"example": "1995-05-15"})
    phone: str | None = Field(default=None, json_schema_extra={"example": "+1234567890"})
    password: str = Field(..., min_length=6, json_schema_extra={"example": "SecurePassword123!"})


class UserLoginRequest(BaseModel):
    email: EmailStr = Field(..., json_schema_extra={"example": "jane.doe@example.com"})
    password: str = Field(..., json_schema_extra={"example": "SecurePassword123!"})


class UserProfileUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100, json_schema_extra={"example": "Jane"})
    last_name: str | None = Field(default=None, min_length=1, max_length=100, json_schema_extra={"example": "Smith"})
    phone: str | None = Field(default=None, max_length=50, json_schema_extra={"example": "+1234567890"})
    date_of_birth: date | None = Field(default=None, json_schema_extra={"example": "1995-05-15"})


class UserResponse(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: str
    role: str = "user"
    date_of_birth: date | None = None
    phone: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
