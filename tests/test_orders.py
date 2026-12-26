from types import SimpleNamespace as U
import pytest
from app import orders
from app.db import Base, engine
from app.guardrails import Blocked
from app.seed import seed

def test_order_flow(monkeypatch):
    Base.metadata.create_all(engine)
    seed()
    monkeypatch.setattr(orders, "is_open", lambda r: r.is_open)  # independent of the clock
    user = U(id=10**6 + int(__import__("time").time()), diet="veg", allergens=[], budget=500)
    orders.add_to_cart(user, "D0001", 1)
    cid = orders.preview_order(user)["confirmation_id"]
    orders.add_to_cart(user, "D0003", 1)
    with pytest.raises(Blocked):  # cart changed
        orders.place_order(user, cid)
    orders.add_to_cart(user, "D0003", 0)
    assert orders.place_order(user, cid)["status"] == "PLACED"
    with pytest.raises(Blocked):  # single use
        orders.place_order(user, cid)
