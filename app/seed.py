import json
from pathlib import Path
from .db import Base, Session, engine
from .models import Dish, Restaurant

DATA = Path(__file__).resolve().parent.parent / "data"

def seed():
    Base.metadata.create_all(engine)
    with Session() as s:
        for model, name in ((Restaurant, "restaurants"), (Dish, "dishes")):
            rows = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
            for row in rows:
                s.merge(model(**row))
            print(f"Loaded {len(rows)} {name}")
        s.commit()

if __name__ == "__main__":
    seed()
