import math
import re
from datetime import date, datetime, timedelta, timezone

from .constants import IST


def ist_day() -> str:
    return datetime.now(IST).date().isoformat()


def next_ist_midnight_iso() -> str:
    t = datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    return t.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def age_of(dob: str) -> int:
    b, n = date.fromisoformat(dob), date.today()
    return n.year - b.year - ((n.month, n.day) < (b.month, b.day))


def km(lat1, lng1, lat2, lng2) -> float:
    r = math.radians
    a = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lng2 - lng1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


def norm_phone(p) -> str:
    return re.sub(r"\D", "", str(p or ""))[-10:]
