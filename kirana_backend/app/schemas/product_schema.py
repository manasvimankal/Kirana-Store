"""Product schemas."""

from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal


class ProductCreate(BaseModel):
    """Product creation request schema."""
    name: str = Field(..., min_length=1, max_length=150)
    category: Optional[str] = None
    selling_price: Decimal = Field(..., gt=0)
    cost_price: Decimal = Field(..., gt=0)
    stock_quantity: int = Field(default=0, ge=0)
    reorder_threshold: int = Field(default=10, ge=0)
    max_stock_level: int = Field(default=500, ge=0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "Basmati Rice",
                "category": "Grains",
                "selling_price": 50.00,
                "cost_price": 40.00,
                "stock_quantity": 100,
                "reorder_threshold": 10,
                "max_stock_level": 500
            }
        }


class ProductUpdate(BaseModel):
    """Product update request schema."""
    name: Optional[str] = None
    category: Optional[str] = None
    selling_price: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    stock_quantity: Optional[int] = None
    reorder_threshold: Optional[int] = None
    max_stock_level: Optional[int] = None
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    """Product response schema."""
    id: int
    name: str
    category: Optional[str]
    selling_price: Decimal
    cost_price: Decimal
    stock_quantity: int
    reorder_threshold: int
    max_stock_level: int
    is_active: bool
    
    class Config:
        from_attributes = True
