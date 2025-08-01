from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.config import db
import re

router = APIRouter()
@router.get("/search")
async def search_books(
    query: Optional[str] = None,
    tags: Optional[List[str]] = Query(None),
    search_in_classification: bool = False
):
    """
    Search books by query and/or tags.
    
    Parameters:
    - query: Search in title, author, description (case-insensitive)
    - tags: List of tags to match (case-insensitive)
    - search_in_classification: Also search in classification field if True
    """
    search_filter = {}

    # Text search across multiple fields
    if query:
        search_filter["$or"] = [
            {"titre": {"$regex": query, "$options": "i"}},
            {"auteur": {"$regex": query, "$options": "i"}},
            {"description": {"$regex": query, "$options": "i"}},
        ]
        if search_in_classification:
            search_filter["$or"].append(
                {"classification": {"$regex": query, "$options": "i"}}
            )

    # Tag search with case-insensitive matching
    if tags:
        # Normalize tags to lowercase for consistent matching
        normalized_tags = [tag.lower() for tag in tags]
        
        tag_filter = {
            "$or": [
                # Match in tags array (case-insensitive)
                {"tags": {"$in": [re.compile(f"^{tag}$", re.IGNORECASE) for tag in tags]}},
            ]
        }
        
        # Optional: Also search in classification field
        if search_in_classification:
            tag_filter["$or"].append({
                "classification": {
                    "$regex": "|".join([re.escape(tag) for tag in tags]),
                    "$options": "i"
                }
            })
        
        # Combine with existing filters
        if "$or" in search_filter:
            search_filter = {
                "$and": [
                    search_filter,
                    tag_filter
                ]
            }
        else:
            search_filter.update(tag_filter)

    # Execute search
    books = []
    cursor = db.livres.find(search_filter)
    async for book in cursor:
        book["_id"] = str(book["_id"])
        books.append(book)

    return {
        "count": len(books),
        "results": books,
        "search_params": {
            "query": query,
            "tags": tags,
            "search_in_classification": search_in_classification
        }
    }
from bson import ObjectId
from fastapi.encoders import jsonable_encoder

@router.get("/debug/tags")
async def debug_tags():
    # Get first document and convert ObjectId to string
    sample = await db.livres.find_one()
    if not sample:
        return {"message": "No documents found in collection"}
    
    # Convert MongoDB document to JSON-serializable format
    sample["_id"] = str(sample["_id"])
    return jsonable_encoder(sample)

@router.get("/debug/all-tags")
async def debug_all_tags():
    try:
        # Get all unique tags from the collection
        tags = await db.livres.distinct("tags")
        return {"all_tags": tags}
    except Exception as e:
        # This will catch cases where the "tags" field doesn't exist
        return {"error": str(e), "message": "Could not retrieve tags - field may not exist"}