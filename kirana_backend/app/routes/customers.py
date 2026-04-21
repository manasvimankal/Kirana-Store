"""Customer endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user, get_admin_user
from app.models.user import User
from app.services.customer_service import CustomerService
from app.schemas.customer_schema import CustomerUpdate

router = APIRouter(prefix="/api/customers", tags=["customers"])


@router.get("", response_model=dict)
async def list_customers(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all customers (admin only).
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    from sqlalchemy import select
    from app.models.customer import Customer
    
    result = await db.execute(select(Customer))
    customers = result.scalars().all()
    
    data = [
        {
            "id": customer.id,
            "name": customer.name,
            "loyalty_points": customer.loyalty_points,
            "created_at": str(customer.created_at)
        }
        for customer in customers
    ]
    
    return {
        "status": "success",
        "data": data,
        "message": f"Retrieved {len(customers)} customers"
    }


@router.get("/profile", response_model=dict)
async def get_customer_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get customer's own profile.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message} with profile details
    """
    profile = await CustomerService.get_customer_profile(current_user.id, db)
    
    return {
        "status": "success",
        "data": profile,
        "message": "Profile retrieved successfully"
    }


@router.put("/profile", response_model=dict)
async def update_customer_profile(
    req: CustomerUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update customer profile.
    
    Args:
        req: Update request
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    customer = await CustomerService.update_customer(current_user.id, req, db)
    
    return {
        "status": "success",
        "data": {
            "id": customer.id,
            "name": customer.name
        },
        "message": "Profile updated successfully"
    }


@router.get("/purchase-history", response_model=dict)
async def get_purchase_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get customer's purchase history.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    orders = await CustomerService.get_purchase_history(current_user.id, db)
    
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
        "message": f"Retrieved {len(orders)} orders"
    }


@router.get("/loyalty-balance", response_model=dict)
async def get_loyalty_balance(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get customer's loyalty points balance.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    loyalty = await CustomerService.get_loyalty_balance(current_user.id, db)
    
    return {
        "status": "success",
        "data": loyalty,
        "message": "Loyalty balance retrieved successfully"
    }


@router.post("/redeem-points", response_model=dict)
async def redeem_loyalty_points(
    points: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Redeem loyalty points for discount.
    
    Args:
        points: Points to redeem
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await CustomerService.redeem_loyalty_points(current_user.id, points, db)
    
    return {
        "status": "success",
        "data": result,
        "message": "Points redeemed successfully"
    }
