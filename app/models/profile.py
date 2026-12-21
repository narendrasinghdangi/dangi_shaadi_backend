from datetime import datetime
from typing import NotRequired, TypedDict

from bson import ObjectId


class GeoPoint(TypedDict):
    type: str                      # always "Point"
    coordinates: list[float]       # [lng, lat]


class ProfileDoc(TypedDict):       # collection: profiles  (unique: user_id, 2dsphere: loc)
    user_id: ObjectId
    name: str
    gender: str                    # "male" | "female"
    dob: str                       # YYYY-MM-DD
    height_cm: int | None
    marital_status: str | None
    education: str | None
    occupation: str | None
    income: str | None
    gotra: str | None
    mother_tongue: str | None
    diet: str | None
    village: str | None
    district: str | None
    state: str | None
    lat: float
    lng: float
    loc: GeoPoint
    about: str | None
    photos: list[str]              # GridFS file ids (hex), first = main photo
    min_age: int
    max_age: int
    active: bool                   # member's own pause switch
    disabled: NotRequired[bool]    # admin deactivation (hidden from everyone)
    updated_at: datetime
