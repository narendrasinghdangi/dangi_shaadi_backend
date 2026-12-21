from datetime import datetime
from typing import TypedDict

from bson import ObjectId


class SwipeDoc(TypedDict):         # collection: swipes  (unique: from_id + to_id)
    from_id: ObjectId
    to_id: ObjectId
    action: str                    # "like" | "pass"
    day: str                       # IST date, YYYY-MM-DD
    created_at: datetime


class SwipeQuotaDoc(TypedDict):    # collection: swipe_quota  (TTL on created_at)
    _id: str                       # "<user_id>:<IST date>"
    count: int
    created_at: datetime
