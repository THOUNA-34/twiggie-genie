import os, time
import bcrypt, jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from .db import Session
from .models import User

SECRET = os.getenv("JWT_SECRET", "dev-only-secret-change-me-before-deploy")
bearer = HTTPBearer()

def hash_password(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()

def verify_password(p: str, h: str) -> bool:
    return bcrypt.checkpw(p.encode(), h.encode())

def make_token(user_id: int) -> str:
    return jwt.encode({"sub": str(user_id), "exp": int(time.time()) + 7 * 86400}, SECRET, algorithm="HS256")

def user_from_token(token: str) -> User:
    try:
        uid = int(jwt.decode(token, SECRET, algorithms=["HS256"])["sub"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")
    with Session() as s:
        user = s.get(User, uid)
    if not user:
        raise HTTPException(401, "Unknown user")
    return user

def current_user(cred=Depends(bearer)) -> User:
    return user_from_token(cred.credentials)
