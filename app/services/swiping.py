from ..core.config import get_settings
from ..core.database import oid
from ..core.errors import err
from ..core.utils import ist_day
from ..repositories import blocks, matches, profiles, swipes, users
from . import app_settings, membership
from .serializers import public_profile

S = get_settings()


def swipe(u: dict, me_p: dict, to_id: str, action: str) -> dict:
    uid, tid = u["_id"], oid(to_id)
    them = profiles.get(tid) if tid else None
    if not them or not them["active"] or them.get("disabled") or not users.existing_ids([tid]) or them["gender"] == me_p["gender"] or tid == uid or blocks.is_blocked(uid, tid):
        raise err(404, "Profile not available")

    day, premium = ist_day(), membership.is_premium(u)
    if not premium and not swipes.try_consume(uid, day, app_settings.current()["free_swipes_per_day"]):   # atomic daily limit
        raise err(402, {"error": "Daily free swipes finished", "limit_reached": True, "quota": membership.quota(u),
                        **membership.upgrade_info(u, me_p)})
    if not swipes.insert(uid, tid, action, day):
        if not premium:
            swipes.refund(uid, day)
        raise err(409, "Already swiped")

    match = matches.upsert(uid, tid) if action == "like" and swipes.has_liked(tid, uid) else None
    return {"matched": bool(match), "match_id": str(match["_id"]) if match else None,
            "profile": public_profile(them, me_p) if match else None, "quota": membership.quota(u)}
