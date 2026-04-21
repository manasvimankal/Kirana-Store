"""LowStockAlert model for low stock notifications."""

from sqlalchemy import Column, Integer, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class LowStockAlert(Base):
    """LowStockAlert model - tracks low stock alerts."""
    
    __tablename__ = "low_stock_alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    triggered_at = Column(DateTime, default=datetime.utcnow)
    resolved = Column(Boolean, default=False)
    
    # Relationships
    product = relationship("Product", back_populates="low_stock_alerts")
