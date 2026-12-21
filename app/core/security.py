from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from bson import ObjectId

from .config import get_settings
from .database import oid

S = get_settings()


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def verify_password(pw: str, hashed: str) -> bool:
    return bcrypt.checkpw(pw.encode(), hashed.encode())


def make_token(uid) -> str:
    return jwt.encode({"uid": str(uid), "exp": datetime.now(timezone.utc) + timedelta(days=S.jwt_expire_days)}, S.jwt_secret, "HS256")


def user_id_from_token(token: str) -> ObjectId | None:
    """User id inside a valid token, else None."""
    try:
        return oid(jwt.decode(token.removeprefix("Bearer "), S.jwt_secret, ["HS256"])["uid"])
    except jwt.PyJWTError:
        return None
