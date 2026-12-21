from bson import ObjectId

from ..core.database import db

col = db.blocks


def is_blocked(a: ObjectId, b: ObjectId) -> bool:
    """True if either user blocked the other."""
    return col.count_documents({"$or": [{"blocker_id": a, "blocked_id": b}, {"blocker_id": b, "blocked_id": a}]}, limit=1) > 0


def related_ids(uid: ObjectId) -> set[ObjectId]:
    """Users blocked by `uid` plus users who blocked `uid`."""
    ids = {b["blocked_id"] for b in col.find({"blocker_id": uid}, {"blocked_id": 1})}
    ids |= {b["blocker_id"] for b in col.find({"blocked_id": uid}, {"blocker_id": 1})}
    return ids


def upsert(blocker: ObjectId, blocked: ObjectId, reason: str | None) -> None:
    col.update_one({"blocker_id": blocker, "blocked_id": blocked}, {"$set": {"reason": reason}}, upsert=True)


def delete_for_user(uid: ObjectId) -> None:
    col.delete_many({"$or": [{"blocker_id": uid}, {"blocked_id": uid}]})
