from bson import ObjectId
from pymongo import ReturnDocument

from ..core.database import db, now

col = db.matches


def get_for_user(match_id: ObjectId, uid: ObjectId) -> dict | None:
    return col.find_one({"_id": match_id, "$or": [{"a": uid}, {"b": uid}]})


def list_for_user(uid: ObjectId) -> list[dict]:
    return list(col.find({"$or": [{"a": uid}, {"b": uid}]}).sort("_id", -1))


def ids_for_user(uid: ObjectId) -> list[ObjectId]:
    return [m["_id"] for m in col.find({"$or": [{"a": uid}, {"b": uid}]}, {"_id": 1})]


def upsert(x: ObjectId, y: ObjectId) -> dict:
    a, b = sorted((x, y))
    return col.find_one_and_update({"a": a, "b": b}, {"$setOnInsert": {"created_at": now()}}, upsert=True,
                                   return_document=ReturnDocument.AFTER)


def delete_many(ids: list[ObjectId]) -> None:
    col.delete_many({"_id": {"$in": ids}})
