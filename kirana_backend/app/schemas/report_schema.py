"""Report and dashboard schemas."""

from pydantic import BaseModel
from typing import List, Dict, Any


class DashboardSummary(BaseModel):
    """Dashboard summary schema."""
    total_orders: int
    total_revenue: float
    total_customers: int
    low_stock_count: int
    pending_reorders: int


class LowStockAlertResponse(BaseModel):
    """Low stock alert response schema."""
    product_id: int
    product_name: str
    current_stock: int
    reorder_threshold: int
    suggested_reorder_qty: int


class SalesReport(BaseModel):
    """Sales report schema."""
    date: str
    total_sales: float
    order_count: int
    average_order_value: float


class TopProduct(BaseModel):
    """Top product schema."""
    product_id: int
    product_name: str
    total_sold: int
    total_revenue: float


class CustomerInsight(BaseModel):
    """Customer insight schema."""
    customer_id: int
    customer_name: str
    total_purchases: int
    total_spent: float
    loyalty_points: int
