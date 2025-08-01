from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from bson import ObjectId
import httpx

from app.config import db

router = APIRouter()

class DocToClassify(BaseModel):
    book_id: str
    title: str
    description: str

@router.post("/classify-doc")
async def classify_doc(doc: DocToClassify):
    try:
        book_oid = ObjectId(doc.book_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid book_id format")

    prompt = f"""You are an expert librarian AI. Only return a clean list of relevant tags for the following document. '{doc.title}' with description: {doc.description}. 
Only output a comma-separated list of tags. No explanation, no formatting, no intro/outro.

Tags:"""

    payload = {
        "model": "llama3.2:latest",
        "prompt": prompt,
        "max_tokens": 100
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("http://localhost:11434/v1/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        classification = data["choices"][0]["text"].strip()

        # Extract tag list
        tags = [tag.strip() for tag in classification.split(",") if tag.strip()]

        # Update MongoDB
        update_result = await db.livres.update_one(
            {"_id": book_oid},
            {
                "$set": {
                    "classification": classification,
                    "tags": tags
                }
            }
        )

        if update_result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Livre not found or not updated")

        updated_book = await db.livres.find_one({"_id": book_oid})
        updated_book["_id"] = str(updated_book["_id"])

        return {
            "message": "Classification saved!",
            "classification": classification,
            "tags": tags,
            "book": updated_book
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=f"Ollama error: {e.response.text}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
