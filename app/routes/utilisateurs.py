from fastapi import APIRouter, HTTPException, status
from typing import List
from app.models.utilisateurs import ChangePassword, UtilisateurCreate, UtilisateurOut, UtilisateurBase
from app.crud.utilisateurs import (
    create_utilisateur, get_utilisateur_by_id,
    get_utilisateurs, update_utilisateur, delete_utilisateur
)
from app.utils.security import get_current_worker,get_current_admin_user, get_current_user, hash_password, verify_password
from fastapi import Depends
from app.config import db

router = APIRouter(prefix="/utilisateurs", tags=["Utilisateurs"])

@router.post("/create", status_code=status.HTTP_201_CREATED, response_model=dict, dependencies=[Depends(get_current_admin_user)])
async def create_user(utilisateur: UtilisateurCreate):
    user_id = await create_utilisateur(utilisateur)
    return {"id": user_id}

@router.get("/get-all", response_model=List[UtilisateurOut] , dependencies=[Depends(get_current_admin_user)])
async def list_users():
    return await get_utilisateurs()

@router.get("/get-by-id/{user_id}", response_model=UtilisateurOut)
async def read_user(user_id: str, current_user=Depends(get_current_user)):
    if str(current_user["_id"]) != user_id and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="You do not have permission to perform this action")
    
    return await get_utilisateur_by_id(user_id)

@router.put("/edit/{user_id}", response_model=UtilisateurOut)
async def update_user(user_id: str, utilisateur: UtilisateurBase, current_user=Depends(get_current_user)):
    if str(current_user["_id"]) != user_id and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="You do not have permission to perform this action")
    
    return await update_utilisateur(user_id, utilisateur)

@router.delete("/delete/{user_id}", status_code=status.HTTP_204_NO_CONTENT , dependencies=[Depends(get_current_admin_user)])
async def delete_user(user_id: str):
    await delete_utilisateur(user_id)
    return

@router.post("/change-password", response_model=dict)
async def change_password(data: ChangePassword, user=Depends(get_current_user)):
    user_in_db = await db.users.find_one({"_id": user["_id"]})
    
    if not user_in_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not verify_password(data.old_password, user_in_db["mot_de_passe"]):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    
    new_hashed = hash_password(data.new_password)

    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"mot_de_passe": new_hashed}}
    )

    return {"message": "Password updated successfully"}

@router.get("/get-user-info/{user_id}", response_model=UtilisateurOut, dependencies=[Depends(get_current_worker)])
async def get_user_info(user_id: str):
    user = await get_utilisateur_by_id(user_id)
    if not user:
        raise HTTPException(404, "User not found")
    return user