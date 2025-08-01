from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
from app.config import db
import traceback

router = APIRouter()

class ChatRequest(BaseModel):
    question: str
@router.post("/chatbot")
async def chatbot_answer(request: ChatRequest):
    try:
        # Fetch all books (limit to, say, 20 to keep prompt sane)
        cursor = db.livres.find().limit(20)
        all_books = []
        async for book in cursor:
            titre = book.get("titre", "Unknown Title")
            auteur = book.get("auteur", "Unknown Author")
            tags = ", ".join(book.get("tags", []))
            desc = book.get("description", "No description available")
            all_books.append(f"- {titre} by {auteur} (Tags: {tags}): {desc[:150]}...")

        if not all_books:
            return {"answer": "The library is currently empty."}

        prompt = f"""
You are an expert, friendly library AI assistant.


User question: "{request.question}"

Be clear, concise, and helpful.  
If you don't find an answer in these books, politely say you don't know.
and you were made by Louai Al sabbagh as a library assistant 
"""

        payload = {
            "model": "llama3.2:latest",
            "prompt": prompt,
            "max_tokens": 150
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post("http://localhost:11434/v1/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["text"].strip()

        return {"answer": answer}

    except Exception as e:
        error_trace = traceback.format_exc()
        print("Error in /chatbot:", error_trace)
        raise HTTPException(status_code=500, detail="Internal server error")
