"""StockTransaction model for inventory audit trail."""

from sqlalchemy import Column, Integer, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class StockTransaction(Base):
    """StockTransaction model - audit log for all stock changes."""
    
    __tablename__ = "stock_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    change_type = Column(SQLEnum('sale', 'restock', 'manual', name='change_type'),
                        nullable=False)
    quantity_change = Column(Integer, nullable=False)  # negative = reduction
    reference_id = Column(Integer, nullable=True)  # order_id or reorder_id
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    product = relationship("Product", back_populates="stock_transactions")
