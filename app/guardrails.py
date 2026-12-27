"""Every add, preview and order must pass through these checks."""
HIGH_VALUE = 2000

class Blocked(Exception):
    pass

def _key(a: str) -> str:
    a = a.strip().lower().replace(" ", "_").replace("-", "_")
    return {"peanuts": "peanut", "tree_nuts": "tree_nut", "milk": "dairy", "wheat": "gluten", "eggs": "egg", "soya": "soy"}.get(a, a)

def check_dish(user, dish: dict) -> None:
    """dish needs: is_veg, is_egg, is_jain (bools) and allergens (list, or None if unknown)."""
    if user.allergens:
        if dish.get("allergens") is None:
            raise Blocked("Allergen information is missing for this dish")
        hit = {_key(a) for a in user.allergens} & {_key(a) for a in dish["allergens"]}
        if hit:
            raise Blocked(f"Contains your allergen: {', '.join(sorted(hit))}")
    veg = dish.get("is_veg") is True
    allowed = {
        "nonveg": True,
        "veg": veg,
        "eggetarian": veg or dish.get("is_egg") is True,
        "jain": veg and dish.get("is_jain") is True,
    }
    if not allowed.get(user.diet, False):
        raise Blocked(f"Not allowed for a {user.diet} diet")

def check_total(total: int, budget: int, high_value_ok: bool = False) -> None:
    if total > HIGH_VALUE and not high_value_ok:
        raise Blocked(f"Total ₹{total} is above ₹{HIGH_VALUE} (budget ₹{budget}); please confirm again")
    if total > budget:
        raise Blocked(f"Total ₹{total} is over your budget of ₹{budget}")
