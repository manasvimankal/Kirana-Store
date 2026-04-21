"""Customer model for storing customer-specific information."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Customer(Base):
    """Customer model - extended user information with loyalty tracking."""
    
    __tablename__ = "customers"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), 
                     primary_key=True)
    name = Column(String(100), nullable=False)
    loyalty_points = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="customer", uselist=False)
    loyalty_transactions = relationship("LoyaltyTransaction", back_populates="customer",
                                        cascade="all, delete-orphan")
