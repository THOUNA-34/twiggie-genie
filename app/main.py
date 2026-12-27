import contextlib
import uuid
from typing import Literal
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from . import auth, catalog, orders
from .guardrails import Blocked
from fastapi.responses import JSONResponse
from mcp.server.transport_security import TransportSecuritySettings
from .mcp_server import mcp
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from . import genie

STATIC = Path(__file__).parent / "static"
from .db import Base, Session, engine
from .models import User

Base.metadata.create_all(engine)
# Every MCP request needs a bearer token, so the localhost-only Host check is off for deployment.
mcp_app = mcp.streamable_http_app(stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))

@contextlib.asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Twiggy", lifespan=lifespan)

@app.middleware("http")
async def mcp_auth(request, call_next):
    if request.url.path.startswith("/mcp"):
        try:
            auth.user_from_token(request.headers.get("authorization", "").removeprefix("Bearer "))
        except HTTPException:
            return JSONResponse({"detail": "Missing or invalid bearer token"}, status_code=401)
    return await call_next(request)

class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: int = Field(gt=0)
    address: str = ""

class Signup(Profile):
    email: str
    password: str = Field(min_length=8, max_length=64)

class Login(BaseModel):
    email: str
    password: str = Field(max_length=64)

def create_user(email: str, password: str, p: dict) -> User:
    with Session() as s:
        if s.scalar(select(User).where(User.email == email)):
            raise HTTPException(409, "Email already registered")
        user = User(email=email, password_hash=auth.hash_password(password), **p)
        s.add(user)
        s.commit()
        return user

@app.post("/api/signup")
def signup(b: Signup):
    user = create_user(b.email.lower(), b.password, b.model_dump(exclude={"email", "password"}))
    return {"token": auth.make_token(user.id)}

@app.post("/api/login")
def login(b: Login):
    with Session() as s:
        user = s.scalar(select(User).where(User.email == b.email.lower()))
    if not user or not auth.verify_password(b.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": auth.make_token(user.id)}

@app.post("/api/eval/token")
def eval_token(p: Profile):
    user = create_user(f"eval-{uuid.uuid4().hex}@test.local", uuid.uuid4().hex, p.model_dump())
    return {"token": auth.make_token(user.id)}

@app.get("/api/me")
def me(user: User = Depends(auth.current_user)):
    return {k: getattr(user, k) for k in ("email", "diet", "allergens", "city", "budget", "address")}

@app.get("/api/restaurants")
def restaurants(cuisine: str | None = None, max_price: int | None = None, min_rating: float = 0,
                max_eta: int | None = None, min_spice: int = 0, veg_only: bool = False,
                user: User = Depends(auth.current_user)):
    return catalog.search(user, cuisine, max_price, min_rating, max_eta, min_spice, veg_only)

@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str, user: User = Depends(auth.current_user)):
    return catalog.menu(user, restaurant_id)

@app.exception_handler(Blocked)
def blocked(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=400)

class Item(BaseModel):
    dish_id: str
    quantity: int = 1

class Preview(BaseModel):
    budget: int | None = Field(None, gt=0)
    confirm_high_value: bool = False

class Place(BaseModel):
    confirmation_id: str

@app.get("/api/cart")
def get_cart(user: User = Depends(auth.current_user)):
    return orders.view_cart(user)

@app.post("/api/cart")
def add(b: Item, user: User = Depends(auth.current_user)):
    return orders.add_to_cart(user, b.dish_id, b.quantity)

@app.post("/api/orders/preview")
def preview(b: Preview, user: User = Depends(auth.current_user)):
    return orders.preview_order(user, b.budget, b.confirm_high_value)

@app.post("/api/orders")
def place(b: Place, user: User = Depends(auth.current_user)):
    return orders.place_order(user, b.confirmation_id)

@app.get("/api/orders/{order_id}")
def track(order_id: int, user: User = Depends(auth.current_user)):
    return orders.track_order(user, order_id)

@app.post("/api/orders/{order_id}/cancel")
def cancel(order_id: int, user: User = Depends(auth.current_user)):
    return orders.cancel_order(user, order_id)

app.include_router(genie.router)
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

# Keep this last: it serves /mcp and would hide any route added after it.
app.mount("/", mcp_app)
