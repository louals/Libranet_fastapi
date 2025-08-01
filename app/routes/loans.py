from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from app.crud.loan import create_loan, return_loan, get_loans_by_user, get_all_loans
from app.models.loans import LoanCreate, LoanOut
from app.utils.security import get_current_user, get_current_worker
from typing import List
from datetime import datetime
from app.config import STRIPE_SECRET_KEY
import stripe
from app.config import db

stripe.api_key = STRIPE_SECRET_KEY

router = APIRouter(prefix="/loans", tags=["Loans"])

@router.post("/create", response_model=LoanOut)
async def create_loan_route(data: LoanCreate, clerk=Depends(get_current_user)):
    # 🔐 1. Check permission
    if clerk["role"] not in ["clerk", "admin"]:
        raise HTTPException(403, detail="Only clerks can create loans")

    # 📦 2. Fetch the reservation
    reservation = await db.reservations.find_one({"_id": ObjectId(data.reservation_id)})
    if not reservation:
        raise HTTPException(404, "Reservation not found")

    # 🛑 3. Check if a loan is already linked
    if reservation.get("linked_loan_id"):
        raise HTTPException(400, detail="Loan already created for this reservation")

    # 👤 4. Get the real user from the reservation
    real_user_id = reservation["user_id"]

    # 🔁 5. Create the loan
    loan = await create_loan(real_user_id, data.reservation_id, data.book_id)

    # 🔗 6. Update the reservation with linked loan ID
    await db.reservations.update_one(
        {"_id": ObjectId(data.reservation_id)},
        {"$set": {"linked_loan_id": loan["_id"], "status": "loaned"}}
    )

    return loan

@router.post("/return/{loan_id}")
async def return_loan_route(loan_id: str, user=Depends(get_current_user)):
    if user["role"] not in ["clerk", "admin"]:
        raise HTTPException(403, detail="Only staff can process returns")
    
    return await return_loan(loan_id)

@router.get("/me", response_model=List[LoanOut])
async def get_my_loans(user=Depends(get_current_user)):
    loans = await get_loans_by_user(user["_id"])
    return loans

@router.get("/all", response_model=List[LoanOut], dependencies=[Depends(get_current_worker)])
async def get_all_loans_route():
    loans = await get_all_loans()
    return loans

@router.post("/loans/pay-fine/{loan_id}")
async def pay_fine(loan_id: str, user: dict = Depends(get_current_user)):
    user_email = user["sub"]
    user_in_db = await db.users.find_one({"email": user_email})
    if not user_in_db:
        raise HTTPException(404, "User not found")

    loan = await db.loans.find_one({"_id": ObjectId(loan_id), "user_id": str(user_in_db["_id"])})
    if not loan:
        raise HTTPException(404, "Loan not found")

    if loan.get("fine", 0) == 0:
        return {"message": "No fine to pay"}

    if loan.get("fine_paid", False):
        return {"message": "Fine already paid"}

    session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        line_items=[{
            'price_data': {
                'currency': 'cad',
                'product_data': {
                    'name': f'Fine payment for loan {loan_id}',
                },
                'unit_amount': int(loan["fine"] * 100),
            },
            'quantity': 1,
        }],
        mode='payment',
        success_url='http://localhost:5173/fine-success?session_id={CHECKOUT_SESSION_ID}',
        cancel_url='http://localhost:5173/fine-cancel',
    )

    await db.loans.update_one(
        {"_id": ObjectId(loan_id)},
        {"$set": {"fine_payment_session_id": session.id, "fine_paid": False}}
    )

    return {"checkout_url": session.url}

@router.get("/confirm-fine")
async def confirm_fine_payment(session_id: str):
    try:
        session = stripe.checkout.Session.retrieve(session_id)

        if session.payment_status == "paid":
            result = await db.loans.update_one(
                {"fine_payment_session_id": session_id},
                {"$set": {"fine_paid": True}}
            )
            if result.modified_count == 1:
                return {"message": "Fine payment confirmed ✅"}
            else:
                raise HTTPException(status_code=404, detail="Loan not found or already updated")
        else:
            raise HTTPException(status_code=400, detail="Payment not completed")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
            

