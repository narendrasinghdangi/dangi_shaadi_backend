from datetime import datetime
from typing import NotRequired, TypedDict

from bson import ObjectId


class UserDoc(TypedDict):          # collection: users  (unique index: phone)
    _id: ObjectId
    phone: str                     # 10 digits
    password_hash: str
    premium_until: datetime | None # None / past = free plan
    created_at: datetime
    is_admin: NotRequired[bool]    # set only by `make create-admin`
    deactivated: NotRequired[bool] # set by an admin: the member cannot log in or use the app
