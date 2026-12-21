"""Browse members: all genders (optional gender filter), all distances. People who already liked you first, then nearest; paginated, searchable."""
import re

from ..core.utils import age_of
from ..repositories import blocks, profiles, swipes, users
from . import membership
from .serializers import public_profile

PAGE_SIZE = 10
POOL = 500   # nearest candidates considered per request


def discover(u: dict, me_p: dict, page: int = 1, q: str = "", gender: str = "all") -> dict:
    if not me_p["active"]:
        return {"profiles": [], "quota": membership.quota(u), "paused": True, "total": 0, "page": 1, "pages": 1}
    uid, my_age = u["_id"], age_of(me_p["dob"])
    exclude = swipes.liked_ids(uid) | blocks.related_ids(uid) | {uid}      # already liked / blocked people are hidden
    base: dict = {"active": True, "disabled": {"$ne": True}, "user_id": {"$nin": list(exclude)}}
    if gender in ("male", "female"):   # optional filter; anything else (default "all") lists every profile
        base["gender"] = gender
    q = q.strip()[:40]
    if q:   # search by name, place, job, education, gotra ...
        rx = {"$regex": re.escape(q), "$options": "i"}
        base["$or"] = [{f: rx} for f in ("name", "village", "district", "state", "occupation", "education", "gotra", "mother_tongue")]
    # no distance limit: everyone is listed nearest first (age preferences of both sides still apply)
    candidates = profiles.geo_candidates(me_p["loc"], None, {**base, "min_age": {"$lte": my_age}, "max_age": {"$gte": my_age}}, POOL)
    live = users.existing_ids([p["user_id"] for p in candidates])   # ignore ghost profiles of deleted/deactivated users
    likers = swipes.liked_me_ids(uid)

    rows = [(p, p["user_id"] in likers) for p in candidates   # nearest first; the other person's age preference must also accept me
            if p["user_id"] in live and me_p["min_age"] <= age_of(p["dob"]) <= me_p["max_age"]]
    rows.sort(key=lambda r: not r[1])    # stable: people who liked you first, each group nearest-first

    total = len(rows)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(1, page), pages)
    out = [dict(public_profile(p, me_p), likes_you=ly) for p, ly in rows[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]]   # serialize only this page

    return {"profiles": out, "quota": membership.quota(u), "total": total, "page": page, "pages": pages,
            "page_size": PAGE_SIZE, "liked_you_total": sum(ly for _, ly in rows)}


def _pending_likers(u: dict) -> list[tuple[dict, object]]:
    """Members who liked me and I have not answered yet (not liked back, not blocked), newest like first."""
    uid = u["_id"]
    when = swipes.likers_with_time(uid)
    skip = swipes.liked_ids(uid) | blocks.related_ids(uid)
    ids = [i for i in when if i not in skip]
    live = users.existing_ids(ids)
    rows = [(p, when[p["user_id"]]) for p in profiles.visible_by_user_ids(ids) if p["user_id"] in live]
    rows.sort(key=lambda r: r[1], reverse=True)
    return rows


def likes_count(u: dict) -> int:
    return len(_pending_likers(u))


def likes_received(u: dict, me_p: dict, page: int = 1) -> dict:
    """The 'Liked you' list: people who liked me, newest first, 10 per page."""
    rows = [dict(public_profile(p, me_p), likes_you=True) for p, _ in _pending_likers(u)]
    total = len(rows)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(1, page), pages)
    return {"profiles": rows[(page - 1) * PAGE_SIZE: page * PAGE_SIZE], "quota": membership.quota(u), "total": total,
            "page": page, "pages": pages, "page_size": PAGE_SIZE, "liked_you_total": total}
