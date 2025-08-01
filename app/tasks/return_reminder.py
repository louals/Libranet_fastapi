# app/tasks/return_reminder.py
import asyncio
from datetime import datetime, timedelta
from app.config import db
from app.utils.mail import send_email  # You need to implement this

REMINDER_BEFORE_DAYS = 1  # days before due date to send reminder

async def check_due_loans():
    today = datetime.utcnow()
    reminder_date = today + timedelta(days=REMINDER_BEFORE_DAYS)
    
    # Find loans due soon or overdue
    loans = db.loans.find({
        "status": "active",
        "due_date": {"$lte": reminder_date}
    })

    async for loan in loans:
        user = await db.users.find_one({"_id": loan["user_id"]})
        book = await db.livres.find_one({"_id": loan["book_id"]})

        if user and book:
            due_date = loan["due_date"].strftime("%Y-%m-%d")
            subject = f"Reminder: Book '{book['titre']}' is due soon"
            body = f"Bonjour {user['prenom']},\n\nVotre livre '{book['titre']}' est à retourner avant le {due_date}.\n\nMerci.\n- LibraNet"
            await send_email(user["email"], subject, body)

# Background task
async def start_reminder_loop():
    while True:
        try:
            await check_due_loans()
        except Exception as e:
            print("[Reminder Error]", str(e))
        await asyncio.sleep(86400)  # wait 24h
