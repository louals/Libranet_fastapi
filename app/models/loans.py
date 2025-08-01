from bson import ObjectId
from pydantic import BaseModel, Field, GetJsonSchemaHandler
from typing import Optional
from datetime import datetime

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)
    
    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler: GetJsonSchemaHandler):
        return {
            "type": "string",
            "pattern": "^[a-fA-F0-9]{24}$",
            "description": "MongoDB ObjectId",
        }

class LoanBase(BaseModel):
    user_id: PyObjectId
    book_id: PyObjectId
    reservation_id: Optional[PyObjectId] = None
    loan_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    status: str = Field(default="active")  # active, returned, late
    fine: Optional[float] = 0.0

class LoanCreate(BaseModel):
    reservation_id: Optional[str] = None
    book_id: Optional[str] = None

class LoanOut(LoanBase):
    id: PyObjectId = Field(alias="_id")

    model_config = {
        "populate_by_name": True,
        "json_encoders": {ObjectId: str}
    }
