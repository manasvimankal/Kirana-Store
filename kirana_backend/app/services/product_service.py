"""Product service with business logic."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from fastapi import HTTPException, status

from app.models.product import Product
from app.schemas.product_schema import ProductCreate, ProductUpdate, ProductResponse


class ProductService:
    """Product service."""
    
    @staticmethod
    async def list_products(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        category: str = None,
        search: str = None
    ) -> dict:
        """
        List products with pagination and filters.
        
        Args:
            db: Database session
            skip: Offset for pagination
            limit: Limit for pagination
            category: Filter by category
            search: Search in product name
            
        Returns:
            Dictionary with products and total count
        """
        query = select(Product).where(Product.is_active == True)
        
        if category:
            query = query.where(Product.category == category)
        
        if search:
            query = query.where(Product.name.ilike(f"%{search}%"))
        
        # Get total count
        count_result = await db.execute(select(func.count()).select_from(Product).where(Product.is_active == True))
        total = count_result.scalar()
        
        # Get paginated results
        result = await db.execute(query.offset(skip).limit(limit))
        products = result.scalars().all()
        
        return {
            "items": products,
            "total": total,
            "skip": skip,
            "limit": limit
        }
    
    @staticmethod
    async def get_product(product_id: int, db: AsyncSession) -> Product:
        """
        Get product by ID.
        
        Args:
            product_id: Product ID
            db: Database session
            
        Returns:
            Product or raises 404
        """
        product = await db.get(Product, product_id)
        if not product or not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        return product
    
    @staticmethod
    async def create_product(req: ProductCreate, db: AsyncSession) -> Product:
        """
        Create new product (admin only).
        
        Args:
            req: Product creation request
            db: Database session
            
        Returns:
            Created product
        """
        product = Product(**req.model_dump())
        db.add(product)
        await db.commit()
        await db.refresh(product)
        return product
    
    @staticmethod
    async def update_product(
        product_id: int,
        req: ProductUpdate,
        db: AsyncSession
    ) -> Product:
        """
        Update product (admin only).
        
        Args:
            product_id: Product ID
            req: Update request
            db: Database session
            
        Returns:
            Updated product
        """
        product = await ProductService.get_product(product_id, db)
        
        update_data = req.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(product, key, value)
        
        await db.commit()
        await db.refresh(product)
        return product
    
    @staticmethod
    async def delete_product(product_id: int, db: AsyncSession) -> dict:
        """
        Delete product (admin only) - soft delete.
        
        Args:
            product_id: Product ID
            db: Database session
            
        Returns:
            Success message
        """
        product = await ProductService.get_product(product_id, db)
        product.is_active = False
        await db.commit()
        return {"message": "Product deleted successfully"}
    
    @staticmethod
    async def get_low_stock_products(db: AsyncSession) -> list:
        """
        Get products with low stock.
        
        Args:
            db: Database session
            
        Returns:
            List of low stock products
        """
        result = await db.execute(
            select(Product).where(
                and_(
                    Product.is_active == True,
                    Product.stock_quantity <= Product.reorder_threshold
                )
            )
        )
        return result.scalars().all()
