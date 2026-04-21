"""Reorder schemas."""

from pydantic import BaseModel, Field
from typing import List
from datetime import datetime


class ReorderItem(BaseModel):
    """Reorder item."""
    product_id: int
    quantity: int = Field(..., ge=1)


class ReorderGenerateResponse(BaseModel):
    """Reorder list generation response."""
    items: List[ReorderItem]
    total_items: int


class ReorderHistoryItem(BaseModel):
    """Reorder history item."""
    id: int
    product_id: int
    quantity: int
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class BulkReorderImportRequest(BaseModel):
    """Bulk reorder import request."""
    csv_content: str = Field(..., description="CSV content with product_id and quantity columns")
