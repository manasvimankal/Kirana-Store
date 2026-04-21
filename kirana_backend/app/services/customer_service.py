"""Customer service with business logic."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.customer import Customer
from app.models.order import Order
from app.models.loyalty_transaction import LoyaltyTransaction
from app.schemas.customer_schema import CustomerUpdate


class CustomerService:
    """Customer service for customer management."""
    
    @staticmethod
    async def get_customer(customer_id: int, db: AsyncSession) -> Customer:
        """
        Get customer by ID.
        
        Args:
            customer_id: Customer ID
            db: Database session
            
        Returns:
            Customer or raises 404
        """
        customer = await db.get(Customer, customer_id)
        if not customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Customer not found"
            )
        return customer
    
    @staticmethod
    async def get_customer_profile(user_id: int, db: AsyncSession) -> dict:
        """
        Get customer profile.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Dictionary with customer details
        """
        customer = await CustomerService.get_customer(user_id, db)
        
        return {
            "id": customer.id,
            "name": customer.name,
            "loyalty_points": customer.loyalty_points,
            "created_at": customer.created_at
        }
    
    @staticmethod
    async def update_customer(customer_id: int, req: CustomerUpdate, db: AsyncSession) -> Customer:
        """
        Update customer profile.
        
        Args:
            customer_id: Customer ID
            req: Update request
            db: Database session
            
        Returns:
            Updated customer
        """
        customer = await CustomerService.get_customer(customer_id, db)
        
        update_data = req.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(customer, key, value)
        
        await db.commit()
        await db.refresh(customer)
        return customer
    
    @staticmethod
    async def get_purchase_history(customer_id: int, db: AsyncSession) -> list:
        """
        Get customer purchase history.
        
        Args:
            customer_id: Customer ID
            db: Database session
            
        Returns:
            List of orders with details
        """
        result = await db.execute(
            select(Order).where(Order.user_id == customer_id).order_by(Order.created_at.desc())
        )
        orders = result.scalars().all()
        
        return orders
    
    @staticmethod
    async def get_loyalty_balance(customer_id: int, db: AsyncSession) -> dict:
        """
        Get customer loyalty points balance.
        
        Args:
            customer_id: Customer ID
            db: Database session
            
        Returns:
            Dictionary with loyalty details
        """
        customer = await CustomerService.get_customer(customer_id, db)
        
        # Get transaction history
        result = await db.execute(
            select(LoyaltyTransaction).where(LoyaltyTransaction.customer_id == customer_id)
        )
        transactions = result.scalars().all()
        
        return {
            "current_balance": customer.loyalty_points,
            "redemption_value": customer.loyalty_points * 0.5,  # 1 point = ₹0.5 or 50 points = ₹50
            "transaction_count": len(transactions)
        }
    
    @staticmethod
    async def redeem_loyalty_points(
        customer_id: int,
        points_to_redeem: int,
        db: AsyncSession
    ) -> dict:
        """
        Redeem loyalty points.
        
        Args:
            customer_id: Customer ID
            points_to_redeem: Points to redeem
            db: Database session
            
        Returns:
            Dictionary with redemption details
        """
        customer = await CustomerService.get_customer(customer_id, db)
        
        if customer.loyalty_points < points_to_redeem:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient loyalty points. You have {customer.loyalty_points} points"
            )
        
        # Reduce points
        customer.loyalty_points -= points_to_redeem
        
        # Create loyalty transaction
        loyalty_txn = LoyaltyTransaction(
            customer_id=customer_id,
            points=-points_to_redeem,
            type="redeem"
        )
        db.add(loyalty_txn)
        
        await db.commit()
        
        # Redemption value (50 points = ₹50 discount)
        discount_amount = (points_to_redeem * 50) / 50
        
        return {
            "points_redeemed": points_to_redeem,
            "discount_amount": float(discount_amount),
            "remaining_points": customer.loyalty_points
        }
