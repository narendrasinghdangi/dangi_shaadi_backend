"""FastAPI dependencies: who is calling, and what are they allowed to do."""
import hmac

from fastapi import Depends, Header

from .core.config import get_settings
from .core.constants import MIN_PHOTOS
from .core.errors import err
from .core.security import user_id_from_token
from .repositories import profiles, users

S = get_settings()
DEACTIVATED = {"error": "Your account has been deactivated. Please contact admin.", "deactivated": True}


def current_user(authorization: str = Header(default="")) -> dict:
    uid = user_id_from_token(authorization)
    if not uid:
        raise err(401, "Login required")
    u = users.get(uid)
    if not u:
        raise err(401, "Session expired")
    if u.get("deactivated"):
        raise err(403, DEACTIVATED)
    return u


def current_profile(u: dict = Depends(current_user)) -> dict:
    p = profiles.get(u["_id"])
    if not p:
        raise err(403, "Create your profile first")
    return p


def swiper_profile(p: dict = Depends(current_profile)) -> dict:
    """Profile allowed to browse/swipe: must have at least MIN_PHOTOS photos."""
    if len(p.get("photos", [])) < MIN_PHOTOS:
        raise err(403, {"error": f"Upload at least {MIN_PHOTOS} photos to start swiping", "need_photos": True})
    return p


def admin_actor(authorization: str = Header(default=""), x_admin_key: str = Header(default="")) -> str:
    """Allowed: a logged-in user flagged is_admin (`make create-admin`), or the ADMIN_KEY header (scripts/curl).
    Returns who is acting (for the audit log)."""
    if S.admin_key and x_admin_key and hmac.compare_digest(x_admin_key.encode(), S.admin_key.encode()):
        return "admin-key"
    uid = user_id_from_token(authorization)
    u = users.get(uid) if uid else None
    if u and u.get("is_admin"):
        return u["phone"]
    raise err(403, "Forbidden")
