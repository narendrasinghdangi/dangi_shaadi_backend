"""Registration, login and account deletion."""
import re

from pymongo.errors import DuplicateKeyError

from ..core.constants import ADMIN_PHONES
from ..core.errors import err
from ..core.security import hash_password, make_token, verify_password
from ..core.utils import norm_phone
from ..repositories import blocks, matches, messages, photos, profiles, swipes, users
from ..core.database import oid

ALREADY = "This number is already registered. Please login."


def register(phone_raw: str, password: str) -> str:
    phone = norm_phone(phone_raw)
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        raise err(400, "Enter a valid 10-digit mobile number")
    if len(password) < 6:
        raise err(400, "Password must be at least 6 characters")
    if phone in ADMIN_PHONES:   # admin accounts are created only with `make create-admin`
        raise err(409, ALREADY)
    try:
        uid = users.create(phone, hash_password(password))
    except DuplicateKeyError:
        raise err(409, ALREADY)
    return make_token(uid)


def login(phone_raw: str, password: str) -> str:
    u = users.get_by_phone(norm_phone(phone_raw))
    if not u or not verify_password(password, u["password_hash"]):
        raise err(401, "Wrong mobile number or password")
    if u.get("deactivated"):
        raise err(403, {"error": "Your account has been deactivated. Please contact admin.", "deactivated": True})
    return make_token(u["_id"])


def delete_account(u: dict) -> None:
    """Remove every personal record of the user (DPDP right to erasure)."""
    uid = u["_id"]
    p = profiles.get(uid)
    for f in (p or {}).get("photos", []):
        photos.delete(oid(f))
    mids = matches.ids_for_user(uid)
    messages.delete_for_matches(mids)
    matches.delete_many(mids)
    swipes.delete_for_user(uid)
    swipes.delete_quota_for_user(uid)
    blocks.delete_for_user(uid)
    profiles.delete(uid)
    users.delete(uid)
