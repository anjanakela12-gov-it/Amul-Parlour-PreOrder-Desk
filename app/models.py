from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    ForeignKey,
    CheckConstraint,
    Text,
    Index
)

from sqlalchemy.orm import relationship

from app.database import Base


# 1. PARLOURS TABLE
class Parlour(Base):
    __tablename__ = "parlours"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)

    products = relationship("Product", back_populates="parlour")
    orders = relationship("Order", back_populates="parlour")


# 2. USERS TABLE
class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('customer', 'parlour_manager', 'admin')",
            name="ck_user_role"
        ),
        Index("ix_users_email", "email"),
    )

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    role = Column(String, nullable=False)

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=True
    )

    hashed_password = Column(String, nullable=False)

    orders = relationship("Order", back_populates="customer")


# 3. PRODUCTS TABLE
class Product(Base):
    __tablename__ = "products"

    __table_args__ = (
        CheckConstraint(
            "price_inr > 0",
            name="ck_price_pos"
        ),
        CheckConstraint(
            "stock >= 0",
            name="ck_stock_nonnegative"
        ),
        Index("ix_products_parlour_id", "parlour_id"),
    )

    id = Column(Integer, primary_key=True, index=True)

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    price_inr = Column(Integer, nullable=False)
    stock = Column(Integer, nullable=False)

    parlour = relationship("Parlour", back_populates="products")
    order_items = relationship("OrderItem", back_populates="product")


# 4. ORDERS TABLE
class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(
            "status IN ('placed', 'accepted', 'preparing', 'ready', 'collected', 'cancelled')",
            name="ck_order_status"
        ),
        CheckConstraint(
            "total_inr >= 0",
            name="ck_order_total"
        ),
        CheckConstraint(
            "pickup_slot IN ('09:00', '11:00', '13:00', '16:00', '18:00')",
            name="ck_pickup_slot"
        ),
        Index("ix_orders_customer_id", "customer_id"),
        Index("ix_orders_parlour_id", "parlour_id"),
    )

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=False
    )

    pickup_slot = Column(String, nullable=False)
    status = Column(String, nullable=False, default="placed")
    placed_on = Column(String, nullable=False)
    total_inr = Column(Integer, nullable=False)

    customer = relationship("User", back_populates="orders")
    parlour = relationship("Parlour", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")


# 5. ORDER ITEMS TABLE
class OrderItem(Base):
    __tablename__ = "order_items"

    __table_args__ = (
        CheckConstraint(
            "quantity >= 1",
            name="ck_order_item_quantity"
        ),
        CheckConstraint(
            "unit_price_inr > 0",
            name="ck_order_item_price"
        ),
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        primary_key=True
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        primary_key=True
    )

    quantity = Column(Integer, nullable=False)
    unit_price_inr = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")


# 6. COMPLAINTS TABLE
class Complaint(Base):
    __tablename__ = "complaints"

    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved')",
            name="ck_complaint_status"
        ),
        CheckConstraint(
            "priority IN ('P1', 'P2', 'P3')",
            name="ck_complaint_priority"
        ),
        Index("ix_complaints_customer_id", "customer_id"),
        Index("ix_complaints_parlour_id", "parlour_id"),
    )

    id = Column(Integer, primary_key=True, index=True)

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    parlour_id = Column(
        Integer,
        ForeignKey("parlours.id"),
        nullable=False
    )

    text = Column(Text, nullable=False)
    status = Column(String, nullable=False, default="open")

    true_category = Column(String, nullable=True)
    true_priority = Column(String, nullable=True)

    created_on = Column(String, nullable=False)

    category = Column(String, nullable=False, default="other")
    priority = Column(String, nullable=False, default="P3")
    sentiment = Column(String, nullable=False, default="neutral")
    summary = Column(String, nullable=False, default="")

    needs_review = Column(Boolean, nullable=False, default=False)
    embedding = Column(Text, nullable=False, default="[]")