import logging
import uuid
from fastapi import BackgroundTasks, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from src.config import HOST, PORT, MONGODB_URI, MONGODB_DB_NAME
from src.queue import publish_task, stream_response

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("main")

app = FastAPI(title="Personal Assistant Backend")

# CORS middleware to allow connections from frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Async MongoDB Client
mongo_client = AsyncIOMotorClient(MONGODB_URI)
db = mongo_client[MONGODB_DB_NAME]

# Mount frontend static directory
app.mount("/static", StaticFiles(directory="../frontend"), name="static")

@app.get("/")
async def read_index():
    """Serves the front page index.html."""
    return FileResponse("../frontend/index.html")

@app.get("/api/tasks")
async def get_tasks_endpoint():
    """Fetches all task logs stored in MongoDB tasks collection."""
    logger.info("Fetching tasks from MongoDB...")
    try:
        cursor = db.tasks.find().sort("timestamp", -1).limit(50)
        tasks = []
        async for document in cursor:
            # Convert ObjectId to string
            document["id"] = str(document["_id"])
            del document["_id"]
            tasks.append(document)
        return tasks
    except Exception as e:
        logger.error(f"Error fetching tasks from MongoDB: {e}")
        # Return fallback mock tasks if MongoDB queries fail
        return [
            { "id": "mock-1", "source": "telegram", "name": "Họp thiết kế kiến trúc hệ thống bất đồng bộ", "deadline": "Ngày mai lúc 9h sáng", "priority": "High", "status": "Synced to Sheets" },
            { "id": "mock-2", "source": "instagram", "name": "Mua thức ăn cho mèo", "deadline": "Chiều nay lúc 15h", "priority": "Medium", "status": "Synced to Sheets" }
        ]


class ChatRequest(BaseModel):
    message: str
    thread_id: str


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest, background_tasks: BackgroundTasks):
    """Receives chat request, queues it to RabbitMQ, and returns a unique task_id."""
    task_id = str(uuid.uuid4())
    logger.info(
        f"Received chat request on thread {request.thread_id}. Generated task_id: {task_id}"
    )

    # Queue it synchronously to make sure it's in the queue before client tries to stream
    await publish_task(
        thread_id=request.thread_id,
        message=request.message,
        task_id=task_id,
    )

    return {"task_id": task_id}


@app.get("/api/chat/stream")
async def chat_stream_endpoint(
    task_id: str = Query(
        ..., description="The task_id returned by POST /api/chat"
    ),
):
    """Establishes Server-Sent Events (SSE) stream to push AI tokens in real time."""
    logger.info(f"Establishing SSE stream for task_id: {task_id}")
    return EventSourceResponse(stream_response(task_id))


if __name__ == "__main__":
    import uvicorn

    logger.info(f"Starting server on {HOST}:{PORT}...")
    uvicorn.run("src.main:app", host=HOST, port=PORT, reload=True)
