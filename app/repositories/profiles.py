from bson import ObjectId
from pymongo import ReturnDocument

from ..core.database import db, now

col = db.profiles


def get(uid: ObjectId) -> dict | None:
    return col.find_one({"user_id": uid})


def upsert(uid: ObjectId, data: dict) -> None:
    col.update_one({"user_id": uid}, {"$set": {**data, "updated_at": now()},
                                      "$setOnInsert": {"photos": [], "active": True}}, upsert=True)


def set_active(uid: ObjectId, active: bool) -> None:
    col.update_one({"user_id": uid}, {"$set": {"active": active}})


def set_disabled(uid: ObjectId, flag: bool) -> None:
    """Admin deactivation flag (separate from the member's own pause switch `active`)."""
    col.update_one({"user_id": uid}, {"$set": {"disabled": flag}})


def push_photo(uid: ObjectId, file_id: str, max_photos: int) -> dict | None:
    """Atomically append a photo unless the profile already has `max_photos`. Returns updated profile or None."""
    return col.find_one_and_update({"user_id": uid, "$expr": {"$lt": [{"$size": "$photos"}, max_photos]}},
                                   {"$push": {"photos": file_id}}, return_document=ReturnDocument.AFTER)


def pull_photo(uid: ObjectId, file_id: str) -> dict | None:
    return col.find_one_and_update({"user_id": uid, "photos": file_id}, {"$pull": {"photos": file_id}},
                                   return_document=ReturnDocument.AFTER)


def user_ids_by_name(regex: dict, limit: int = 100) -> list[ObjectId]:
    return [p["user_id"] for p in col.find({"name": regex}, {"user_id": 1}).limit(limit)]


def visible_by_user_ids(ids: list[ObjectId]) -> list[dict]:
    """Active, non-deactivated profiles among `ids`."""
    return list(col.find({"user_id": {"$in": ids}, "active": True, "disabled": {"$ne": True}}))


def geo_candidates(near: dict, max_m: int | None, query: dict, limit: int) -> list[dict]:
    """Profiles sorted nearest-first (MongoDB $geoNear); `dist_m` is added to each document."""
    stage: dict = {"near": near, "distanceField": "dist_m", "spherical": True, "query": query}
    if max_m is not None:
        stage["maxDistance"] = max_m
    return list(col.aggregate([{"$geoNear": stage}, {"$limit": limit}]))


def delete(uid: ObjectId) -> None:
    col.delete_one({"user_id": uid})
