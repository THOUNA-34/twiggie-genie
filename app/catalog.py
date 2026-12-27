import math
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from .db import Session
from .guardrails import Blocked, check_dish
from .models import Dish, Restaurant

IST = timezone(timedelta(hours=5, minutes=30))
CITY_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "new delhi": "Delhi", "madras": "Chennai"}

def city_name(city: str) -> str:
    c = city.strip().lower()
    return CITY_ALIASES.get(c, c.title())

def is_open(r, now=None) -> bool:
    now = (now or datetime.now(IST)).strftime("%H:%M")
    start, end = r.open_hours.split("-")
    inside = start <= now < end if start < end else now >= start or now < end
    return r.is_open and inside

def km(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))

def facts(d) -> dict:
    allergens = list(d.allergens)
    if d.veg_type == "egg" and "egg" not in allergens:
        allergens.append("egg")
    return {"is_veg": d.veg_type == "veg", "is_egg": d.veg_type == "egg",
            "is_jain": d.jain_friendly, "allergens": allergens}

def safe(user, d) -> bool:
    try:
        check_dish(user, facts(d))
        return True
    except Blocked:
        return False

def dish_view(d) -> dict:
    return {k: getattr(d, k) for k in ("id", "name", "veg_type", "jain_friendly",
            "spice_level", "allergens", "price", "rating", "prep_minutes")}

def menu(user, restaurant_id: str) -> list[dict]:
    with Session() as s:
        rows = s.scalars(select(Dish).where(Dish.restaurant_id == restaurant_id)).all()
    return [dish_view(d) for d in rows if safe(user, d)]

def search(user, cuisine=None, max_price=None, min_rating=0, max_eta=None, min_spice=0, veg_only=False, query=None):
    with Session() as s:
        everywhere = s.scalars(select(Restaurant).where(Restaurant.city == city_name(user.city))).all()
        if not everywhere:
            return []
        # No geocoding yet: the user is assumed to be at the centre of their city's restaurants.
        home = (sum(r.lat for r in everywhere) / len(everywhere), sum(r.lng for r in everywhere) / len(everywhere))
        out = []
        for r in everywhere:
            if not is_open(r) or r.rating < min_rating or (cuisine and r.cuisine.lower() != cuisine.lower()):
                continue
            travel = math.ceil(km(home, (r.lat, r.lng)) * 3)  # 20 km/h
            dishes = []
            for d in s.scalars(select(Dish).where(Dish.restaurant_id == r.id)):
                eta = d.prep_minutes + travel
                if (safe(user, d) and (not query or query.lower() in d.name.lower()) and d.spice_level >= min_spice and (not veg_only or d.veg_type == "veg")
                        and (max_price is None or d.price <= max_price) and (max_eta is None or eta <= max_eta)):
                    dishes.append({**dish_view(d), "eta_minutes": eta})
            if dishes:
                dishes.sort(key=lambda x: -x["rating"])
                out.append({"id": r.id, "name": r.name, "cuisine": r.cuisine, "rating": r.rating, "dishes": dishes[:3]})
    return sorted(out, key=lambda r: -r["rating"])[:10]
