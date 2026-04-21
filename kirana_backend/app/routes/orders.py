"""Order endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user, get_admin_user
from app.models.user import User
from app.services.order_service import OrderService
from app.services.report_service import ReportService
from app.schemas.order_schema import OrderCreateRequest, OrderStatusUpdate

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", response_model=dict, status_code=201)
async def create_order(
    req: OrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create order with 13-step atomic transaction.
    
    Args:
        req: Order creation request
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with created order
    """
    order = await OrderService.create_order(current_user.id, req, db)
    
    return {
        "status": "success",
        "data": {
            "id": order.id,
            "user_id": order.user_id,
            "total_amount": float(order.total_amount),
            "discount_amount": float(order.discount_amount),
            "final_amount": float(order.final_amount),
            "status": order.status,
            "created_at": str(order.created_at)
        },
        "message": "Order created successfully"
    }


@router.get("", response_model=dict)
async def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List orders (customer: own orders, admin: all orders).
    
    Args:
        skip: Pagination offset
        limit: Pagination limit
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with orders list
    """
    is_admin = current_user.role == "admin"
    orders = await OrderService.get_orders(current_user.id, db, admin=is_admin)
    
    # Apply pagination
    orders = orders[skip:skip+limit]
    
    data = [
        {
            "id": order.id,
            "total_amount": float(order.total_amount),
            "final_amount": float(order.final_amount),
            "status": order.status,
            "created_at": str(order.created_at)
        }
        for order in orders
    ]
    
    return {
        "status": "success",
        "data": data,
        "message": "Orders retrieved successfully"
    }


@router.get("/{order_id}", response_model=dict)
async def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get order details by ID.
    
    Args:
        order_id: Order ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with order details
    """
    is_admin = current_user.role == "admin"
    order = await OrderService.get_order(order_id, current_user.id, db, admin=is_admin)
    
    # Prepare order items data
    items_data = [
        {
            "product_id": item.product_id,
            "quantity": item.quantity,
            "price_at_purchase": float(item.price_at_purchase)
        }
        for item in order.items
    ]
    
    return {
        "status": "success",
        "data": {
            "id": order.id,
            "user_id": order.user_id,
            "total_amount": float(order.total_amount),
            "discount_amount": float(order.discount_amount),
            "final_amount": float(order.final_amount),
            "status": order.status,
            "items": items_data,
            "created_at": str(order.created_at)
        },
        "message": "Order retrieved successfully"
    }


@router.put("/{order_id}/status", response_model=dict)
async def update_order_status(
    order_id: int,
    req: OrderStatusUpdate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update order status (admin only).
    
    Args:
        order_id: Order ID
        req: Status update request
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    order = await OrderService.update_order_status(order_id, req.status, db)
    
    return {
        "status": "success",
        "data": {
            "id": order.id,
            "status": order.status
        },
        "message": "Order status updated successfully"
    }


@router.get("/sales/daily", response_model=dict)
async def get_daily_sales(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get daily sales report.
    
    Args:
        days: Number of days to include
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message} with daily sales
    """
    sales = await ReportService.get_daily_sales(num_days=days, db=db)
    
    return {
        "status": "success",
        "data": sales,
        "message": "Daily sales report retrieved successfully"
    }


@router.get("/sales/weekly", response_model=dict)
async def get_weekly_sales(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get weekly sales summary.
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    dashboard = await ReportService.get_sales_dashboard(db)
    
    return {
        "status": "success",
        "data": dashboard["week"],
        "message": "Weekly sales retrieved successfully"
    }


@router.get("/sales/monthly", response_model=dict)
async def get_monthly_sales(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get monthly sales summary.
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    dashboard = await ReportService.get_sales_dashboard(db)
    
    return {
        "status": "success",
        "data": dashboard["month"],
        "message": "Monthly sales retrieved successfully"
    }
