import logging
from motor.motor_asyncio import AsyncIOMotorClient
from src.core.config import MONGODB_URI, MONGODB_DB_NAME
from src.core.exceptions import DatabaseConnectionError

logger = logging.getLogger(__name__)

class DatabaseService:
    client: AsyncIOMotorClient = None
    db = None

    @classmethod
    def connect(cls):
        if cls.client is None:
            logger.info("Connecting to MongoDB...")
            cls.client = AsyncIOMotorClient(MONGODB_URI)
            cls.db = cls.client[MONGODB_DB_NAME]

    @classmethod
    async def get_tasks(cls, limit: int = 50):
        if cls.db is None:
            cls.connect()
            
        logger.info("Fetching tasks from MongoDB...")
        try:
            cursor = cls.db.tasks.find().sort("timestamp", -1).limit(limit)
            tasks = []
            async for document in cursor:
                # Convert ObjectId to string
                document["id"] = str(document["_id"])
                del document["_id"]
                tasks.append(document)
            return tasks
        except Exception as e:
            logger.error(f"Error fetching tasks from MongoDB: {e}")
            raise DatabaseConnectionError(str(e))

def get_db_service() -> DatabaseService:
    """Dependency injection function to provide DatabaseService."""
    return DatabaseService()
