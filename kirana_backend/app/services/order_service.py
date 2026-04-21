"""Order service with 13-step atomic transaction logic."""

from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from fastapi import HTTPException, status

from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.coupon import Coupon
from app.models.coupon_usage import CouponUsage
from app.models.stock_transaction import StockTransaction
from app.models.low_stock_alert import LowStockAlert
from app.models.customer import Customer
from app.models.loyalty_transaction import LoyaltyTransaction
from app.models.cart import Cart
from app.schemas.order_schema import OrderCreateRequest
from app.config import settings


class OrderService:
    """Order service - implements 13-step atomic order creation."""
    
    @staticmethod
    async def create_order(
        user_id: int,
        req: OrderCreateRequest,
        db: AsyncSession
    ) -> Order:
        """
        Create order with 13-step atomic transaction.
        
        CRITICAL: This must be an all-or-nothing transaction.
        If ANY step fails, ENTIRE transaction rolls back.
        
        Steps:
        1. Validate cart items exist
        2. Check stock availability (all items)
        3. Apply coupon code (if provided)
        4. Validate coupon (expiry, limits, min_value)
        5. Calculate total, discount, final amount
        6. Create order record
        7. Create order_items (with price snapshot)
        8. Reduce product.stock_quantity
        9. Insert stock_transactions (change_type='sale')
        10. Insert coupon_usages + update used_count
        11. Earn loyalty points (₹10 = 1 point)
        12. Insert loyalty_transactions (type='earn')
        13. Check low-stock → insert alert if needed
        
        Args:
            user_id: User creating order
            req: Order creation request
            db: Database session (wrapped in transaction)
            
        Returns:
            Created order
            
        Raises:
            HTTPException if any validation fails
        """
        
        # Step 1: Validate cart items exist
        if not req.items or len(req.items) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cart is empty"
            )
        
        # Step 2: Check stock availability for ALL items
        items_data = {}  # product_id -> (product, quantity)
        
        for item in req.items:
            result = await db.execute(
                select(Product).where(Product.id == item.product_id)
            )
            product = result.scalars().first()
            
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product {item.product_id} not found"
                )
            
            if product.stock_quantity < item.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock for product: {product.name}. Available: {product.stock_quantity}"
                )
            
            items_data[product.id] = (product, item.quantity)
        
        # Step 3-4: Apply and validate coupon
        coupon = None
        discount_amount = Decimal(0)
        
        if req.coupon_code:
            result = await db.execute(
                select(Coupon).where(Coupon.code == req.coupon_code)
            )
            coupon = result.scalars().first()
            
            if not coupon:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Coupon code '{req.coupon_code}' not found"
                )
            
            # Validate coupon
            if not coupon.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Coupon is no longer active"
                )
            
            if coupon.expiry_date < datetime.now(timezone.utc):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Coupon has expired"
                )
            
            if coupon.used_count >= coupon.usage_limit:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Coupon usage limit reached"
                )
            
            # Check per-user limit
            usage_result = await db.execute(
                select(func.count(CouponUsage.id)).where(
                    and_(
                        CouponUsage.coupon_id == coupon.id,
                        CouponUsage.user_id == user_id
                    )
                )
            )
            user_usage_count = usage_result.scalar() or 0
            
            if user_usage_count >= coupon.per_user_limit:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="You have already used this coupon maximum times"
                )
        
        # Step 5: Calculate amounts
        total_amount = Decimal(0)
        
        for product, quantity in items_data.values():
            total_amount += product.selling_price * quantity
        
        # Validate minimum order value for coupon
        if coupon and total_amount < coupon.min_order_value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Minimum order value for coupon is {coupon.min_order_value}"
            )
        
        # Calculate discount
        if coupon:
            if coupon.discount_type == "percentage":
                discount_amount = (total_amount * coupon.value) / 100
            else:  # fixed
                discount_amount = coupon.value
        
        final_amount = total_amount - discount_amount
        
        # Step 6: Create order
        order = Order(
            user_id=user_id,
            coupon_id=coupon.id if coupon else None,
            total_amount=total_amount,
            discount_amount=discount_amount,
            final_amount=final_amount,
            status="confirmed"
        )
        
        db.add(order)
        await db.flush()  # Get order ID
        
        # Step 7: Create order_items with price snapshot
        for product, quantity in items_data.values():
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=quantity,
                price_at_purchase=product.selling_price
            )
            db.add(order_item)
        
        # Step 8-9: Reduce stock and create stock transactions
        for product, quantity in items_data.values():
            product.stock_quantity -= quantity
            
            stock_transaction = StockTransaction(
                product_id=product.id,
                change_type="sale",
                quantity_change=-quantity,
                reference_id=order.id
            )
            db.add(stock_transaction)
        
        # Step 10: Create coupon usage and update used_count
        if coupon:
            coupon_usage = CouponUsage(
                coupon_id=coupon.id,
                user_id=user_id,
                order_id=order.id
            )
            db.add(coupon_usage)
            coupon.used_count += 1
        
        # Step 11-12: Earn loyalty points
        points_earned = int(final_amount / settings.LOYALTY_EARN_RATE)
        
        if points_earned > 0:
            customer = await db.get(Customer, user_id)
            customer.loyalty_points += points_earned
            
            loyalty_txn = LoyaltyTransaction(
                customer_id=user_id,
                points=points_earned,
                type="earn",
                order_id=order.id
            )
            db.add(loyalty_txn)
        
        # Step 13: Check low-stock and create alerts
        for product, _ in items_data.values():
            if product.stock_quantity <= product.reorder_threshold:
                # Check if alert already exists
                alert_result = await db.execute(
                    select(LowStockAlert).where(
                        and_(
                            LowStockAlert.product_id == product.id,
                            LowStockAlert.resolved == False
                        )
                    )
                )
                existing_alert = alert_result.scalars().first()
                
                if not existing_alert:
                    alert = LowStockAlert(product_id=product.id)
                    db.add(alert)
        
        # COMMIT ENTIRE TRANSACTION
        await db.commit()
        await db.refresh(order)
        
        return order
    
    @staticmethod
    async def get_orders(user_id: int, db: AsyncSession, admin: bool = False) -> list:
        """
        Get orders for user (or all if admin).
        
        Args:
            user_id: User ID
            db: Database session
            admin: Whether user is admin
            
        Returns:
            List of orders
        """
        if admin:
            result = await db.execute(select(Order).order_by(Order.created_at.desc()))
        else:
            result = await db.execute(
                select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc())
            )
        
        return result.scalars().all()
    
    @staticmethod
    async def get_order(order_id: int, user_id: int, db: AsyncSession, admin: bool = False) -> Order:
        """
        Get order by ID.
        
        Args:
            order_id: Order ID
            user_id: User ID (for permission check)
            db: Database session
            admin: Whether user is admin
            
        Returns:
            Order or raises 404/403
        """
        order = await db.get(Order, order_id)
        
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        
        if not admin and order.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this order"
            )
        
        return order
    
    @staticmethod
    async def update_order_status(order_id: int, new_status: str, db: AsyncSession) -> Order:
        """
        Update order status (admin only).
        
        Args:
            order_id: Order ID
            new_status: New status
            db: Database session
            
        Returns:
            Updated order
        """
        valid_statuses = {"pending", "confirmed", "cancelled", "completed"}
        
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {valid_statuses}"
            )
        
        order = await db.get(Order, order_id)
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )
        
        order.status = new_status
        await db.commit()
        await db.refresh(order)
        
        return order

