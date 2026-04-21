"""Coupon endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal

from app.database import get_db
from app.middleware.auth import get_current_user, get_admin_user
from app.models.user import User
from app.services.coupon_service import CouponService
from app.schemas.coupon_schema import CouponCreate, CouponUpdate

router = APIRouter(prefix="/api/coupons", tags=["coupons"])


@router.get("", response_model=dict)
async def list_coupons(
    admin: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all coupons.
    
    Args:
        admin: Whether to show inactive coupons (admin only)
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    if admin and current_user.role != "admin":
        admin = False
    
    coupons = await CouponService.list_coupons(db, active_only=(not admin))
    
    data = [
        {
            "id": coupon.id,
            "code": coupon.code,
            "discount_type": coupon.discount_type,
            "value": float(coupon.value),
            "min_order_value": float(coupon.min_order_value),
            "is_active": coupon.is_active
        }
        for coupon in coupons
    ]
    
    return {
        "status": "success",
        "data": data,
        "message": f"Retrieved {len(coupons)} coupons"
    }


@router.get("/{coupon_id}", response_model=dict)
async def get_coupon(
    coupon_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get coupon details.
    
    Args:
        coupon_id: Coupon ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    coupon = await CouponService.get_coupon(coupon_id, db)
    
    return {
        "status": "success",
        "data": {
            "id": coupon.id,
            "code": coupon.code,
            "discount_type": coupon.discount_type,
            "value": float(coupon.value),
            "min_order_value": float(coupon.min_order_value),
            "usage_limit": coupon.usage_limit,
            "used_count": coupon.used_count,
            "per_user_limit": coupon.per_user_limit,
            "expiry_date": str(coupon.expiry_date),
            "is_active": coupon.is_active
        },
        "message": "Coupon retrieved successfully"
    }


@router.post("/validate", response_model=dict)
async def validate_coupon(
    code: str = Query(...),
    amount: Decimal = Query(..., ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Validate coupon for user and amount.
    
    Args:
        code: Coupon code
        amount: Total order amount
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with discount details
    """
    result = await CouponService.validate_coupon(code, amount, current_user.id, db)
    
    return {
        "status": "success",
        "data": result,
        "message": "Coupon is valid"
    }


@router.post("", response_model=dict, status_code=201)
async def create_coupon(
    req: CouponCreate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create new coupon (admin only).
    
    Args:
        req: Coupon creation request
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    coupon = await CouponService.create_coupon(req, db)
    
    return {
        "status": "success",
        "data": {
            "id": coupon.id,
            "code": coupon.code
        },
        "message": "Coupon created successfully"
    }


@router.put("/{coupon_id}", response_model=dict)
async def update_coupon(
    coupon_id: int,
    req: CouponUpdate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update coupon (admin only).
    
    Args:
        coupon_id: Coupon ID
        req: Update request
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    coupon = await CouponService.update_coupon(coupon_id, req, db)
    
    return {
        "status": "success",
        "data": {
            "id": coupon.id,
            "code": coupon.code
        },
        "message": "Coupon updated successfully"
    }


@router.delete("/{coupon_id}", response_model=dict)
async def delete_coupon(
    coupon_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete coupon (admin only) - soft delete.
    
    Args:
        coupon_id: Coupon ID
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await CouponService.delete_coupon(coupon_id, db)
    
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.get("/{coupon_id}/usage-history", response_model=dict)
async def get_usage_history(
    coupon_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get coupon usage history (admin only).
    
    Args:
        coupon_id: Coupon ID
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    usages = await CouponService.get_usage_history(coupon_id, db)
    
    data = [
        {
            "coupon_id": usage.coupon_id,
            "user_id": usage.user_id,
            "order_id": usage.order_id,
            "used_at": str(usage.used_at)
        }
        for usage in usages
    ]
    
    return {
        "status": "success",
        "data": data,
        "message": f"Retrieved {len(usages)} coupon usages"
    }
