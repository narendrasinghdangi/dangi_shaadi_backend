from fastapi import APIRouter, Depends

from ..core.ratelimit import rate_limit
from ..deps import current_profile, current_user
from ..schemas.chat import BlockIn, MessageIn
from ..services import chat

router = APIRouter(prefix="/api", tags=["matches"])


@router.get("/matches")
def matches(u: dict = Depends(current_user), me_p: dict = Depends(current_profile)):
    return {"matches": chat.list_matches(u, me_p)}


@router.get("/matches/{match_id}/messages")
def get_messages(match_id: str, after: str = "", u: dict = Depends(current_user)):
    return chat.get_messages(u, match_id, after)


@router.post("/matches/{match_id}/messages")
def send_message(match_id: str, b: MessageIn, u: dict = Depends(current_user)):
    rate_limit(f"msg:{u['_id']}", 40, 60)
    return {"id": chat.send_message(u, match_id, b.body)}


@router.post("/block")
def block(b: BlockIn, u: dict = Depends(current_user)):
    chat.block_user(u, b.user_id, b.reason)
    return {"ok": True}
