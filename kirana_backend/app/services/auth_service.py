"""Authentication service with business logic."""

from datetime import timedelta, datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.user import User
from app.models.customer import Customer
from app.models.session import Session
from app.schemas.auth_schema import RegisterRequest, LoginRequest, TokenResponse
from app.utils.password_handler import hash_password, verify_password
from app.utils.jwt_handler import create_access_token, create_refresh_token, decode_token
from app.config import settings


class AuthService:
    """Authentication service."""
    
    @staticmethod
    async def register(req: RegisterRequest, db: AsyncSession) -> dict:
        """
        Register a new user and create customer profile.
        
        Args:
            req: Registration request
            db: Database session
            
        Returns:
            Dictionary with user and customer info
        """
        # Check if phone already exists
        result = await db.execute(select(User).where(User.phone == req.phone))
        existing_user = result.scalars().first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Phone number already registered"
            )
        
        # Create user
        user = User(
            phone=req.phone,
            email=req.email,
            password_hash=hash_password(req.password),
            role="customer",
            is_active=True
        )
        
        db.add(user)
        await db.flush()  # Get user ID without commit
        
        # Create customer profile
        customer = Customer(
            user_id=user.id,
            name=req.name,
            loyalty_points=0
        )
        
        db.add(customer)
        await db.commit()
        
        return {
            "id": user.id,
            "phone": user.phone,
            "email": user.email,
            "role": user.role,
            "name": req.name
        }
    
    @staticmethod
    async def login(req: LoginRequest, db: AsyncSession) -> TokenResponse:
        """
        Authenticate user and generate tokens.
        
        Args:
            req: Login request
            db: Database session
            
        Returns:
            Token response with access and refresh tokens
        """
        # Find user by phone
        result = await db.execute(select(User).where(User.phone == req.phone))
        user = result.scalars().first()
        
        if not user or not verify_password(req.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid phone or password"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive"
            )
        
        # Create tokens
        access_token = create_access_token(
            data={"sub": str(user.id), "role": user.role, "phone": user.phone}
        )
        
        refresh_token = create_refresh_token(
            data={"sub": str(user.id), "role": user.role}
        )
        
        # Store refresh token in database
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_EXPIRE_DAYS
        )
        
        session = Session(
            user_id=user.id,
            refresh_token=refresh_token,
            expires_at=expires_at
        )
        
        db.add(session)
        await db.commit()
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60
        )
    
    @staticmethod
    async def refresh_token(refresh_token: str, db: AsyncSession) -> TokenResponse:
        """
        Refresh access token using refresh token.
        
        Args:
            refresh_token: Refresh token
            db: Database session
            
        Returns:
            New token response
        """
        # Verify refresh token
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        user_id = int(payload.get("sub"))
        
        # Verify token exists in database
        result = await db.execute(
            select(Session).where(
                (Session.user_id == user_id) &
                (Session.refresh_token == refresh_token) &
                (Session.expires_at > datetime.now(timezone.utc))
            )
        )
        session = result.scalars().first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired or invalid"
            )
        
        # Get user for role
        user = await db.get(User, user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Create new access token
        new_access_token = create_access_token(
            data={"sub": str(user.id), "role": user.role, "phone": user.phone}
        )
        
        return TokenResponse(
            access_token=new_access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60
        )
    
    @staticmethod
    async def logout(user_id: int, db: AsyncSession) -> dict:
        """
        Logout user by removing all sessions.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Success message
        """
        from sqlalchemy import delete
        await db.execute(
            delete(Session).where(Session.user_id == user_id)
        )
        await db.commit()
        
        return {"message": "Logged out successfully"}
