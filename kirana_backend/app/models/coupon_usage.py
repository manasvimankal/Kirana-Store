"""CouponUsage model for coupon usage tracking."""

from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class CouponUsage(Base):
    """CouponUsage model - tracks when coupons are used."""
    
    __tablename__ = "coupon_usages"
    
    id = Column(Integer, primary_key=True, index=True)
    coupon_id = Column(Integer, ForeignKey("coupons.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    used_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    coupon = relationship("Coupon", back_populates="usages")
    order = relationship("Order", back_populates="coupon_usages")
