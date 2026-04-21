"""Coupon service with business logic."""

from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException, status

from app.models.coupon import Coupon
from app.models.coupon_usage import CouponUsage
from app.schemas.coupon_schema import CouponCreate, CouponUpdate


class CouponService:
    """Coupon service for coupon management."""
    
    @staticmethod
    async def create_coupon(req: CouponCreate, db: AsyncSession) -> Coupon:
        """
        Create new coupon (admin only).
        
        Args:
            req: Coupon creation request
            db: Database session
            
        Returns:
            Created coupon
        """
        # Check if code already exists
        result = await db.execute(
            select(Coupon).where(Coupon.code == req.code)
        )
        if result.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Coupon code '{req.code}' already exists"
            )
        
        coupon = Coupon(**req.model_dump())
        db.add(coupon)
        await db.commit()
        await db.refresh(coupon)
        return coupon
    
    @staticmethod
    async def update_coupon(coupon_id: int, req: CouponUpdate, db: AsyncSession) -> Coupon:
        """
        Update coupon (admin only).
        
        Args:
            coupon_id: Coupon ID
            req: Update request
            db: Database session
            
        Returns:
            Updated coupon
        """
        coupon = await db.get(Coupon, coupon_id)
        if not coupon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Coupon not found"
            )
        
        update_data = req.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(coupon, key, value)
        
        await db.commit()
        await db.refresh(coupon)
        return coupon
    
    @staticmethod
    async def delete_coupon(coupon_id: int, db: AsyncSession) -> dict:
        """
        Delete coupon (admin only) - soft delete.
        
        Args:
            coupon_id: Coupon ID
            db: Database session
            
        Returns:
            Success message
        """
        coupon = await db.get(Coupon, coupon_id)
        if not coupon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Coupon not found"
            )
        
        coupon.is_active = False
        await db.commit()
        return {"message": "Coupon deleted successfully"}
    
    @staticmethod
    async def validate_coupon(code: str, total_amount: Decimal, user_id: int, db: AsyncSession) -> dict:
        """
        Validate coupon for user and amount.
        
        Args:
            code: Coupon code
            total_amount: Total order amount
            user_id: User ID
            db: Database session
            
        Returns:
            Dictionary with validation result and discount amount
        """
        result = await db.execute(
            select(Coupon).where(Coupon.code == code)
        )
        coupon = result.scalars().first()
        
        if not coupon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Coupon code '{code}' not found"
            )
        
        if not coupon.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Coupon is no longer active"
            )
        
        if coupon.expiry_date < datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Coupon has expired"
            )
        
        if coupon.used_count >= coupon.usage_limit:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Coupon usage limit reached"
            )
        
        if total_amount < coupon.min_order_value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Minimum order value is ₹{coupon.min_order_value}"
            )
        
        # Check per-user limit
        from sqlalchemy import func
        usage_result = await db.execute(
            select(func.count(CouponUsage.id)).where(
                and_(
                    CouponUsage.coupon_id == coupon.id,
                    CouponUsage.user_id == user_id
                )
            )
        )
        user_usage_count = usage_result.scalar() or 0
        
        if user_usage_count >= coupon.per_user_limit:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already used this coupon maximum times"
            )
        
        # Calculate discount
        if coupon.discount_type == "percentage":
            discount = (total_amount * coupon.value) / 100
        else:  # fixed
            discount = coupon.value
        
        return {
            "valid": True,
            "coupon_id": coupon.id,
            "discount_amount": float(discount),
            "final_amount": float(total_amount - discount)
        }
    
    @staticmethod
    async def list_coupons(db: AsyncSession, active_only: bool = True) -> list:
        """
        List all coupons (active by default).
        
        Args:
            db: Database session
            active_only: Filter by active status
            
        Returns:
            List of coupons
        """
        if active_only:
            result = await db.execute(
                select(Coupon).where(Coupon.is_active == True)
            )
        else:
            result = await db.execute(select(Coupon))
        
        return result.scalars().all()
    
    @staticmethod
    async def get_coupon(coupon_id: int, db: AsyncSession) -> Coupon:
        """
        Get coupon by ID.
        
        Args:
            coupon_id: Coupon ID
            db: Database session
            
        Returns:
            Coupon or raises 404
        """
        coupon = await db.get(Coupon, coupon_id)
        if not coupon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Coupon not found"
            )
        return coupon
    
    @staticmethod
    async def get_usage_history(coupon_id: int, db: AsyncSession) -> list:
        """
        Get usage history for a coupon.
        
        Args:
            coupon_id: Coupon ID
            db: Database session
            
        Returns:
            List of coupon usages
        """
        result = await db.execute(
            select(CouponUsage).where(CouponUsage.coupon_id == coupon_id)
        )
        return result.scalars().all()
