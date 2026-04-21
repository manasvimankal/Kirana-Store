"""User schemas."""

from pydantic import BaseModel, EmailStr
from typing import Optional


class UserProfileResponse(BaseModel):
    """User profile response schema."""
    id: int
    phone: str
    email: Optional[str]
    role: str
    is_active: bool
    
    class Config:
        from_attributes = True
