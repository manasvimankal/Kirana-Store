"""Product endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_current_user, get_admin_user
from app.models.user import User
from app.services.product_service import ProductService
from app.schemas.product_schema import ProductCreate, ProductUpdate

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("", response_model=dict)
async def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: str = Query(None),
    search: str = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    List products with pagination and filters.
    
    Args:
        skip: Pagination offset
        limit: Pagination limit
        category: Filter by category
        search: Search in product name
        db: Database session
        
    Returns:
        {status, data, message} with products list
    """
    result = await ProductService.list_products(
        db=db,
        skip=skip,
        limit=limit,
        category=category,
        search=search
    )
    
    return {
        "status": "success",
        "data": result,
        "message": "Products retrieved successfully"
    }


@router.get("/{product_id}", response_model=dict)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    """
    Get product by ID.
    
    Args:
        product_id: Product ID
        db: Database session
        
    Returns:
        {status, data, message} with product details
    """
    product = await ProductService.get_product(product_id, db)
    
    return {
        "status": "success",
        "data": {
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "selling_price": float(product.selling_price),
            "cost_price": float(product.cost_price),
            "stock_quantity": product.stock_quantity,
            "reorder_threshold": product.reorder_threshold,
            "max_stock_level": product.max_stock_level,
            "is_active": product.is_active
        },
        "message": "Product retrieved successfully"
    }


@router.post("", response_model=dict, status_code=201)
async def create_product(
    req: ProductCreate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create new product (admin only).
    
    Args:
        req: Product creation request
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message} with created product
    """
    product = await ProductService.create_product(req, db)
    
    return {
        "status": "success",
        "data": {
            "id": product.id,
            "name": product.name,
            "category": product.category,
            "selling_price": float(product.selling_price),
            "cost_price": float(product.cost_price)
        },
        "message": "Product created successfully"
    }


@router.put("/{product_id}", response_model=dict)
async def update_product(
    product_id: int,
    req: ProductUpdate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update product (admin only).
    
    Args:
        product_id: Product ID
        req: Update request
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    product = await ProductService.update_product(product_id, req, db)
    
    return {
        "status": "success",
        "data": {
            "id": product.id,
            "name": product.name,
            "stock_quantity": product.stock_quantity
        },
        "message": "Product updated successfully"
    }


@router.delete("/{product_id}", response_model=dict)
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete product (admin only) - soft delete.
    
    Args:
        product_id: Product ID
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    result = await ProductService.delete_product(product_id, db)
    
    return {
        "status": "success",
        "data": None,
        "message": result["message"]
    }


@router.get("/admin/low-stock", response_model=dict)
async def get_low_stock_products(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get products with low stock (admin only).
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message} with low stock products
    """
    products = await ProductService.get_low_stock_products(db)
    
    data = [
        {
            "id": product.id,
            "name": product.name,
            "current_stock": product.stock_quantity,
            "reorder_threshold": product.reorder_threshold,
            "deficit": product.reorder_threshold - product.stock_quantity
        }
        for product in products
    ]
    
    return {
        "status": "success",
        "data": data,
        "message": f"Found {len(products)} products with low stock"
    }
