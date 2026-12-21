from ..core.errors import err
from ..core.utils import age_of
from ..repositories import profiles
from ..schemas.profile import ProfileIn


def save_profile(uid, b: ProfileIn) -> None:
    try:
        a = age_of(b.dob)
    except ValueError:
        raise err(400, "Enter a valid date of birth")
    need = 21 if b.gender == "male" else 18
    if a < need:
        raise err(400, f"Minimum legal marriage age is {need}")
    if a > 80:
        raise err(400, "Enter a valid date of birth")
    if b.min_age > b.max_age:
        raise err(400, "Invalid age range")
    data = {k: (v.strip() or None if isinstance(v, str) else v) for k, v in b.model_dump().items()}
    data["loc"] = {"type": "Point", "coordinates": [b.lng, b.lat]}   # GeoJSON: [lng, lat]
    profiles.upsert(uid, data)
