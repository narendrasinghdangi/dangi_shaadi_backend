from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
import gridfs
from pymongo import ASCENDING, DESCENDING, GEOSPHERE, MongoClient

from .config import get_settings

S = get_settings()

client = MongoClient(S.mongo_uri, serverSelectionTimeoutMS=8000, tz_aware=False)
db = client[S.mongo_db_name]
users, profiles, swipes, quotas, matches, messages, blocks = (
    db.users, db.profiles, db.swipes, db.swipe_quota, db.matches, db.messages, db.blocks)

photo_fs = gridfs.GridFS(db, collection="photos")   # profile photos live in MongoDB (GridFS)


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def oid(v) -> ObjectId | None:
    try:
        return ObjectId(str(v))
    except (InvalidId, TypeError):
        return None


def init_db():
    users.create_index("phone", unique=True)
    profiles.create_index("user_id", unique=True)
    profiles.create_index([("loc", GEOSPHERE)])          # nearest-first discovery
    swipes.create_index([("from_id", ASCENDING), ("to_id", ASCENDING)], unique=True)
    quotas.create_index("created_at", expireAfterSeconds=3 * 86400)
    matches.create_index([("a", ASCENDING), ("b", ASCENDING)], unique=True)
    matches.create_index("b")
    messages.create_index([("match_id", ASCENDING), ("_id", ASCENDING)])
    blocks.create_index([("blocker_id", ASCENDING), ("blocked_id", ASCENDING)], unique=True)
    blocks.create_index("blocked_id")
