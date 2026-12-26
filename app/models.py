from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    diet: Mapped[str]
    allergens: Mapped[list] = mapped_column(JSON, default=list)
    address: Mapped[str] = mapped_column(default="")
    city: Mapped[str]
    budget: Mapped[int]

class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str] = mapped_column(index=True)
    cuisine: Mapped[str]
    description: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]

class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(index=True)
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list] = mapped_column(JSON)
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]

class CartItem(Base):
    __tablename__ = "cart_items"
    user_id: Mapped[int] = mapped_column(primary_key=True)
    dish_id: Mapped[str] = mapped_column(primary_key=True)
    quantity: Mapped[int]

class Confirmation(Base):
    __tablename__ = "confirmations"
    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    cart: Mapped[list] = mapped_column(JSON)
    total: Mapped[int]
    expires_at: Mapped[float]
    used: Mapped[bool] = mapped_column(default=False)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(index=True)
    items: Mapped[list] = mapped_column(JSON)
    total: Mapped[int]
    placed_at: Mapped[float]
    cancelled: Mapped[bool] = mapped_column(default=False)
