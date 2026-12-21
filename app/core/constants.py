from datetime import timedelta, timezone

from .config import get_settings

S = get_settings()
IST = timezone(timedelta(hours=5, minutes=30))
MIN_PHOTOS = 2     # needed before a user may browse/swipe
MAX_PHOTOS = 4
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
ADMIN_PHONES = {x.strip()[-10:] for x in S.admin_phones.split(",") if x.strip()}
