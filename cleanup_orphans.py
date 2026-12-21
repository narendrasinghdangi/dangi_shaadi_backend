"""Find (and with --apply delete) records that belong to users who no longer exist, e.g. after users were removed
by hand in the MongoDB console. Normal deletes (Settings → Delete account, Admin → Delete user) already remove everything.
Usage: uv run python cleanup_orphans.py            # dry run, only prints counts
       uv run python cleanup_orphans.py --apply    # delete"""
import sys

from app.core.database import db, oid
from app.repositories import photos

apply = "--apply" in sys.argv
uids = {u["_id"] for u in db.users.find({}, {"_id": 1})}
bad_profiles = [p for p in db.profiles.find() if p["user_id"] not in uids]
bad_swipes = [s["_id"] for s in db.swipes.find() if s["from_id"] not in uids or s["to_id"] not in uids]
bad_matches = [m["_id"] for m in db.matches.find() if m["a"] not in uids or m["b"] not in uids]
good = {m["_id"] for m in db.matches.find({"_id": {"$nin": bad_matches}}, {"_id": 1})}
bad_msgs = [m["_id"] for m in db.messages.find({}, {"match_id": 1}) if m["match_id"] not in good]
bad_blocks = [b["_id"] for b in db.blocks.find() if b["blocker_id"] not in uids or b["blocked_id"] not in uids]
bad_quota = [q["_id"] for q in db.swipe_quota.find() if q["_id"].split(":")[0] not in {str(u) for u in uids}]
referenced = {f for p in db.profiles.find({"user_id": {"$in": list(uids)}}) for f in p.get("photos", [])}
bad_files = [f["_id"] for f in db.photos.files.find({}, {"_id": 1}) if str(f["_id"]) not in referenced]

print(f"orphan profiles: {len(bad_profiles)} {[p['name'] for p in bad_profiles]}\norphan swipes: {len(bad_swipes)} | matches: {len(bad_matches)} | "
      f"messages: {len(bad_msgs)} | blocks: {len(bad_blocks)} | quota: {len(bad_quota)} | photo files: {len(bad_files)}")
if not apply:
    sys.exit("Dry run only. Re-run with --apply to delete these.")
db.profiles.delete_many({"_id": {"$in": [p["_id"] for p in bad_profiles]}})
db.swipes.delete_many({"_id": {"$in": bad_swipes}}); db.matches.delete_many({"_id": {"$in": bad_matches}})
db.messages.delete_many({"_id": {"$in": bad_msgs}}); db.blocks.delete_many({"_id": {"$in": bad_blocks}})
db.swipe_quota.delete_many({"_id": {"$in": bad_quota}})
for f in bad_files:
    photos.delete(f)
print("Deleted.")
