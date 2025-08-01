from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from app.models.utilisateurs import UtilisateurCreate, UtilisateurLogin, TokenResponse
from app.config import db
from app.utils.email import send_verification_email
from app.utils.security import (
    get_current_user,
    hash_password,
    verify_password,
    create_token,
)
from app.utils.token import create_email_verification_token, decode_verification_token

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(utilisateur: UtilisateurCreate):
    existing_user = await db.users.find_one({"email": utilisateur.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already used")

    user_data = utilisateur.dict()
    user_data["mot_de_passe"] = hash_password(user_data["mot_de_passe"])
    user_data["role"] = "user"
    user_data["is_active"] = False  # Unverified by default
    await db.users.insert_one(user_data)

    # Send verification email
    token = create_email_verification_token(utilisateur.email)
    await send_verification_email(utilisateur.email, token)

    return {
        "message": "User created successfully. Please verify your email before logging in."
    }


@router.post("/login", response_model=TokenResponse)
async def login(data: UtilisateurLogin):
    user_db = await db.users.find_one({"email": data.email})
    if not user_db or not verify_password(data.mot_de_passe, user_db["mot_de_passe"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user_db.get("is_active"):
        raise HTTPException(
            status_code=403, detail="Please verify your email before logging in"
        )

    token = create_token(user_db)
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    user = current_user.copy()
    if isinstance(user.get("_id"), ObjectId):
        user["_id"] = str(user["_id"])
    return user


@router.get("/verify-email")
async def verify_email(token: str):
    email = decode_verification_token(token)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired token")

    user = await db.users.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.get("is_active"):
        return {"message": "Account already verified"}

    await db.users.update_one({"email": email}, {"$set": {"is_active": True}})
    return {"message": "Email verified successfully"}
