from fastapi import APIRouter, Depends, HTTPException
from typing import List
from src.core.security import get_api_key
from src.services.database import DatabaseService, get_db_service
from src.models.schemas import PinMessageRequest
import datetime

router = APIRouter(prefix="/pins", tags=["Pins"])

@router.post("", dependencies=[Depends(get_api_key)])
async def pin_message(request: PinMessageRequest, db: DatabaseService = Depends(get_db_service)):
    """Pins a message for a specific thread."""
    if db.db is None:
        db.connect()
        
    pin_data = {
        "thread_id": request.thread_id,
        "message_content": request.message_content,
        "role": request.role,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
    
    try:
        result = await db.db.pinned_messages.insert_one(pin_data)
        return {"status": "success", "pin_id": str(result.inserted_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{thread_id}", dependencies=[Depends(get_api_key)])
async def get_pinned_messages(thread_id: str, db: DatabaseService = Depends(get_db_service)):
    """Fetches all pinned messages for a given thread."""
    if db.db is None:
        db.connect()
        
    try:
        cursor = db.db.pinned_messages.find({"thread_id": thread_id}).sort("timestamp", -1)
        pins = []
        async for doc in cursor:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            pins.append(doc)
        return pins
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
