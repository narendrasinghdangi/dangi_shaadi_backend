from datetime import datetime

from bson import ObjectId

from ..core.database import db, now

col = db.users


def get(uid: ObjectId) -> dict | None:
    return col.find_one({"_id": uid})


def get_by_phone(phone: str) -> dict | None:
    return col.find_one({"phone": phone})


def exists(uid: ObjectId) -> bool:
    return col.find_one({"_id": uid}, {"_id": 1}) is not None


def existing_ids(ids: list[ObjectId]) -> set[ObjectId]:
    """Subset of `ids` that are real, non-deactivated users (guards against ghost profiles)."""
    return {u["_id"] for u in col.find({"_id": {"$in": ids}, "deactivated": {"$ne": True}}, {"_id": 1})}


def create(phone: str, password_hash: str) -> ObjectId:
    """Raises pymongo DuplicateKeyError if the phone is already registered."""
    return col.insert_one({"phone": phone, "password_hash": password_hash, "premium_until": None, "created_at": now()}).inserted_id


def set_premium_until(uid: ObjectId, until: datetime | None) -> None:
    col.update_one({"_id": uid}, {"$set": {"premium_until": until}})


def set_deactivated(uid: ObjectId, flag: bool) -> None:
    col.update_one({"_id": uid}, {"$set": {"deactivated": flag}})


def clear_premium_by_phone(phone: str) -> None:
    col.update_one({"phone": phone}, {"$set": {"premium_until": None}})


def upsert_admin(phone: str, password_hash: str) -> bool:
    """Create or update an admin login. Returns True if newly created."""
    r = col.update_one({"phone": phone}, {"$set": {"password_hash": password_hash, "is_admin": True},
                                          "$setOnInsert": {"premium_until": None, "created_at": now()}}, upsert=True)
    return r.upserted_id is not None


def search(flt: dict, skip: int = 0, limit: int = 20) -> list[dict]:
    return list(col.find(flt).sort("_id", -1).skip(skip).limit(limit))


def count(flt: dict) -> int:
    return col.count_documents(flt)


def delete(uid: ObjectId) -> None:
    col.delete_one({"_id": uid})
