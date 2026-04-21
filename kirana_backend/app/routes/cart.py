"""Shopping cart endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.services.cart_service import CartService
from app.services.coupon_service import CouponService
from app.schemas.cart_schema import CartItemAdd, CartItemUpdate

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("", response_model=dict)
async def get_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's shopping cart.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with cart details
    """
    cart = await CartService.get_cart(current_user.id, db)
    
    return {
        "status": "success",
        "data": cart,
        "message": "Cart retrieved successfully"
    }


@router.post("/add", response_model=dict)
async def add_to_cart(
    req: CartItemAdd,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Add item to cart.
    
    Args:
        req: Add item request
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await CartService.add_to_cart(current_user.id, req, db)
    
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.put("/items/{item_id}", response_model=dict)
async def update_cart_item(
    item_id: int,
    req: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update cart item quantity.
    
    Args:
        item_id: Cart item ID
        req: Update request
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await CartService.update_cart_item(current_user.id, item_id, req, db)
    
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.delete("/items/{item_id}", response_model=dict)
async def remove_from_cart(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove item from cart.
    
    Args:
        item_id: Cart item ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await CartService.remove_from_cart(current_user.id, item_id, db)
    
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.delete("", response_model=dict)
async def clear_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Clear entire cart.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await CartService.clear_cart(current_user.id, db)
    
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.post("/apply-coupon", response_model=dict)
async def apply_coupon(
    coupon_code: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Apply coupon to cart.
    
    Args:
        coupon_code: Coupon code
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with discount details
    """
    # Get cart and calculate total
    cart = await CartService.get_cart(current_user.id, db)
    total_amount = cart["total"]
    
    from decimal import Decimal
    # Validate coupon
    result = await CouponService.validate_coupon(
        coupon_code,
        Decimal(str(total_amount)),
        current_user.id,
        db
    )
    
    return {
        "status": "success",
        "data": result,
        "message": "Coupon applied successfully"
    }
