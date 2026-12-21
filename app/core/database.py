"""MongoDB connection, collection handles and index setup."""
from datetime import datetime, timezone

import gridfs
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ASCENDING, GEOSPHERE, MongoClient

from .config import get_settings

S = get_settings()
client = MongoClient(S.mongo_uri, serverSelectionTimeoutMS=8000)
db = client[S.mongo_db_name]
photo_fs = gridfs.GridFS(db, collection="photos")   # profile photos live in MongoDB (GridFS)


def now() -> datetime:
    """Naive UTC timestamp (what we store in MongoDB)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def oid(v) -> ObjectId | None:
    """Parse an ObjectId from any value; None if invalid."""
    try:
        return ObjectId(str(v))
    except (InvalidId, TypeError):
        return None


def init_indexes() -> None:
    db.users.create_index("phone", unique=True)
    db.profiles.create_index("user_id", unique=True)
    db.profiles.create_index([("loc", GEOSPHERE)])          # nearest-first discovery
    db.swipes.create_index([("from_id", ASCENDING), ("to_id", ASCENDING)], unique=True)
    db.swipes.create_index([("to_id", ASCENDING), ("action", ASCENDING)])   # "who liked me" lookups
    db.swipe_quota.create_index("created_at", expireAfterSeconds=3 * 86400)
    db.matches.create_index([("a", ASCENDING), ("b", ASCENDING)], unique=True)
    db.matches.create_index("b")
    db.messages.create_index([("match_id", ASCENDING), ("_id", ASCENDING)])
    db.blocks.create_index([("blocker_id", ASCENDING), ("blocked_id", ASCENDING)], unique=True)
    db.blocks.create_index("blocked_id")
