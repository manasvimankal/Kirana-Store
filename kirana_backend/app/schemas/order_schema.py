"""Order schemas."""

from pydantic import BaseModel, Field
from typing import List, Optional
from decimal import Decimal
from datetime import datetime


class OrderItemRequest(BaseModel):
    """Order item request schema."""
    product_id: int
    quantity: int = Field(..., ge=1)


class OrderCreateRequest(BaseModel):
    """Order creation request schema."""
    items: List[OrderItemRequest]
    coupon_code: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "items": [
                    {"product_id": 1, "quantity": 2},
                    {"product_id": 3, "quantity": 1}
                ],
                "coupon_code": "SAVE10"
            }
        }


class OrderItemResponse(BaseModel):
    """Order item response schema."""
    product_id: int
    quantity: int
    price_at_purchase: Decimal
    
    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    """Order response schema."""
    id: int
    user_id: int
    total_amount: Decimal
    discount_amount: Decimal
    final_amount: Decimal
    status: str
    created_at: datetime
    items: List[OrderItemResponse]
    
    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    """Order status update schema."""
    status: str = Field(..., pattern="^(pending|confirmed|cancelled|completed)$")
