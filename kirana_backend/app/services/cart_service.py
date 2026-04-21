"""Cart service with business logic."""

from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException, status

from app.models.cart import Cart
from app.models.cart_item import CartItem
from app.models.product import Product
from app.models.coupon import Coupon
from app.schemas.cart_schema import CartItemAdd, CartItemUpdate


class CartService:
    """Cart service for shopping cart operations."""
    
    @staticmethod
    async def get_or_create_cart(user_id: int, db: AsyncSession) -> Cart:
        """
        Get active cart for user or create new one.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Cart object
        """
        result = await db.execute(
            select(Cart).where(
                and_(Cart.user_id == user_id, Cart.status == "active")
            )
        )
        cart = result.scalars().first()
        
        if not cart:
            cart = Cart(user_id=user_id, status="active")
            db.add(cart)
            await db.commit()
            await db.refresh(cart)
        
        return cart
    
    @staticmethod
    async def get_cart(user_id: int, db: AsyncSession) -> dict:
        """
        Get cart with all items.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Dictionary with cart details
        """
        cart = await CartService.get_or_create_cart(user_id, db)
        
        result = await db.execute(
            select(CartItem).where(CartItem.cart_id == cart.id)
        )
        items = result.scalars().all()
        
        total = Decimal(0)
        items_data = []
        
        for item in items:
            product = await db.get(Product, item.product_id)
            subtotal = product.selling_price * item.quantity
            total += subtotal
            
            items_data.append({
                "id": item.id,
                "product_id": product.id,
                "product_name": product.name,
                "product_price": float(product.selling_price),
                "quantity": item.quantity,
                "subtotal": float(subtotal)
            })
        
        return {
            "cart_id": cart.id,
            "items": items_data,
            "total": float(total),
            "item_count": len(items)
        }
    
    @staticmethod
    async def add_to_cart(
        user_id: int,
        req: CartItemAdd,
        db: AsyncSession
    ) -> dict:
        """
        Add item to cart.
        
        Args:
            user_id: User ID
            req: Add item request
            db: Database session
            
        Returns:
            Success message
        """
        # Check product exists
        product = await db.get(Product, req.product_id)
        if not product or not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )
        
        # Check stock
        if product.stock_quantity < req.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available: {product.stock_quantity}"
            )
        
        # Get or create cart
        cart = await CartService.get_or_create_cart(user_id, db)
        
        # Check if item already in cart
        result = await db.execute(
            select(CartItem).where(
                and_(CartItem.cart_id == cart.id, CartItem.product_id == req.product_id)
            )
        )
        cart_item = result.scalars().first()
        
        if cart_item:
            # Update quantity
            cart_item.quantity += req.quantity
        else:
            # Add new item
            cart_item = CartItem(
                cart_id=cart.id,
                product_id=req.product_id,
                quantity=req.quantity
            )
            db.add(cart_item)
        
        await db.commit()
        return {"message": "Item added to cart"}
    
    @staticmethod
    async def update_cart_item(
        user_id: int,
        item_id: int,
        req: CartItemUpdate,
        db: AsyncSession
    ) -> dict:
        """
        Update cart item quantity.
        
        Args:
            user_id: User ID
            item_id: Cart item ID
            req: Update request
            db: Database session
            
        Returns:
            Success message
        """
        cart = await CartService.get_or_create_cart(user_id, db)
        
        result = await db.execute(
            select(CartItem).where(
                and_(CartItem.id == item_id, CartItem.cart_id == cart.id)
            )
        )
        cart_item = result.scalars().first()
        
        if not cart_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart item not found"
            )
        
        # Check stock
        product = await db.get(Product, cart_item.product_id)
        if product.stock_quantity < req.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available: {product.stock_quantity}"
            )
        
        cart_item.quantity = req.quantity
        await db.commit()
        return {"message": "Cart item updated"}
    
    @staticmethod
    async def remove_from_cart(
        user_id: int,
        item_id: int,
        db: AsyncSession
    ) -> dict:
        """
        Remove item from cart.
        
        Args:
            user_id: User ID
            item_id: Cart item ID
            db: Database session
            
        Returns:
            Success message
        """
        cart = await CartService.get_or_create_cart(user_id, db)
        
        result = await db.execute(
            select(CartItem).where(
                and_(CartItem.id == item_id, CartItem.cart_id == cart.id)
            )
        )
        cart_item = result.scalars().first()
        
        if not cart_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart item not found"
            )
        
        await db.delete(cart_item)
        await db.commit()
        return {"message": "Item removed from cart"}
    
    @staticmethod
    async def clear_cart(user_id: int, db: AsyncSession) -> dict:
        """
        Clear entire cart.
        
        Args:
            user_id: User ID
            db: Database session
            
        Returns:
            Success message
        """
        cart = await CartService.get_or_create_cart(user_id, db)
        
        await db.execute(
            select(CartItem).where(CartItem.cart_id == cart.id)
        )
        
        # Delete all items
        from sqlalchemy import delete
        await db.execute(
            delete(CartItem).where(CartItem.cart_id == cart.id)
        )
        await db.commit()
        return {"message": "Cart cleared"}
