from pydantic import BaseModel, EmailStr
from typing import Optional

class UtilisateurBase(BaseModel):
    nom: Optional[str]
    prenom: Optional[str]
    email: Optional[EmailStr]
    role: Optional[str] = "user"  # Default role is 'user'

class UtilisateurCreate(UtilisateurBase):
    mot_de_passe: str

class UtilisateurLogin(BaseModel):
    email: EmailStr
    mot_de_passe: str  

class UtilisateurOut(UtilisateurBase):
    id: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

from pydantic import BaseModel, Field

class ChangePassword(BaseModel):
    old_password: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6)
