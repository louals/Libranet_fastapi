# app/utils/security.py
from datetime import datetime, timedelta
from typing import Optional, List

from bson import ObjectId
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
import os

from app.config import db  # async MongoDB client

# ──────────────────────────────────────────────────────────────
#  ENV & PASSWORD HASHING
# ──────────────────────────────────────────────────────────────
load_dotenv()

SECRET: str = os.getenv("JWT_SECRET")
if not SECRET:
    raise RuntimeError("JWT_SECRET environment variable is not set")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# ──────────────────────────────────────────────────────────────
#  JWT CREATION
# ──────────────────────────────────────────────────────────────
def create_token(
    user_doc: dict,
    expires: timedelta = timedelta(hours=24),
) -> str:
    """
    Embed Mongo user _id AND role in the JWT payload.
    """
    payload = {
        "user_id": str(user_doc["_id"]),
        "role": user_doc.get("role", "user"),
        "sub": user_doc["email"],
        "exp": datetime.utcnow() + expires,
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")

# ──────────────────────────────────────────────────────────────
#  CURRENT USER DEPENDENCIES
# ──────────────────────────────────────────────────────────────
async def _decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    """
    Returns the FULL user document (with _id) so routes can grab user["_id"] and user["role"].
    """
    payload = await _decode_token(credentials.credentials)
    user_id: Optional[str] = payload.get("user_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user_id",
        )

    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user

# Generic role checker dependency factory
def require_role(*allowed_roles: List[str]):
    async def role_checker(user: dict = Depends(get_current_user)):
        if user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return user
    return role_checker

# Predefined role-based dependencies
get_current_admin_user = require_role("admin")
get_current_worker = require_role("clerk", "admin")
get_current_member = require_role("member", "worker", "admin")
