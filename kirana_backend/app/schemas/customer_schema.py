"""Customer schemas."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CustomerResponse(BaseModel):
    """Customer response schema."""
    user_id: int
    name: str
    loyalty_points: int
    
    class Config:
        from_attributes = True


class CustomerUpdateRequest(BaseModel):
    """Customer update request schema."""
    name: Optional[str] = None


# Alias for compatibility
CustomerUpdate = CustomerUpdateRequest


class CustomerPurchaseHistory(BaseModel):
    """Customer purchase history item."""
    order_id: int
    total_amount: float
    created_at: datetime
    
    class Config:
        from_attributes = True
