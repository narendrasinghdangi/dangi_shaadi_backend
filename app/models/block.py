from typing import TypedDict

from bson import ObjectId


class BlockDoc(TypedDict):         # collection: blocks  (unique: blocker_id + blocked_id)
    blocker_id: ObjectId
    blocked_id: ObjectId
    reason: str | None
