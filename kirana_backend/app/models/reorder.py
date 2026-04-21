"""Reorder model for stock replenishment."""

from sqlalchemy import Column, Integer, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Reorder(Base):
    """Reorder model - tracks stock replenishment orders."""
    
    __tablename__ = "reorders"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    status = Column(SQLEnum('pending', 'ordered', 'received', name='reorder_status'),
                    default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    product = relationship("Product", back_populates="reorders")
