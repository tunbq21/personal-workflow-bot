from fastapi import APIRouter, Depends, HTTPException
from src.core.security import get_api_key
from src.services.database import DatabaseService, get_db_service
from src.models.schemas import UserSettings

router = APIRouter(prefix="/settings", tags=["Settings"])

@router.post("", dependencies=[Depends(get_api_key)])
async def save_settings(settings: UserSettings, db: DatabaseService = Depends(get_db_service)):
    """Saves global user settings to the database."""
    if db.db is None:
        db.connect()
        
    try:
        # For a single-user system, we can just use a fixed ID or overwrite the first document
        # If it were a multi-user system, we would query by user_id
        await db.db.user_settings.update_one(
            {"_id": "global_settings"}, 
            {"$set": {"default_channels": settings.default_channels}}, 
            upsert=True
        )
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("", dependencies=[Depends(get_api_key)])
async def get_settings(db: DatabaseService = Depends(get_db_service)):
    """Fetches global user settings."""
    if db.db is None:
        db.connect()
        
    try:
        settings = await db.db.user_settings.find_one({"_id": "global_settings"})
        if settings:
            return {"default_channels": settings.get("default_channels", ["facebook"])}
        return {"default_channels": ["facebook"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
