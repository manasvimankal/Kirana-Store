"""Cart schemas."""

from pydantic import BaseModel, Field
from typing import List, Optional
from decimal import Decimal


class CartItemAdd(BaseModel):
    """Add item to cart request schema."""
    product_id: int
    quantity: int = Field(..., ge=1)


class CartItemUpdate(BaseModel):
    """Update cart item quantity request schema."""
    quantity: int = Field(..., ge=1)


class CartItemResponse(BaseModel):
    """Cart item response schema."""
    id: int
    product_id: int
    quantity: int
    
    class Config:
        from_attributes = True


class CartResponse(BaseModel):
    """Cart response schema."""
    id: int
    user_id: int
    status: str
    items: List[CartItemResponse]
    
    class Config:
        from_attributes = True


class ApplyCouponRequest(BaseModel):
    """Apply coupon to cart request schema."""
    coupon_code: str
