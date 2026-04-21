"""Report service for analytics and reporting."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.order import Order
from app.models.product import Product
from app.models.customer import Customer
from app.models.low_stock_alert import LowStockAlert
from app.models.loyalty_transaction import LoyaltyTransaction


class ReportService:
    """Report service for generating analytics and reports."""
    
    @staticmethod
    async def get_sales_dashboard(db: AsyncSession) -> dict:
        """
        Get sales dashboard summary.
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with sales metrics
        """
        # Today's sales
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        today_result = await db.execute(
            select(
                func.count(Order.id).label("order_count"),
                func.sum(Order.final_amount).label("total_sales")
            ).where(
                (Order.created_at >= today_start) &
                (Order.status != "cancelled")
            )
        )
        today_data = today_result.one()
        
        # This week's sales
        week_start = today_start - timedelta(days=today_start.weekday())
        week_result = await db.execute(
            select(
                func.count(Order.id).label("order_count"),
                func.sum(Order.final_amount).label("total_sales")
            ).where(
                (Order.created_at >= week_start) &
                (Order.status != "cancelled")
            )
        )
        week_data = week_result.one()
        
        # This month's sales
        month_start = today_start.replace(day=1)
        month_result = await db.execute(
            select(
                func.count(Order.id).label("order_count"),
                func.sum(Order.final_amount).label("total_sales")
            ).where(
                (Order.created_at >= month_start) &
                (Order.status != "cancelled")
            )
        )
        month_data = month_result.one()
        
        return {
            "today": {
                "orders": today_data.order_count or 0,
                "sales": float(today_data.total_sales or 0)
            },
            "week": {
                "orders": week_data.order_count or 0,
                "sales": float(week_data.total_sales or 0)
            },
            "month": {
                "orders": month_data.order_count or 0,
                "sales": float(month_data.total_sales or 0)
            }
        }
    
    @staticmethod
    async def get_daily_sales(
        num_days: int = 30,
        db: AsyncSession = None
    ) -> list:
        """
        Get daily sales breakdown.
        
        Args:
            num_days: Number of days to include
            db: Database session
            
        Returns:
            List of daily sales
        """
        start_date = datetime.now(timezone.utc) - timedelta(days=num_days)
        
        result = await db.execute(
            select(
                func.date(Order.created_at).label("date"),
                func.count(Order.id).label("order_count"),
                func.sum(Order.final_amount).label("total_sales")
            )
            .where(
                (Order.created_at >= start_date) &
                (Order.status != "cancelled")
            )
            .group_by(func.date(Order.created_at))
            .order_by(func.date(Order.created_at).desc())
        )
        
        rows = result.all()
        return [
            {
                "date": str(row.date),
                "orders": row.order_count,
                "sales": float(row.total_sales or 0)
            }
            for row in rows
        ]
    
    @staticmethod
    async def get_top_products(limit: int = 10, db: AsyncSession = None) -> list:
        """
        Get top selling products.
        
        Args:
            limit: Number of products to return
            db: Database session
            
        Returns:
            List of top products with sales metrics
        """
        from app.models.order_item import OrderItem
        
        result = await db.execute(
            select(
                Product.id,
                Product.name,
                func.sum(OrderItem.quantity).label("total_quantity"),
                func.sum(OrderItem.quantity * OrderItem.price_at_purchase).label("total_revenue")
            )
            .join(OrderItem, Product.id == OrderItem.product_id)
            .group_by(Product.id, Product.name)
            .order_by(func.sum(OrderItem.quantity * OrderItem.price_at_purchase).desc())
            .limit(limit)
        )
        
        rows = result.all()
        return [
            {
                "product_id": row.id,
                "name": row.name,
                "units_sold": row.total_quantity or 0,
                "revenue": float(row.total_revenue or 0)
            }
            for row in rows
        ]
    
    @staticmethod
    async def get_inventory_report(db: AsyncSession) -> dict:
        """
        Get inventory status report.
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with inventory metrics
        """
        result = await db.execute(
            select(Product).where(Product.is_active == True)
        )
        products = result.scalars().all()
        
        total_stock = 0
        total_value = 0
        low_stock_items = 0
        overstocked_items = 0
        
        for product in products:
            total_stock += product.stock_quantity
            total_value += product.stock_quantity * product.cost_price
            
            if product.stock_quantity <= product.reorder_threshold:
                low_stock_items += 1
            
            if product.stock_quantity > product.max_stock_level:
                overstocked_items += 1
        
        return {
            "total_items": len(products),
            "total_stock": total_stock,
            "total_value": float(total_value),
            "low_stock_items": low_stock_items,
            "overstocked_items": overstocked_items
        }
    
    @staticmethod
    async def get_alerts_report(db: AsyncSession) -> dict:
        """
        Get active alerts report.
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with alert metrics
        """
        result = await db.execute(
            select(LowStockAlert).where(LowStockAlert.resolved == False)
        )
        alerts = result.scalars().all()
        
        alert_products = []
        for alert in alerts:
            product = await db.get(Product, alert.product_id)
            if product:
                alert_products.append({
                    "product_id": product.id,
                    "product_name": product.name,
                    "current_stock": product.stock_quantity,
                    "reorder_level": product.reorder_threshold,
                    "triggered_at": str(alert.triggered_at)
                })
        
        return {
            "active_alerts": len(alerts),
            "products": alert_products
        }
    
    @staticmethod
    async def get_customer_insights(limit: int = 10, db: AsyncSession = None) -> dict:
        """
        Get customer insights report.
        
        Args:
            limit: Number of top customers to include
            db: Database session
            
        Returns:
            Dictionary with customer metrics
        """
        # Total customers
        customer_result = await db.execute(select(func.count(Customer.id)))
        total_customers = customer_result.scalar() or 0
        
        # Top customers by spending
        result = await db.execute(
            select(
                Customer.id,
                Customer.name,
                func.count(Order.id).label("order_count"),
                func.sum(Order.final_amount).label("total_spent")
            )
            .join(Order, Customer.id == Order.user_id)
            .group_by(Customer.id, Customer.name)
            .order_by(func.sum(Order.final_amount).desc())
            .limit(limit)
        )
        
        rows = result.all()
        top_customers = [
            {
                "customer_id": row.id,
                "name": row.name,
                "orders": row.order_count,
                "total_spent": float(row.total_spent or 0)
            }
            for row in rows
        ]
        
        return {
            "total_customers": total_customers,
            "top_customers": top_customers
        }
