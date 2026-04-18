import os
import motor.motor_asyncio
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
client = motor.motor_asyncio.AsyncIOMotorClient(
    MONGO_URI,
    tls=True,
    tlsAllowInvalidCertificates=True
)

db = client["scroll_ai_tracker"]
insights_collection = db.insights     # Stores ProcessedInsight
interactions_collection = db.raw_data # Optionally store raw lightweight interactions

async def is_duplicate_insight(image_hash: str) -> bool:
    """Check if an insight for this exact image already exists."""
    if not image_hash:
        return False
    # Only exact match for DB speed, utils.is_duplicate_hash handles fuzzy
    existing = await insights_collection.find_one({"image_hash": image_hash})
    return existing is not None

async def store_insight(insight_dict: dict):
    """Store the structured insight to MongoDB."""
    await insights_collection.insert_one(insight_dict)

async def get_recent_insights(limit: int = 50):
    """Fetch recent insights for Dashboard or RAG."""
    cursor = insights_collection.find().sort("timestamp", -1).limit(limit)
    return await cursor.to_list(length=limit)
from fastapi import FastAPI
app = FastAPI()
