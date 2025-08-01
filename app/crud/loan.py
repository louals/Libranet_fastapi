from datetime import datetime, timedelta
from bson import ObjectId
import stripe
from app.config import db
from fastapi import HTTPException
from typing import Optional

from app.crud.reservation import convert_objectid_to_str

def to_object_id(id_or_obj):
    return id_or_obj if isinstance(id_or_obj, ObjectId) else ObjectId(id_or_obj)

async def create_loan(user_id: str, reservation_id: Optional[str] = None, book_id: Optional[str] = None):
    if not reservation_id and not book_id:
        raise HTTPException(status_code=400, detail="Must provide reservation_id or book_id")

    reservation = None
    if reservation_id:
        reservation = await db.reservations.find_one({"_id": to_object_id(reservation_id)})
        if not reservation or reservation.get("status") != "success":
            raise HTTPException(status_code=400, detail="Invalid or unpaid reservation")
        book_id = reservation["livre_id"]

    book = await db.livres.find_one({"_id": to_object_id(book_id)})
    if not book or book.get("stock", 0) < 1:
        raise HTTPException(status_code=400, detail="Book not available for loan")

    loan_date = datetime.utcnow()
    # Use reservation date_fin if exists, else default 14 days from now
    if reservation and "date_fin" in reservation:
        due_date = datetime.fromisoformat(reservation["date_fin"])
    else:
        due_date = loan_date + timedelta(days=14)

    loan_doc = {
        "user_id": to_object_id(user_id),
        "book_id": to_object_id(book_id),
        "reservation_id": to_object_id(reservation_id) if reservation_id else None,
        "loan_date": loan_date,
        "due_date": due_date,
        "return_date": None,
        "status": "active",
        "fine": 0.0,
        "fine_paid": False
    }

    result = await db.loans.insert_one(loan_doc)

    # Decrement book stock by 1
    await db.livres.update_one({"_id": to_object_id(book_id)}, {"$inc": {"stock": -1}})

    if reservation_id:
        await db.reservations.update_one(
            {"_id": to_object_id(reservation_id)},
            {
                "$set": {
                    "linked_loan_id": result.inserted_id,
                    "status": "loaned"  # <--- Here’s the important update to mark it as loaned
                }
            }
        )

    loan_doc["_id"] = result.inserted_id
    return loan_doc

async def return_loan(loan_id: str, return_date: Optional[datetime] = None):
    loan = await db.loans.find_one({"_id": to_object_id(loan_id)})
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")

    if loan.get("status") != "active":
        raise HTTPException(status_code=400, detail="Loan is not active or already returned")

    return_date = return_date or datetime.utcnow()
    due_date = loan.get("due_date")

    if isinstance(due_date, str):
        due_date = datetime.fromisoformat(due_date)

    fine = 0.0
    if return_date > due_date:
        days_late = (return_date - due_date).days
        fine = days_late * 2  # 💰 $2 per day

    # 🔄 Update loan
    await db.loans.update_one(
        {"_id": to_object_id(loan_id)},
        {"$set": {
            "return_date": return_date,
            "status": "returned" if fine == 0 else "late",
            "fine": fine,
            "fine_paid": fine == 0
        }}
    )

    # 📦 Return stock to book
    await db.livres.update_one(
        {"_id": loan["book_id"]},
        {"$inc": {"stock": 1}}
    )

    # 🟡 Update reservation status to returned
    await db.reservations.update_one(
        {"_id": loan["reservation_id"]},
        {"$set": {"status": "returned"}}
    )

    # 🧾 Return updated loan
    updated_loan = await db.loans.find_one({"_id": to_object_id(loan_id)})
    return {
        "message": "Book returned successfully ✅",
        "fine": fine,
        "loan": convert_objectid_to_str(updated_loan)
    }

async def get_loans_by_user(user_id: str):
    cursor = db.loans.find({"user_id": to_object_id(user_id)})
    loans = []
    async for loan in cursor:
        loans.append(loan)
    return loans

async def get_all_loans():
    cursor = db.loans.find()
    loans = []
    async for loan in cursor:
        loans.append(loan)
    return loans
