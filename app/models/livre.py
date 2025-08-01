from pydantic import BaseModel
from typing import List, Optional


class LivreCreate(BaseModel):
    titre: str
    auteur: str
    description: str
    image_url: str
    purchase_price: float
    reservation_price: float
    stock: int
    tags: Optional[List[str]] = [] 


class LivreUpdate(BaseModel):
    titre: Optional[str]
    auteur: Optional[str]
    description: Optional[str]
    image_url: Optional[str]
    purchase_price: Optional[float]
    reservation_price: Optional[float]
    stock: Optional[int] = None

class LivreOut(BaseModel):
    id: str
    titre: str
    auteur: str
    description: str
    image_url: Optional[str]
    purchase_price: float
    reservation_price: float
    stock: int 
    tags: Optional[List[str]] = None

    class Config:
        orm_mode = True
