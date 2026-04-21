"""Authentication endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.auth_service import AuthService
from app.schemas.auth_schema import RegisterRequest, LoginRequest, RefreshTokenRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=dict, status_code=201)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Register a new user.
    
    Args:
        req: Registration request
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await AuthService.register(req, db)
    return {
        "status": "success",
        "data": result,
        "message": "User registered successfully"
    }


@router.post("/login", response_model=dict)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """
    Login user and get tokens.
    
    Args:
        req: Login request
        db: Database session
        
    Returns:
        {status, data, message} with access and refresh tokens
    """
    token_response = await AuthService.login(req, db)
    return {
        "status": "success",
        "data": {
            "access_token": token_response.access_token,
            "refresh_token": token_response.refresh_token,
            "token_type": token_response.token_type,
            "expires_in": token_response.expires_in
        },
        "message": "Login successful"
    }


@router.post("/refresh")
async def refresh(req: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    """
    Refresh access token using refresh token.
    
    Args:
        req: Refresh token request
        db: Database session
        
    Returns:
        {status, data, message} with new access token
    """
    token_response = await AuthService.refresh_token(req.refresh_token, db)
    return {
        "status": "success",
        "data": {
            "access_token": token_response.access_token,
            "refresh_token": token_response.refresh_token,
            "token_type": token_response.token_type,
            "expires_in": token_response.expires_in
        },
        "message": "Token refreshed successfully"
    }


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await AuthService.logout(current_user.id, db)
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.get("/me", response_model=dict)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current user info.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        {status, data, message} with user details
    """
    return {
        "status": "success",
        "data": {
            "id": current_user.id,
            "phone": current_user.phone,
            "email": current_user.email,
            "role": current_user.role,
            "is_active": current_user.is_active
        },
        "message": "User info retrieved successfully"
    }
