import logging

from langgraph.checkpoint.mongodb import MongoDBSaver
from pymongo import MongoClient

from src.config import MONGODB_DB_NAME, MONGODB_URI

logger = logging.getLogger(__name__)


def get_checkpointer() -> MongoDBSaver:
    """
    Initializes and returns the MongoDB checkpointer.
    Attempts to connect and runs checkpointer.setup() to build indexes.
    """
    try:
        # Mask credentials in logs if any
        safe_uri = MONGODB_URI
        if "@" in MONGODB_URI:
            parts = MONGODB_URI.split("@")
            safe_uri = "mongodb+srv://*****@" + parts[-1]

        logger.info(f"Connecting to MongoDB at {safe_uri}...")
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        # Test connection
        client.admin.command("ping")
        logger.info("Successfully connected to MongoDB.")

        checkpointer = MongoDBSaver(client, db_name=MONGODB_DB_NAME)
        logger.info(f"MongoDB checkpointer initialized on database: {MONGODB_DB_NAME}")
        return checkpointer
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise e

def get_db():
    client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
    return client[MONGODB_DB_NAME]
