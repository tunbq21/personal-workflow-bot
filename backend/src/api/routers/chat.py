import logging
import uuid
from fastapi import APIRouter, BackgroundTasks, Query, Depends, Request
from sse_starlette.sse import EventSourceResponse

from src.models.schemas import ChatRequest
from src.services.queue import publish_task, stream_response
from src.core.security import get_api_key
from src.core.rate_limit import limiter

logger = logging.getLogger(__name__)
from src.services.database import DatabaseService, get_db_service
from fastapi import HTTPException


router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("", dependencies=[Depends(get_api_key)])
@limiter.limit("5/minute")
async def chat_endpoint(request: Request, chat_request: ChatRequest, background_tasks: BackgroundTasks, db: DatabaseService = Depends(get_db_service)):
    """Receives chat request, queues it to RabbitMQ, and returns a unique task_id."""
    task_id = str(uuid.uuid4())
    logger.info(
        f"Received chat request on thread {chat_request.thread_id}. Generated task_id: {task_id}"
    )

    # Fetch user settings
    if db.db is None:
        db.connect()
    
    settings = {"default_channels": ["facebook"]}
    try:
        db_settings = await db.db.user_settings.find_one({"_id": "global_settings"})
        if db_settings:
            settings["default_channels"] = db_settings.get("default_channels", ["facebook"])
    except Exception as e:
        logger.warning(f"Could not fetch user settings, defaulting to facebook: {e}")

    await publish_task(
        thread_id=chat_request.thread_id,
        message=chat_request.message,
        task_id=task_id,
        settings=settings
    )

    return {"task_id": task_id}


@router.get("/stream", dependencies=[Depends(get_api_key)])
async def chat_stream_endpoint(
    task_id: str = Query(
        ..., description="The task_id returned by POST /api/chat"
    ),
):
    """Establishes Server-Sent Events (SSE) stream to push AI tokens in real time."""
    logger.info(f"Establishing SSE stream for task_id: {task_id}")
    return EventSourceResponse(stream_response(task_id))


@router.get("/history/{thread_id}", dependencies=[Depends(get_api_key)])
async def get_chat_history(thread_id: str, db: DatabaseService = Depends(get_db_service)):
    """Fetches plain text chat history for a thread."""
    if db.db is None:
        db.connect()
        
    try:
        cursor = db.db.chat_messages.find({"thread_id": thread_id}).sort("timestamp", 1)
        messages = []
        async for doc in cursor:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            messages.append(doc)
        return messages
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/threads", dependencies=[Depends(get_api_key)])
async def get_threads(db: DatabaseService = Depends(get_db_service)):
    """Returns a list of unique thread IDs with their first user message as a preview title."""
    if db.db is None:
        db.connect()

    try:
        pipeline = [
            {"$sort": {"timestamp": 1}},
            {"$group": {
                "_id": "$thread_id",
                "preview": {"$first": "$content"},
                "created_at": {"$first": "$timestamp"},
                "last_updated": {"$last": "$timestamp"},
            }},
            {"$sort": {"last_updated": -1}},
            {"$limit": 50},
        ]
        threads = []
        async for doc in db.db.chat_messages.aggregate(pipeline):
            threads.append({
                "thread_id": doc["_id"],
                "preview": (doc.get("preview") or "New conversation")[:80],
                "created_at": doc.get("created_at"),
                "last_updated": doc.get("last_updated"),
            })
        return threads
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/threads/{thread_id}", dependencies=[Depends(get_api_key)])
async def delete_thread(thread_id: str, db: DatabaseService = Depends(get_db_service)):
    """Deletes all messages belonging to a thread."""
    if db.db is None:
        db.connect()

    try:
        result = await db.db.chat_messages.delete_many({"thread_id": thread_id})
        return {"status": "success", "deleted_count": result.deleted_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

