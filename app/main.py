import hmac, io, math, re, time
from collections import defaultdict, deque
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import quote

import bcrypt, jwt
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from PIL import Image, ImageOps, UnidentifiedImageError
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from .config import get_settings
from .db import blocks, photo_fs, init_db, matches, messages, now, oid, profiles, quotas, swipes, users

S = get_settings()
IST = timezone(timedelta(hours=5, minutes=30))
PLANS = [
    {"id": "month", "label": "1 Month", "price": S.price_month, "days": 30},
    {"id": "year", "label": "1 Year", "price": S.price_year, "days": 365},
]

app = FastAPI(title="Dangi Shaadi", docs_url="/api/docs" if S.app_env == "development" else None, redoc_url=None, openapi_url="/api/openapi.json" if S.app_env == "development" else None)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in S.cors_origins.split(",") if o.strip()],
                   allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def _startup():
    init_db()
    if S.jwt_secret in ("", "change-me-long-random") or len(S.jwt_secret) < 32:
        raise RuntimeError("Set a strong JWT_SECRET (32+ chars) in .env")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "same-origin"
    return r


def err(status, msg):
    return HTTPException(status, msg)


@app.exception_handler(HTTPException)
async def http_err(_, e: HTTPException):
    d = e.detail if isinstance(e.detail, dict) else {"error": e.detail}
    return JSONResponse(d, status_code=e.status_code)


# ---------- helpers ----------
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


def is_premium(u: dict) -> bool:
    return bool(u.get("premium_until") and u["premium_until"] > now())


def used_today(uid) -> int:
    d = quotas.find_one({"_id": f"{uid}:{ist_day()}"})
    return d["count"] if d else 0


def quota(u: dict) -> dict:
    if is_premium(u):
        return {"premium": True, "premium_until": u["premium_until"].isoformat() + "Z", "limit": None, "remaining": None}
    used = used_today(u["_id"])
    return {"premium": False, "limit": S.free_swipes_per_day, "used": used,
            "remaining": max(0, S.free_swipes_per_day - used), "resets_at": next_ist_midnight_iso()}


def wa_link(u: dict, p: dict | None) -> str:
    text = f"Namaste! Mujhe Dangi Shaadi ka membership lena hai.\nPhone: {u['phone']}" + (f"\nName: {p['name']}" if p else "") + \
           f"\nPlan: ({S.price_month} Rs - 1 Month / {S.price_year} Rs - 1 Year)"
    return f"https://wa.me/{re.sub(r'[^0-9]', '', S.whatsapp_number)}?text={quote(text)}"


def pub(p: dict, me: dict | None = None) -> dict:
    d = {"id": str(p["user_id"]), "name": p["name"], "gender": p["gender"], "age": age_of(p["dob"]), "height_cm": p.get("height_cm"),
         "marital_status": p.get("marital_status"), "education": p.get("education"), "occupation": p.get("occupation"),
         "income": p.get("income"), "gotra": p.get("gotra"), "mother_tongue": p.get("mother_tongue"), "diet": p.get("diet"),
         "village": p.get("village"), "district": p.get("district"), "state": p.get("state"), "about": p.get("about"),
         "photos": ["/uploads/" + f for f in p.get("photos", [])]}
    if me:
        d["distance_km"] = max(1, round(km(me["lat"], me["lng"], p["lat"], p["lng"])))
    return d


def blocked(a, b) -> bool:
    return blocks.count_documents({"$or": [{"blocker_id": a, "blocked_id": b}, {"blocker_id": b, "blocked_id": a}]}, limit=1) > 0


_hits: dict[str, deque] = defaultdict(deque)   # tiny in-memory rate limiter


def rate_limit(key: str, limit: int, window: int):
    q, t = _hits[key], time.monotonic()
    while q and q[0] < t - window:
        q.popleft()
    if len(q) >= limit:
        raise err(429, "Too many attempts. Please try again later.")
    q.append(t)


