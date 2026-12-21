from datetime import datetime
from typing import TypedDict

from bson import ObjectId


class MessageDoc(TypedDict):       # collection: messages
    _id: ObjectId
    match_id: ObjectId
    sender_id: ObjectId
    body: str
    created_at: datetime
