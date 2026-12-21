from bson import ObjectId

from ..core.database import db, now

col = db.messages


def last(match_id: ObjectId) -> dict | None:
    return col.find_one({"match_id": match_id}, sort=[("_id", -1)])


def list_after(match_id: ObjectId, after: ObjectId | None, limit: int = 200) -> list[dict]:
    q: dict = {"match_id": match_id}
    if after:
        q["_id"] = {"$gt": after}
    return list(col.find(q).sort("_id", 1).limit(limit))


def insert(match_id: ObjectId, sender_id: ObjectId, body: str) -> ObjectId:
    return col.insert_one({"match_id": match_id, "sender_id": sender_id, "body": body, "created_at": now()}).inserted_id


def delete_for_matches(match_ids: list[ObjectId]) -> None:
    col.delete_many({"match_id": {"$in": match_ids}})
