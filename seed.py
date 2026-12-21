"""Creates 2 SYNTHETIC demo profiles (1 bride, 1 groom) for local testing. Password for both: demo1234
Re-running REPLACES these two if they exist (otherwise creates them) and DELETES every other demo account
(phones 600000xxxx whose profile says "Demo profile (synthetic data)."). Real members are never touched.
Run only against a dev database. Usage: python seed.py"""
import random

from app.core.database import db, init_indexes, now
from app.core.security import hash_password
from app.services import accounts

DEMO_ABOUT = "Demo profile (synthetic data)."
DEMO = [   # phone, name, gender, dob, height, education, occupation, gotra
    ("6000001000", "Priya", "female", "1998-04-12", 160, "Post Graduate", "Teacher", "Kashyap"),
    ("6000001001", "Rahul", "male", "1995-08-20", 175, "B.Tech / B.E.", "Software Engineer", "Bhardwaj"),
]
CITY = ("Bengaluru", "Bengaluru Urban", "Karnataka", 12.9716, 77.5946)

init_indexes()
users, profiles = db.users, db.profiles
keep = {d[0] for d in DEMO}

# 1) delete every other demo account (full erasure: profile, photos, swipes, matches, chats)
removed = 0
for u in list(users.find({"phone": {"$regex": "^600000\\d{4}$"}})):
    if u["phone"] in keep:
        continue
    p = profiles.find_one({"user_id": u["_id"]})
    if p and p.get("about") == DEMO_ABOUT:
        accounts.delete_account(u); removed += 1

# 2) create or replace the two demo accounts
created = replaced = 0
for phone, name, g, dob, h, edu, occ, gotra in DEMO:
    existing = users.find_one({"phone": phone})
    old = profiles.find_one({"user_id": existing["_id"]}) if existing else None
    if existing and old and old.get("about") != DEMO_ABOUT:
        print(f"  skipped {phone}: not a demo account"); continue
    users.update_one({"phone": phone}, {"$set": {"password_hash": hash_password("demo1234"), "premium_until": None},
                                        "$setOnInsert": {"created_at": now()}}, upsert=True)
    uid = users.find_one({"phone": phone})["_id"]
    lat, lng = CITY[3] + random.uniform(-.05, .05), CITY[4] + random.uniform(-.05, .05)
    r = profiles.replace_one({"user_id": uid}, {
        "user_id": uid, "name": name, "gender": g, "dob": dob, "height_cm": h, "marital_status": "Single", "education": edu,
        "occupation": occ, "income": "5 LPA", "gotra": gotra, "mother_tongue": "Hindi", "diet": "Vegetarian",
        "village": CITY[0], "district": CITY[1], "state": CITY[2], "lat": lat, "lng": lng,
        "loc": {"type": "Point", "coordinates": [lng, lat]}, "about": DEMO_ABOUT, "photos": [],
        "min_age": 21, "max_age": 40, "active": True, "updated_at": now()}, upsert=True)
    replaced += bool(r.matched_count); created += not r.matched_count
print(f"Done: {created} created, {replaced} replaced, {removed} other demo accounts deleted. "
      "Logins: 6000001000 (bride) / 6000001001 (groom), password demo1234")
