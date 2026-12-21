"""Create/update admin login(s) for the numbers in ADMIN_PHONES. Asks for the password (not echoed, not stored in shell history).
Usage: uv run python create_admin.py [phone]"""
import getpass, sys
from app.core.config import get_settings
from app.core.database import init_indexes
from app.core.security import hash_password
from app.repositories import users

init_indexes()
phones = [sys.argv[1][-10:]] if len(sys.argv) > 1 else [x.strip()[-10:] for x in get_settings().admin_phones.split(",") if x.strip()]
if not phones:
    sys.exit("No phone given and ADMIN_PHONES is empty in .env")
for phone in phones:
    pw = getpass.getpass(f"New password for admin {phone} (min 8 chars): ")
    if len(pw) < 8 or pw != getpass.getpass("Repeat password: "):
        sys.exit("Password too short or does not match. Nothing changed.")
    created = users.upsert_admin(phone, hash_password(pw))
    print(("Created" if created else "Updated") + f" admin {phone}.")
