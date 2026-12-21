from datetime import datetime
from typing import TypedDict

from bson import ObjectId


class MatchDoc(TypedDict):         # collection: matches  (unique: a + b, with a < b)
    _id: ObjectId
    a: ObjectId
    b: ObjectId
    created_at: datetime