# ---------- auth ----------
def make_token(uid) -> str:
    return jwt.encode({"uid": str(uid), "exp": datetime.now(timezone.utc) + timedelta(days=S.jwt_expire_days)}, S.jwt_secret, "HS256")


def current_user(authorization: str = Header(default="")) -> dict:
    try:
        uid = oid(jwt.decode(authorization.removeprefix("Bearer "), S.jwt_secret, ["HS256"])["uid"])
    except jwt.PyJWTError:
        raise err(401, "Login required")
    u = users.find_one({"_id": uid}) if uid else None
    if not u:
        raise err(401, "Session expired")
    return u


def current_profile(u: dict = Depends(current_user)) -> dict:
    p = profiles.find_one({"user_id": u["_id"]})
    if not p:
        raise err(403, "Create your profile first")
    return p


def norm_phone(p) -> str:
    return re.sub(r"\D", "", str(p or ""))[-10:]


class Creds(BaseModel):
    phone: str
    password: str = Field(max_length=72)


@app.post("/api/auth/register")
def register(c: Creds, request: Request):
    rate_limit("auth:" + request.client.host, 30, 900)
    phone = norm_phone(c.phone)
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        raise err(400, "Enter a valid 10-digit mobile number")
    if len(c.password) < 6:
        raise err(400, "Password must be at least 6 characters")
    try:
        r = users.insert_one({"phone": phone, "password_hash": bcrypt.hashpw(c.password.encode(), bcrypt.gensalt()).decode(),
                              "premium_until": None, "created_at": now()})
    except DuplicateKeyError:
        raise err(409, "This number is already registered. Please login.")
    return {"token": make_token(r.inserted_id)}


@app.post("/api/auth/login")
def login(c: Creds, request: Request):
    rate_limit("auth:" + request.client.host, 30, 900)
    u = users.find_one({"phone": norm_phone(c.phone)})
    if not u or not bcrypt.checkpw(c.password.encode(), u["password_hash"].encode()):
        raise err(401, "Wrong mobile number or password")
    return {"token": make_token(u["_id"])}


# ---------- me / profile ----------
@app.get("/api/me")
def me(u: dict = Depends(current_user)):
    p = profiles.find_one({"user_id": u["_id"]})
    prof = None
    if p:
        prof = {**pub(p), "dob": p["dob"], "lat": p["lat"], "lng": p["lng"], "min_age": p["min_age"], "max_age": p["max_age"],
                "max_distance_km": p["max_distance_km"], "active": p["active"]}
    return {"phone": u["phone"], "profile": prof, "quota": quota(u), "plans": PLANS, "whatsapp": wa_link(u, p)}


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    gender: Literal["male", "female"]
    dob: str
    height_cm: int | None = Field(None, ge=120, le=230)
    marital_status: str | None = Field(None, max_length=30)
    education: str | None = Field(None, max_length=80)
    occupation: str | None = Field(None, max_length=80)
    income: str | None = Field(None, max_length=40)
    gotra: str | None = Field(None, max_length=60)
    mother_tongue: str | None = Field(None, max_length=40)
    diet: str | None = Field(None, max_length=20)
    village: str | None = Field(None, max_length=80)
    district: str | None = Field(None, max_length=80)
    state: str | None = Field(None, max_length=60)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    about: str | None = Field(None, max_length=500)
    min_age: int = Field(18, ge=18, le=80)
    max_age: int = Field(60, ge=18, le=80)
    max_distance_km: int = Field(200, ge=5, le=2000)


@app.put("/api/profile")
def save_profile(b: ProfileIn, u: dict = Depends(current_user)):
    try:
        a = age_of(b.dob)
    except ValueError:
        raise err(400, "Enter a valid date of birth")
    need = 21 if b.gender == "male" else 18
    if a < need:
        raise err(400, f"Minimum legal marriage age is {need}")
    if a > 80:
        raise err(400, "Enter a valid date of birth")
    if b.min_age > b.max_age:
        raise err(400, "Invalid age range")
    data = {k: (v.strip() or None if isinstance(v, str) else v) for k, v in b.model_dump().items()}
    data["loc"] = {"type": "Point", "coordinates": [b.lng, b.lat]}
    profiles.update_one({"user_id": u["_id"]}, {"$set": {**data, "updated_at": now()},
                                                 "$setOnInsert": {"photos": [], "active": True}}, upsert=True)
    return {"ok": True}


