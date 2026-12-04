"""SQLAlchemy tables for customers, catalog, purchases, and customer reviews."""
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class Customer(Base):
    __tablename__="customers"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(120))
    email: Mapped[str]=mapped_column(String(180), unique=True, index=True)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())

class Product(Base):
    __tablename__="products"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(160), index=True)
    category: Mapped[str]=mapped_column(String(80), index=True)
    description: Mapped[str]=mapped_column(Text, default="Freshly baked in our kitchen")
    price: Mapped[float]=mapped_column(Float)
    image_url: Mapped[str]=mapped_column(String(500), default="")
    stock: Mapped[int]=mapped_column(Integer, default=20)
    rating: Mapped[float]=mapped_column(Float, default=0)

class Order(Base):
    __tablename__="orders"
    id: Mapped[int]=mapped_column(primary_key=True)
    customer_name: Mapped[str]=mapped_column(String(120))
    email: Mapped[str]=mapped_column(String(180), index=True)
    total: Mapped[float]=mapped_column(Float)
    status: Mapped[str]=mapped_column(String(40), default="Received")
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())
    items: Mapped[list["OrderItem"]]=relationship(back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__="order_items"
    id: Mapped[int]=mapped_column(primary_key=True)
    order_id: Mapped[int]=mapped_column(ForeignKey("orders.id"))
    product_id: Mapped[int]=mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str]=mapped_column(String(160))
    quantity: Mapped[int]=mapped_column(Integer)
    unit_price: Mapped[float]=mapped_column(Float)
    order: Mapped[Order]=relationship(back_populates="items")

class Review(Base):
    __tablename__="reviews"
    id: Mapped[int]=mapped_column(primary_key=True)
    product_id: Mapped[int]=mapped_column(ForeignKey("products.id"), index=True)
    customer_name: Mapped[str]=mapped_column(String(120))
    rating: Mapped[int]=mapped_column(Integer)
    comment: Mapped[str]=mapped_column(Text)
    created_at: Mapped[DateTime]=mapped_column(DateTime, server_default=func.now())
