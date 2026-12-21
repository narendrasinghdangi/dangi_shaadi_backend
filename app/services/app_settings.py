"""Business settings an admin can change from the app (free swipes per day, plan prices).
The .env values are only the defaults until an admin saves something."""
import time

from ..core.config import get_settings
from ..repositories import admin_log, app_settings

S = get_settings()
_cache: dict = {"at": 0.0, "v": None}
TTL = 5   # seconds; keeps several server processes in step without a database read on every request


def current() -> dict:
    if _cache["v"] is None or time.monotonic() - _cache["at"] > TTL:
        v = {"free_swipes_per_day": S.free_swipes_per_day, "price_month": S.price_month, "price_year": S.price_year}
        v.update(app_settings.get())
        _cache.update(at=time.monotonic(), v=v)
    return dict(_cache["v"])


def update(values: dict, actor: str) -> dict:
    old = current()
    app_settings.save(values, actor)
    _cache["v"] = None
    new = current()
    changes = ", ".join(f"{k}: {old[k]} -> {new[k]}" for k in new if old[k] != new[k]) or "no change"
    admin_log.record(actor, "settings", "-", detail=changes)
    return new


def plans() -> list[dict]:
    c = current()
    return [{"id": "month", "label": "1 Month", "price": c["price_month"], "days": 30},
            {"id": "year", "label": "1 Year", "price": c["price_year"], "days": 365}]