MAX_UPLOAD = 8 * 1024 * 1024


def clean_image(data: bytes) -> bytes:
    """Validate, fix rotation, downscale to <=1080px and re-encode as JPEG. Re-encoding strips EXIF (incl. GPS location)."""
    try:
        im = Image.open(io.BytesIO(data))
        if im.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError
        im = ImageOps.exif_transpose(im).convert("RGB")
    except (UnidentifiedImageError, ValueError, OSError, Image.DecompressionBombError):
        raise err(400, "Only valid JPG, PNG or WebP photos are allowed")
    im.thumbnail((1080, 1080))
    out = io.BytesIO(); im.save(out, "JPEG", quality=82, optimize=True)
    return out.getvalue()


@app.post("/api/profile/photos")
async def add_photo(photo: UploadFile = File(...), p: dict = Depends(current_profile)):
    if len(p.get("photos", [])) >= 4:
        raise err(400, "Maximum 4 photos")
    data = await photo.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise err(400, "Photo must be under 8 MB")
    fid = photo_fs.put(clean_image(data), content_type="image/jpeg", owner=p["user_id"])
    r = profiles.find_one_and_update({"user_id": p["user_id"], "$expr": {"$lt": [{"$size": "$photos"}, 4]}},
                                     {"$push": {"photos": str(fid)}}, return_document=ReturnDocument.AFTER)
    if not r:
        photo_fs.delete(fid)
        raise err(400, "Maximum 4 photos")
    return {"photos": ["/uploads/" + f for f in r["photos"]]}


class UrlIn(BaseModel):
    url: str


@app.delete("/api/profile/photos")
def del_photo(b: UrlIn, p: dict = Depends(current_profile)):
    name = Path(b.url).name
    r = profiles.find_one_and_update({"user_id": p["user_id"], "photos": name}, {"$pull": {"photos": name}}, return_document=ReturnDocument.AFTER)
    if not r:
        raise err(404, "Photo not found")
    photo_fs.delete(oid(name))
    return {"photos": ["/uploads/" + f for f in r["photos"]]}


@app.get("/uploads/{fid}")
def get_photo(fid: str, t: str = Query("")):
    try:
        jwt.decode(t, S.jwt_secret, ["HS256"])
    except jwt.PyJWTError:
        raise err(401, "Unauthorized")
    try:
        data = photo_fs.get(oid(fid)).read()
    except Exception:
        raise err(404, "Not found")
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


class PauseIn(BaseModel):
    active: bool


@app.post("/api/profile/pause")
def pause(b: PauseIn, p: dict = Depends(current_profile)):
    profiles.update_one({"user_id": p["user_id"]}, {"$set": {"active": b.active}})
    return {"ok": True}


@app.delete("/api/account")
def delete_account(u: dict = Depends(current_user)):
    uid = u["_id"]
    p = profiles.find_one({"user_id": uid})
    for f in (p or {}).get("photos", []):
        photo_fs.delete(oid(f))
    mids = [m["_id"] for m in matches.find({"$or": [{"a": uid}, {"b": uid}]}, {"_id": 1})]
    messages.delete_many({"match_id": {"$in": mids}})          # DPDP right to erasure: remove all personal data
    matches.delete_many({"_id": {"$in": mids}})
    swipes.delete_many({"$or": [{"from_id": uid}, {"to_id": uid}]})
    blocks.delete_many({"$or": [{"blocker_id": uid}, {"blocked_id": uid}]})
    quotas.delete_many({"_id": {"$regex": f"^{uid}:"}})
    profiles.delete_one({"user_id": uid}); users.delete_one({"_id": uid})
    return {"ok": True}


