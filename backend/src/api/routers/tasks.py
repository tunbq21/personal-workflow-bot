from fastapi import APIRouter, Depends
from src.core.security import get_api_key
from src.services.database import DatabaseService, get_db_service

router = APIRouter(prefix="/tasks", tags=["Tasks"])

@router.get("", dependencies=[Depends(get_api_key)])
async def get_tasks_endpoint(db: DatabaseService = Depends(get_db_service)):
    """Fetches all task logs stored in MongoDB tasks collection."""
    return await db.get_tasks()
