"""Reorder endpoints."""

from fastapi import APIRouter, Depends, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import get_admin_user
from app.models.user import User
from app.services.reorder_service import ReorderService

router = APIRouter(prefix="/api/reorder", tags=["reorder"])


@router.post("/generate", response_model=dict)
async def generate_reorder(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate reorder for all low-stock products.
    
    Args:
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message} with generated reorders
    """
    result = await ReorderService.generate_reorder(db)
    
    return {
        "status": "success",
        "data": result,
        "message": "Reorder generated successfully"
    }


@router.post("/bulk-import", response_model=dict)
async def import_reorder_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Import reorders from CSV file.
    
    CSV Format: product_id, quantity
    
    Args:
        file: CSV file
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    csv_content = await file.read()
    csv_text = csv_content.decode('utf-8')
    
    result = await ReorderService.import_reorder_csv(csv_text, db)
    
    return {
        "status": "success",
        "data": result,
        "message": "Reorder import completed"
    }


@router.get("/history", response_model=dict)
async def get_reorder_history(
    status: str = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get reorder history.
    
    Args:
        status: Filter by status (pending, ordered, received)
        limit: Number of records to return
        current_user: Current admin user
        db: Database session
        
    Returns:
        {status, data, message}
    """
    reorders = await ReorderService.get_reorder_history(db, status_filter=status, limit=limit)
    
    data = [
        {
            "id": reorder.id,
            "product_id": reorder.product_id,
            "quantity": reorder.quantity,
            "status": reorder.status,
            "created_at": str(reorder.created_at)
        }
        for reorder in reorders
    ]
    
    return {
        "status": "success",
        "data": data,
        "message": f"Retrieved {len(reorders)} reorders"
    }
