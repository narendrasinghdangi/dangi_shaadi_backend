from ..core.database import db, now

col = db.settings
_ID = "app"


def get() -> dict:
    """Values an admin saved from the app (empty until the first save)."""
    d = col.find_one({"_id": _ID}) or {}
    return {k: v for k, v in d.items() if k not in ("_id", "updated_at", "updated_by")}


def save(values: dict, actor: str) -> None:
    col.update_one({"_id": _ID}, {"$set": {**values, "updated_at": now(), "updated_by": actor}}, upsert=True)
