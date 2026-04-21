"""Coupon schemas."""

from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from datetime import datetime


class CouponCreate(BaseModel):
    """Coupon creation request schema."""
    code: str = Field(..., min_length=1, max_length=50)
    discount_type: str = Field(..., pattern="^(percentage|fixed)$")
    value: Decimal = Field(..., gt=0)
    scope: str = Field(..., pattern="^(order|product)$")
    product_id: Optional[int] = None
    min_order_value: Decimal = Field(default=0, ge=0)
    usage_limit: int = Field(default=9999, ge=1)
    per_user_limit: int = Field(default=1, ge=1)
    expiry_date: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "code": "SAVE10",
                "discount_type": "percentage",
                "value": 10,
                "scope": "order",
                "min_order_value": 500,
                "usage_limit": 100,
                "per_user_limit": 1,
                "expiry_date": "2026-12-31T23:59:59"
            }
        }


class CouponUpdate(BaseModel):
    """Coupon update request schema."""
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    discount_type: Optional[str] = Field(None, pattern="^(percentage|fixed)$")
    value: Optional[Decimal] = Field(None, gt=0)
    scope: Optional[str] = Field(None, pattern="^(order|product)$")
    product_id: Optional[int] = None
    min_order_value: Optional[Decimal] = Field(None, ge=0)
    usage_limit: Optional[int] = Field(None, ge=1)
    per_user_limit: Optional[int] = Field(None, ge=1)
    expiry_date: Optional[datetime] = None
    is_active: Optional[bool] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "is_active": False,
                "usage_limit": 150,
                "expiry_date": "2026-12-31T23:59:59"
            }
        }


class CouponResponse(BaseModel):
    """Coupon response schema."""
    id: int
    code: str
    discount_type: str
    value: Decimal
    scope: str
    product_id: Optional[int]
    min_order_value: Decimal
    usage_limit: int
    used_count: int
    per_user_limit: int
    expiry_date: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


class CouponValidateRequest(BaseModel):
    """Coupon validation request schema."""
    code: str
    order_total: Optional[Decimal] = None
    product_id: Optional[int] = None


class CouponValidateResponse(BaseModel):
    """Coupon validation response schema."""
    valid: bool
    coupon: Optional[CouponResponse] = None
    error: Optional[str] = None