# ---------- discovery ----------
@app.get("/api/discover")
def discover(u: dict = Depends(current_user), me_p: dict = Depends(current_profile)):
    if not me_p["active"]:
        return {"profiles": [], "quota": quota(u), "paused": True}
    uid, my_age = u["_id"], age_of(me_p["dob"])
    seen = {s["to_id"] for s in swipes.find({"from_id": uid}, {"to_id": 1})}
    seen |= {b["blocked_id"] for b in blocks.find({"blocker_id": uid}, {"blocked_id": 1})}
    seen |= {b["blocker_id"] for b in blocks.find({"blocked_id": uid}, {"blocker_id": 1})}
    seen.add(uid)
    pipeline = [
        {"$geoNear": {"near": me_p["loc"], "distanceField": "dist_m", "maxDistance": me_p["max_distance_km"] * 1000, "spherical": True,
                      "query": {"gender": "female" if me_p["gender"] == "male" else "male", "active": True,
                                "user_id": {"$nin": list(seen)}, "min_age": {"$lte": my_age}, "max_age": {"$gte": my_age}}}},
        {"$limit": 200},                                           # $geoNear returns nearest first
    ]
    out = []
    for p in profiles.aggregate(pipeline):
        a = age_of(p["dob"])
        if me_p["min_age"] <= a <= me_p["max_age"] and p["dist_m"] <= p["max_distance_km"] * 1000:   # mutual preferences
            out.append(pub(p, me_p))
        if len(out) == 20:
            break
    return {"profiles": out, "quota": quota(u)}


class SwipeIn(BaseModel):
    to_id: str
    action: Literal["like", "pass"]


@app.post("/api/swipe")
def swipe(b: SwipeIn, u: dict = Depends(current_user), me_p: dict = Depends(current_profile)):
    uid, tid = u["_id"], oid(b.to_id)
    them = profiles.find_one({"user_id": tid}) if tid else None
    if not them or not them["active"] or them["gender"] == me_p["gender"] or tid == uid or blocked(uid, tid):
        raise err(404, "Profile not available")
    qkey, premium = f"{uid}:{ist_day()}", is_premium(u)
    if not premium:
        # atomic daily counter: increments only while below the limit, so concurrent requests can't exceed it
        try:
            quotas.find_one_and_update({"_id": qkey, "count": {"$lt": S.free_swipes_per_day}},
                                       {"$inc": {"count": 1}, "$setOnInsert": {"created_at": now()}}, upsert=True)
        except DuplicateKeyError:
            q = quota(u)
            raise err(402, {"error": "Daily free swipes finished", "limit_reached": True, "quota": q,
                            "whatsapp": wa_link(u, me_p), "plans": PLANS})
    try:
        swipes.insert_one({"from_id": uid, "to_id": tid, "action": b.action, "day": ist_day(), "created_at": now()})
    except DuplicateKeyError:
        if not premium:
            quotas.update_one({"_id": qkey}, {"$inc": {"count": -1}})   # refund
        raise err(409, "Already swiped")
    match = None
    if b.action == "like" and swipes.find_one({"from_id": tid, "to_id": uid, "action": "like"}):
        a, c = sorted((uid, tid))
        match = matches.find_one_and_update({"a": a, "b": c}, {"$setOnInsert": {"created_at": now()}}, upsert=True,
                                            return_document=ReturnDocument.AFTER)
    return {"matched": bool(match), "match_id": str(match["_id"]) if match else None,
            "profile": pub(them, me_p) if match else None, "quota": quota(u)}


# ---------- matches & chat ----------
def my_match(uid, mid: str) -> dict:
    m = matches.find_one({"_id": oid(mid), "$or": [{"a": uid}, {"b": uid}]}) if oid(mid) else None
    if not m:
        raise err(404, "Not found")
    return m


