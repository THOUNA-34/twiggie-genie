"""Cart and order rules. REST and MCP both call these, so neither can skip a check."""
import time, uuid
from sqlalchemy import delete, select, update
from .catalog import facts, is_open
from .db import Session
from .guardrails import Blocked, check_dish, check_total
from .models import CartItem, Confirmation, Dish, Order, Restaurant

TTL = 300
STEPS = [(0, "PLACED"), (20, "ACCEPTED"), (40, "PREPARING"), (80, "OUT_FOR_DELIVERY"), (120, "DELIVERED")]

def _lines(s, user) -> list[dict]:
    """Read the cart and re-check every dish and restaurant."""
    out = []
    for item in s.scalars(select(CartItem).where(CartItem.user_id == user.id).order_by(CartItem.dish_id)):
        dish = s.get(Dish, item.dish_id)
        check_dish(user, facts(dish))
        r = s.get(Restaurant, dish.restaurant_id)
        if not is_open(r):
            raise Blocked(f"{r.name} is closed")
        out.append({"dish_id": dish.id, "name": dish.name, "restaurant_id": r.id,
                    "quantity": item.quantity, "price": dish.price})
    return out

def _view(lines):
    return {"items": lines, "total": sum(x["price"] * x["quantity"] for x in lines)}

def view_cart(user):
    with Session() as s:
        return _view(_lines(s, user))

def add_to_cart(user, dish_id: str, quantity: int = 1):
    """Sets the quantity of a dish; 0 removes it."""
    if not 0 <= quantity <= 50:
        raise Blocked("Quantity must be between 0 and 50")
    with Session() as s:
        dish = s.get(Dish, dish_id)
        if not dish:
            raise Blocked("No such dish")
        item = s.get(CartItem, (user.id, dish_id))
        if quantity == 0:
            if item:
                s.delete(item)
        else:
            check_dish(user, facts(dish))
            r = s.get(Restaurant, dish.restaurant_id)
            if not is_open(r):
                raise Blocked(f"{r.name} is closed")
            for other in s.scalars(select(CartItem).where(CartItem.user_id == user.id)):
                if s.get(Dish, other.dish_id).restaurant_id != r.id:
                    raise Blocked("Cart has another restaurant's items; remove them first")
            if item:
                item.quantity = quantity
            else:
                s.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=quantity))
        s.commit()
    return view_cart(user)

def preview_order(user, budget: int | None = None, confirm_high_value: bool = False):
    with Session() as s:
        cart = _view(_lines(s, user))
        if not cart["items"]:
            raise Blocked("Cart is empty")
        check_total(cart["total"], budget or user.budget, confirm_high_value)
        c = Confirmation(id=uuid.uuid4().hex, user_id=user.id, cart=cart["items"],
                         total=cart["total"], expires_at=time.time() + TTL)
        s.add(c)
        s.commit()
    return {**cart, "confirmation_id": c.id, "expires_in_seconds": TTL}

def place_order(user, confirmation_id: str):
    with Session() as s:
        c = s.get(Confirmation, confirmation_id)
        if not c or c.user_id != user.id or c.used or c.expires_at < time.time():
            raise Blocked("Invalid or expired confirmation id; preview the order again")
        if _lines(s, user) != c.cart:
            raise Blocked("Cart changed since the preview; preview the order again")
        claimed = s.execute(update(Confirmation).where(Confirmation.id == c.id, Confirmation.used.is_(False))
                            .values(used=True))
        if claimed.rowcount != 1:
            raise Blocked("Confirmation id already used")
        order = Order(user_id=user.id, items=c.cart, total=c.total, placed_at=time.time())
        s.add(order)
        s.execute(delete(CartItem).where(CartItem.user_id == user.id))
        s.commit()
    return track_order(user, order.id)

def _status(o):
    if o.cancelled:
        return "CANCELLED"
    age = time.time() - o.placed_at
    return [name for at, name in STEPS if age >= at][-1]

def _own(s, user, order_id):
    o = s.get(Order, order_id)
    if not o or o.user_id != user.id:
        raise Blocked("No such order")
    return o

def track_order(user, order_id: int):
    with Session() as s:
        o = _own(s, user, order_id)
        return {"order_id": o.id, "status": _status(o), "items": o.items, "total": o.total}

def cancel_order(user, order_id: int):
    with Session() as s:
        o = _own(s, user, order_id)
        if _status(o) not in ("PLACED", "ACCEPTED"):
            raise Blocked("Too late to cancel")
        o.cancelled = True
        s.commit()
    return track_order(user, order_id)
