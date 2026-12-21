from ..core.database import oid
from ..core.errors import err
from ..repositories import blocks, matches, messages, profiles, users
from .serializers import matched_profile


def _my_match(uid, match_id: str) -> dict:
    mid = oid(match_id)
    m = matches.get_for_user(mid, uid) if mid else None
    if not m:
        raise err(404, "Not found")
    return m


def _other(m: dict, uid):
    return m["b"] if m["a"] == uid else m["a"]


def list_matches(u: dict, me_p: dict) -> list[dict]:
    out = []
    for m in matches.list_for_user(u["_id"]):
        other = _other(m, u["_id"])
        p = profiles.get(other)
        if not p or p.get("disabled") or blocks.is_blocked(u["_id"], other):
            continue
        last = messages.last(m["_id"])
        out.append({"match_id": str(m["_id"]), "matched_at": m["created_at"].isoformat(), "profile": matched_profile(p, users.get(other), me_p),
                    "last_message": {"body": last["body"], "sender_id": str(last["sender_id"])} if last else None})
    return out


def get_messages(u: dict, match_id: str, after: str) -> dict:
    m = _my_match(u["_id"], match_id)
    rows = messages.list_after(m["_id"], oid(after))
    return {"me": str(u["_id"]), "messages": [{"id": str(x["_id"]), "sender_id": str(x["sender_id"]), "body": x["body"],
                                              "created_at": x["created_at"].isoformat()} for x in rows]}


def send_message(u: dict, match_id: str, body: str) -> str:
    m = _my_match(u["_id"], match_id)
    other = _other(m, u["_id"])
    other_p = profiles.get(other)
    if blocks.is_blocked(u["_id"], other) or not other_p or other_p.get("disabled"):
        raise err(403, "Not available")
    body = body.strip()
    if not body:
        raise err(400, "Empty message")
    return str(messages.insert(m["_id"], u["_id"], body))


def block_user(u: dict, target_id: str, reason: str | None) -> None:
    t = oid(target_id)
    if not t or t == u["_id"] or not users.exists(t):
        raise err(400, "Invalid user")
    blocks.upsert(u["_id"], t, reason)
