"""Admin actions on members: deactivate/reactivate and permanent delete."""
from ..core.errors import err
from ..core.utils import norm_phone
from ..repositories import admin_log, profiles, users
from . import accounts


def _target(phone: str) -> dict:
    u = users.get_by_phone(norm_phone(phone))
    if not u:
        raise err(404, "No user with this phone")
    if u.get("is_admin"):
        raise err(400, "Admin accounts cannot be changed here")
    return u


def set_deactivated(phone: str, flag: bool, actor: str) -> None:
    """Deactivated members cannot log in, are hidden from discovery/matches, but keep their data (reversible)."""
    u = _target(phone)
    users.set_deactivated(u["_id"], flag)
    profiles.set_disabled(u["_id"], flag)
    admin_log.record(actor, "deactivate" if flag else "reactivate", u["phone"])


def delete_user(phone: str, actor: str) -> None:
    """Permanently erase the member and every related record (profile, photos, swipes, matches, chats, blocks)."""
    u = _target(phone)
    accounts.delete_account(u)
    admin_log.record(actor, "delete", "******" + u["phone"][-4:])   # audit entry keeps only a masked number
