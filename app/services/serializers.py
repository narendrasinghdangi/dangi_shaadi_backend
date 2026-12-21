"""Turn database documents into the JSON the frontend expects."""
from ..core.utils import age_of, km


def photo_urls(p: dict) -> list[str]:
    return ["/uploads/" + f for f in p.get("photos", [])]


def public_profile(p: dict, me: dict | None = None) -> dict:
    """Profile as shown to other members (no phone, no exact location). `me` adds the distance."""
    d = {"id": str(p["user_id"]), "name": p["name"], "gender": p["gender"], "age": age_of(p["dob"]), "height_cm": p.get("height_cm"),
         "marital_status": p.get("marital_status"), "education": p.get("education"), "occupation": p.get("occupation"),
         "income": p.get("income"), "gotra": p.get("gotra"), "mother_tongue": p.get("mother_tongue"), "diet": p.get("diet"),
         "village": p.get("village"), "district": p.get("district"), "state": p.get("state"), "about": p.get("about"),
         "photos": photo_urls(p),
         "min_age": p.get("min_age"), "max_age": p.get("max_age")}   # partner preference (age range) is shown on the profile
    if me:
        d["distance_km"] = max(1, round(km(me["lat"], me["lng"], p["lat"], p["lng"])))
    return d


def own_profile(p: dict) -> dict:
    """Profile as shown to its owner (includes DOB, coordinates and preferences)."""
    return {**public_profile(p), "dob": p["dob"], "lat": p["lat"], "lng": p["lng"], "min_age": p["min_age"],
            "max_age": p["max_age"], "active": p["active"]}


def matched_profile(p: dict, other_user: dict | None, me: dict | None = None) -> dict:
    """Profile of a MUTUAL match: same as public_profile plus the mobile number. Never use outside a confirmed match."""
    return {**public_profile(p, me), "phone": (other_user or {}).get("phone")}
