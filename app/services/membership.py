"""Plans, daily swipe quota, WhatsApp links and admin membership changes."""
import re
from datetime import timedelta
from urllib.parse import quote

from ..core.config import get_settings
from ..core.database import now
from ..core.errors import err
from ..core.utils import ist_day, next_ist_midnight_iso, norm_phone
from ..repositories import admin_log, profiles, swipes, users
from . import app_settings

S = get_settings()


def is_premium(u: dict) -> bool:
    return bool(u.get("premium_until") and u["premium_until"] > now())


def quota(u: dict) -> dict:
    if is_premium(u):
        return {"premium": True, "premium_until": u["premium_until"].isoformat() + "Z", "limit": None, "remaining": None}
    used = swipes.used_today(u["_id"], ist_day())
    limit = app_settings.current()["free_swipes_per_day"]
    return {"premium": False, "limit": limit, "used": used,
            "remaining": max(0, limit - used), "resets_at": next_ist_midnight_iso()}


def wa_link(u: dict, p: dict | None, plan: dict | None = None) -> str:
    what = (f"{plan['label']} membership (Rs {plan['price']})" if plan
            else "membership (" + " / ".join(f"Rs {pl['price']} - {pl['label']}" for pl in app_settings.plans()) + ")")
    text = f"Namaste! Mujhe Dangi Shaadi ka {what} lena hai.\nPhone: {u['phone']}" + (f"\nName: {p['name']}" if p else "")
    return f"https://wa.me/{re.sub(r'[^0-9]', '', S.whatsapp_number)}?text={quote(text)}"


def wa_links(u: dict, p: dict | None) -> dict:
    """One WhatsApp link per plan, so the user's chosen plan is pre-filled in the message."""
    return {pl["id"]: wa_link(u, p, pl) for pl in app_settings.plans()}


def upgrade_info(u: dict, p: dict | None) -> dict:
    return {"plans": app_settings.plans(), "whatsapp": wa_link(u, p), "wa_links": wa_links(u, p)}


# ---- admin actions ----
def grant(phone: str, plan_id: str, actor: str) -> dict:
    u = users.get_by_phone(norm_phone(phone))
    if not u:
        raise err(404, "No user with this phone")
    days = next(p["days"] for p in app_settings.plans() if p["id"] == plan_id)
    base = u["premium_until"] if is_premium(u) else now()   # extends if already active
    until = base + timedelta(days=days)
    users.set_premium_until(u["_id"], until)
    admin_log.record(actor, "grant", u["phone"], plan=plan_id, until=until)
    return {"phone": u["phone"], "premium_until": until.isoformat() + "Z"}


def revoke(phone: str, actor: str) -> None:
    phone = norm_phone(phone)
    users.clear_premium_by_phone(phone)
    admin_log.record(actor, "revoke", phone)


PAGE_SIZE = 20


def list_members(q: str, page: int) -> dict:
    """Newest members first, 20 per page. Optional search by phone or name."""
    flt: dict = {}
    q = q.strip()[:40]
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        flt = {"$or": [{"phone": rx}, {"_id": {"$in": profiles.user_ids_by_name(rx)}}]}
    total = users.count(flt)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(max(1, page), pages)
    items = []
    for u in users.search(flt, (page - 1) * PAGE_SIZE, PAGE_SIZE):
        p = profiles.get(u["_id"]) or {}
        items.append({"phone": u["phone"], "name": p.get("name"), "gender": p.get("gender"), "district": p.get("district"),
                      "state": p.get("state"), "premium": is_premium(u),
                      "premium_until": u["premium_until"].isoformat() + "Z" if u.get("premium_until") else None,
                      "created_at": u["created_at"].isoformat(), "is_admin": bool(u.get("is_admin")),
                      "deactivated": bool(u.get("deactivated"))})
    return {"items": items, "total": total, "page": page, "pages": pages, "page_size": PAGE_SIZE}
