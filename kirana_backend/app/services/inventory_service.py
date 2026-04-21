"""Inventory service for stock management."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException, status

from app.models.product import Product
from app.models.stock_transaction import StockTransaction
from app.models.low_stock_alert import LowStockAlert


class InventoryService:
    """Inventory service for stock management."""
    
    @staticmethod
    async def adjust_stock(
        product_id: int,
        quantity_change: int,
        change_type: str,
        reference_id: int = None,
        db: AsyncSession = None
    ) -> dict:
        """
        Adjust product stock.
        
        Args:
            product_id: Product ID
            quantity_change: Quantity to change (positive or negative)
            change_type: Type of change (sale, restock, manual)
            reference_id: Reference to order/reorder ID
            db: Database session
            
        Returns:
            Dictionary with updated stock
        """
        product = await db.get(Product, product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        # Check for negative stock
        new_stock = product.stock_quantity + quantity_change
        if new_stock < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Operation would result in negative stock"
            )
        
        # Update stock
        product.stock_quantity = new_stock
        
        # Create stock transaction
        stock_txn = StockTransaction(
            product_id=product_id,
            change_type=change_type,
            quantity_change=quantity_change,
            reference_id=reference_id
        )
        db.add(stock_txn)
        
        # Check for low stock alert
        if new_stock <= product.reorder_threshold:
            result = await db.execute(
                select(LowStockAlert).where(
                    and_(
                        LowStockAlert.product_id == product_id,
                        LowStockAlert.resolved == False
                    )
                )
            )
            existing_alert = result.scalars().first()
            
            if not existing_alert:
                alert = LowStockAlert(product_id=product_id)
                db.add(alert)
        
        await db.commit()
        
        return {
            "product_id": product_id,
            "previous_stock": product.stock_quantity - quantity_change,
            "new_stock": new_stock,
            "change_type": change_type
        }
    
    @staticmethod
    async def get_stock_transactions(
        product_id: int,
        db: AsyncSession,
        limit: int = 50
    ) -> list:
        """
        Get stock transaction history for product.
        
        Args:
            product_id: Product ID
            db: Database session
            limit: Number of records to return
            
        Returns:
            List of stock transactions
        """
        result = await db.execute(
            select(StockTransaction)
            .where(StockTransaction.product_id == product_id)
            .order_by(StockTransaction.created_at.desc())
            .limit(limit)
        )
        return result.scalars().all()
    
    @staticmethod
    async def get_low_stock_alerts(db: AsyncSession) -> list:
        """
        Get all unresolved low stock alerts.
        
        Args:
            db: Database session
            
        Returns:
            List of low stock alerts
        """
        result = await db.execute(
            select(LowStockAlert).where(LowStockAlert.resolved == False)
        )
        return result.scalars().all()
    
    @staticmethod
    async def resolve_low_stock_alert(
        alert_id: int,
        db: AsyncSession
    ) -> dict:
        """
        Mark low stock alert as resolved.
        
        Args:
            alert_id: Alert ID
            db: Database session
            
        Returns:
            Success message
        """
        alert = await db.get(LowStockAlert, alert_id)
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        alert.resolved = True
        await db.commit()
        return {"message": "Alert resolved"}
    
    @staticmethod
    async def get_inventory_value(db: AsyncSession) -> dict:
        """
        Get total inventory value.
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with inventory metrics
        """
        result = await db.execute(select(Product).where(Product.is_active == True))
        products = result.scalars().all()
        
        total_value = 0
        total_quantity = 0
        low_stock_count = 0
        
        for product in products:
            product_value = product.stock_quantity * product.cost_price
            total_value += product_value
            total_quantity += product.stock_quantity
            
            if product.stock_quantity <= product.reorder_threshold:
                low_stock_count += 1
        
        return {
            "total_value": float(total_value),
            "total_quantity": total_quantity,
            "product_count": len(products),
            "low_stock_count": low_stock_count
        }
