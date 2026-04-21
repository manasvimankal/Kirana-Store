"""Report and analytics endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_admin_user
from app.models.user import User
from app.services.report_service import ReportService
from app.services.inventory_service import InventoryService

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/dashboard", response_model=dict)
async def get_sales_dashboard(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get sales dashboard summary.
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message} with sales metrics
    """
    dashboard = await ReportService.get_sales_dashboard(db)
    
    return {
        "status": "success",
        "data": dashboard,
        "message": "Dashboard retrieved successfully"
    }


@router.get("/inventory", response_model=dict)
async def get_inventory_report(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get inventory status report.
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    report = await ReportService.get_inventory_report(db)
    
    return {
        "status": "success",
        "data": report,
        "message": "Inventory report retrieved successfully"
    }


@router.get("/alerts", response_model=dict)
async def get_alerts_report(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get active alerts report.
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    report = await ReportService.get_alerts_report(db)
    
    return {
        "status": "success",
        "data": report,
        "message": "Alerts report retrieved successfully"
    }


@router.get("/top-products", response_model=dict)
async def get_top_products(
    limit: int = 10,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get top selling products.
    
    Args:
        limit: Number of products to return
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    products = await ReportService.get_top_products(limit=limit, db=db)
    
    return {
        "status": "success",
        "data": products,
        "message": f"Retrieved top {limit} products"
    }


@router.get("/loyalty", response_model=dict)
async def get_customer_insights(
    limit: int = 10,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get customer insights and loyalty report.
    
    Args:
        limit: Number of top customers to include
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    insights = await ReportService.get_customer_insights(limit=limit, db=db)
    
    return {
        "status": "success",
        "data": insights,
        "message": "Customer insights retrieved successfully"
    }


@router.get("/daily-sales", response_model=dict)
async def get_daily_sales(
    days: int = 30,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get daily sales breakdown.
    
    Args:
        days: Number of days to include
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    sales = await ReportService.get_daily_sales(num_days=days, db=db)
    
    return {
        "status": "success",
        "data": sales,
        "message": f"Retrieved {len(sales)} days of sales data"
    }
