from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from ..core.database import db, now

col = db.swipes
quota_col = db.swipe_quota


def target_ids(uid: ObjectId) -> set[ObjectId]:
    """Everyone this user has already swiped on."""
    return {s["to_id"] for s in col.find({"from_id": uid}, {"to_id": 1})}


def liked_ids(uid: ObjectId) -> set[ObjectId]:
    """Everyone this user has already liked (a skipped/'pass' profile may be shown again)."""
    return {s["to_id"] for s in col.find({"from_id": uid, "action": "like"}, {"to_id": 1})}


def liked_me_ids(uid: ObjectId) -> set[ObjectId]:
    """Everyone who has liked this user."""
    return {s["from_id"] for s in col.find({"to_id": uid, "action": "like"}, {"from_id": 1})}


def likers_with_time(uid: ObjectId) -> dict[ObjectId, object]:
    """{liker_id: when} for everyone who liked this user."""
    return {s["from_id"]: s["created_at"] for s in col.find({"to_id": uid, "action": "like"}, {"from_id": 1, "created_at": 1})}


def insert(from_id: ObjectId, to_id: ObjectId, action: str, day: str) -> bool:
    """False if this user already swiped on that profile."""
    try:
        col.insert_one({"from_id": from_id, "to_id": to_id, "action": action, "day": day, "created_at": now()})
        return True
    except DuplicateKeyError:
        return False


def has_liked(from_id: ObjectId, to_id: ObjectId) -> bool:
    return col.find_one({"from_id": from_id, "to_id": to_id, "action": "like"}, {"_id": 1}) is not None


def delete_for_user(uid: ObjectId) -> None:
    col.delete_many({"$or": [{"from_id": uid}, {"to_id": uid}]})


# ---- daily free-swipe counter (one document per user per IST day) ----
def used_today(uid: ObjectId, day: str) -> int:
    d = quota_col.find_one({"_id": f"{uid}:{day}"})
    return d["count"] if d else 0


def try_consume(uid: ObjectId, day: str, limit: int) -> bool:
    """Atomically take one swipe; False when the daily limit is already reached (safe under concurrent requests)."""
    try:
        quota_col.find_one_and_update({"_id": f"{uid}:{day}", "count": {"$lt": limit}},
                                      {"$inc": {"count": 1}, "$setOnInsert": {"created_at": now()}}, upsert=True)
        return True
    except DuplicateKeyError:
        return False


def refund(uid: ObjectId, day: str) -> None:
    quota_col.update_one({"_id": f"{uid}:{day}"}, {"$inc": {"count": -1}})


def delete_quota_for_user(uid: ObjectId) -> None:
    quota_col.delete_many({"_id": {"$regex": f"^{uid}:"}})
