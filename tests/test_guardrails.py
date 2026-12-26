from types import SimpleNamespace as U
import pytest
from app.guardrails import Blocked, check_dish, check_total

DISH = {"is_veg": True, "is_egg": False, "is_jain": False, "allergens": ["Peanut"]}

@pytest.mark.parametrize("diet,allergens", [("veg", ["peanut"]), ("jain", [])])
def test_blocked(diet, allergens):
    with pytest.raises(Blocked):
        check_dish(U(diet=diet, allergens=allergens), DISH)

def test_allowed():
    check_dish(U(diet="veg", allergens=["soy"]), DISH)

def test_high_value_needs_second_yes():
    with pytest.raises(Blocked):
        check_total(2500, 3000)
    check_total(2500, 3000, high_value_ok=True)
