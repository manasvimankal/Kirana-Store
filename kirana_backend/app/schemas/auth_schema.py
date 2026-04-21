"""Authentication request/response schemas."""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional


class RegisterRequest(BaseModel):
    """User registration request schema."""
    phone: str = Field(..., min_length=10, max_length=15)
    email: Optional[EmailStr] = None
    password: str = Field(..., min_length=8)
    name: str = Field(..., min_length=1, max_length=100)
    
    class Config:
        json_schema_extra = {
            "example": {
                "phone": "9876543210",
                "email": "user@example.com",
                "password": "securepassword123",
                "name": "John Doe"
            }
        }


class LoginRequest(BaseModel):
    """User login request schema."""
    phone: str = Field(..., min_length=10, max_length=15)
    password: str = Field(..., min_length=8)
    
    class Config:
        json_schema_extra = {
            "example": {
                "phone": "9876543210",
                "password": "securepassword123"
            }
        }


class TokenResponse(BaseModel):
    """Token response schema."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""
    refresh_token: str


class UserResponse(BaseModel):
    """User response schema."""
    id: int
    phone: str
    email: Optional[str]
    role: str
    is_active: bool
    
    class Config:
        from_attributes = True