@app.get("/api/matches")
def get_matches(u: dict = Depends(current_user), me_p: dict = Depends(current_profile)):
    out = []
    for m in matches.find({"$or": [{"a": u["_id"]}, {"b": u["_id"]}]}).sort("_id", -1):
        other = m["b"] if m["a"] == u["_id"] else m["a"]
        p = profiles.find_one({"user_id": other})
        if not p or blocked(u["_id"], other):
            continue
        last = messages.find_one({"match_id": m["_id"]}, sort=[("_id", -1)])
        out.append({"match_id": str(m["_id"]), "matched_at": m["created_at"].isoformat(), "profile": pub(p, me_p),
                    "last_message": {"body": last["body"], "sender_id": str(last["sender_id"])} if last else None})
    return {"matches": out}


@app.get("/api/matches/{mid}/messages")
def get_messages(mid: str, after: str = "", u: dict = Depends(current_user)):
    m = my_match(u["_id"], mid)
    q = {"match_id": m["_id"]}
    if oid(after):
        q["_id"] = {"$gt": oid(after)}
    rows = list(messages.find(q).sort("_id", 1).limit(200))
    return {"me": str(u["_id"]), "messages": [{"id": str(x["_id"]), "sender_id": str(x["sender_id"]), "body": x["body"],
                                              "created_at": x["created_at"].isoformat()} for x in rows]}


class MsgIn(BaseModel):
    body: str = Field(max_length=1000)


@app.post("/api/matches/{mid}/messages")
def send_message(mid: str, b: MsgIn, u: dict = Depends(current_user)):
    rate_limit(f"msg:{u['_id']}", 40, 60)
    m = my_match(u["_id"], mid)
    if blocked(u["_id"], m["b"] if m["a"] == u["_id"] else m["a"]):
        raise err(403, "Not available")
    body = b.body.strip()
    if not body:
        raise err(400, "Empty message")
    r = messages.insert_one({"match_id": m["_id"], "sender_id": u["_id"], "body": body, "created_at": now()})
    return {"id": str(r.inserted_id)}


class BlockIn(BaseModel):
    user_id: str
    reason: str | None = Field(None, max_length=200)


@app.post("/api/block")
def block(b: BlockIn, u: dict = Depends(current_user)):
    t = oid(b.user_id)
    if not t or t == u["_id"] or not users.find_one({"_id": t}, {"_id": 1}):
        raise err(400, "Invalid user")
    blocks.update_one({"blocker_id": u["_id"], "blocked_id": t}, {"$set": {"reason": b.reason}}, upsert=True)
    return {"ok": True}


# ---------- admin (membership activation after WhatsApp payment) ----------
def admin(x_admin_key: str = Header(default="")):
    if not S.admin_key or not hmac.compare_digest(x_admin_key.encode(), S.admin_key.encode()):
        raise err(403, "Forbidden")


class MembershipIn(BaseModel):
    phone: str
    plan: Literal["month", "year"]


@app.post("/api/admin/membership", dependencies=[Depends(admin)])
def grant(b: MembershipIn):
    u = users.find_one({"phone": norm_phone(b.phone)})
    if not u:
        raise err(404, "No user with this phone")
    days = next(p["days"] for p in PLANS if p["id"] == b.plan)
    base = u["premium_until"] if is_premium(u) else now()   # extends if already active
    until = base + timedelta(days=days)
    users.update_one({"_id": u["_id"]}, {"$set": {"premium_until": until}})
    return {"phone": u["phone"], "premium_until": until.isoformat() + "Z"}


class PhoneIn(BaseModel):
    phone: str


@app.post("/api/admin/membership/revoke", dependencies=[Depends(admin)])
def revoke(b: PhoneIn):
    users.update_one({"phone": norm_phone(b.phone)}, {"$set": {"premium_until": None}})
    return {"ok": True}


@app.get("/api/admin/users", dependencies=[Depends(admin)])
def list_users():
    out = []
    for u in users.find().sort("_id", -1).limit(500):
        p = profiles.find_one({"user_id": u["_id"]}) or {}
        out.append({"phone": u["phone"], "name": p.get("name"), "gender": p.get("gender"), "district": p.get("district"),
                    "premium_until": u.get("premium_until"), "created_at": u["created_at"]})
    return out
