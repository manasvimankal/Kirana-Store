"""LoyaltyTransaction model for loyalty points tracking."""

from sqlalchemy import Column, Integer, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class LoyaltyTransaction(Base):
    """LoyaltyTransaction model - tracks loyalty point earn/redeem."""
    
    __tablename__ = "loyalty_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.user_id"), nullable=False, index=True)
    points = Column(Integer, nullable=False)
    type = Column(SQLEnum('earn', 'redeem', name='transaction_type'), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    customer = relationship("Customer", back_populates="loyalty_transactions")
    order = relationship("Order", back_populates="loyalty_transactions")
