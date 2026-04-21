"""Reorder service for inventory replenishment."""

from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.reorder import Reorder
from app.models.product import Product
from app.utils.csv_handler import parse_csv_file


class ReorderService:
    """Reorder service for generating and managing reorders."""
    
    @staticmethod
    async def generate_reorder(db: AsyncSession) -> dict:
        """
        Generate reorder for all products with low stock.
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with generated reorders
        """
        result = await db.execute(
            select(Product).where(
                (Product.is_active == True) &
                (Product.stock_quantity <= Product.reorder_threshold)
            )
        )
        low_stock_products = result.scalars().all()
        
        reorders = []
        for product in low_stock_products:
            # Calculate quantity to order (up to max_stock_level)
            quantity_to_order = product.max_stock_level - product.stock_quantity
            
            reorder = Reorder(
                product_id=product.id,
                quantity=quantity_to_order,
                status="pending"
            )
            db.add(reorder)
            reorders.append({
                "product_id": product.id,
                "product_name": product.name,
                "quantity": quantity_to_order
            })
        
        await db.commit()
        
        return {
            "reorders_generated": len(reorders),
            "reorders": reorders
        }
    
    @staticmethod
    async def import_reorder_csv(
        csv_content: str,
        db: AsyncSession
    ) -> dict:
        """
        Import reorders from CSV file.
        
        CSV Format: product_id, quantity
        
        Args:
            csv_content: CSV file content as string
            db: Database session
            
        Returns:
            Dictionary with import results
        """
        try:
            rows = parse_csv_file(csv_content)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid CSV format: {str(e)}"
            )
        
        imported = 0
        failed = 0
        errors = []
        
        for row_num, row in enumerate(rows, 1):
            try:
                product_id = int(row.get("product_id"))
                quantity = int(row.get("quantity"))
                
                # Verify product exists
                product = await db.get(Product, product_id)
                if not product:
                    errors.append(f"Row {row_num}: Product {product_id} not found")
                    failed += 1
                    continue
                
                # Create reorder
                reorder = Reorder(
                    product_id=product_id,
                    quantity=quantity,
                    status="pending"
                )
                db.add(reorder)
                imported += 1
            except ValueError as e:
                errors.append(f"Row {row_num}: Invalid data format - {str(e)}")
                failed += 1
        
        await db.commit()
        
        return {
            "imported": imported,
            "failed": failed,
            "errors": errors
        }
    
    @staticmethod
    async def get_reorder_history(
        db: AsyncSession,
        status_filter: str = None,
        limit: int = 50
    ) -> list:
        """
        Get reorder history.
        
        Args:
            db: Database session
            status_filter: Filter by status (pending, ordered, received)
            limit: Number of records to return
            
        Returns:
            List of reorders
        """
        query = select(Reorder)
        
        if status_filter:
            query = query.where(Reorder.status == status_filter)
        
        query = query.order_by(Reorder.created_at.desc()).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def update_reorder_status(
        reorder_id: int,
        new_status: str,
        db: AsyncSession
    ) -> Reorder:
        """
        Update reorder status.
        
        Args:
            reorder_id: Reorder ID
            new_status: New status (pending, ordered, received)
            db: Database session
            
        Returns:
            Updated reorder
        """
        valid_statuses = {"pending", "ordered", "received"}
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {valid_statuses}"
            )
        
        reorder = await db.get(Reorder, reorder_id)
        if not reorder:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reorder not found"
            )
        
        reorder.status = new_status
        await db.commit()
        await db.refresh(reorder)
        return reorder
