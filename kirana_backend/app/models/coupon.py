"""Coupon model for discount management."""

from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Boolean, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Coupon(Base):
    """Coupon model - discount codes and vouchers."""
    
    __tablename__ = "coupons"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    discount_type = Column(SQLEnum('percentage', 'fixed', name='discount_type'),
                           nullable=False)
    value = Column(Numeric(10, 2), nullable=False)
    scope = Column(SQLEnum('order', 'product', name='coupon_scope'),
                   nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    min_order_value = Column(Numeric(10, 2), default=0)
    usage_limit = Column(Integer, default=9999)
    used_count = Column(Integer, default=0)
    per_user_limit = Column(Integer, default=1)
    expiry_date = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    usages = relationship("CouponUsage", back_populates="coupon", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="coupon")
