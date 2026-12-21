from fastapi import APIRouter, Depends

from ..deps import current_user, swiper_profile
from ..schemas.swipe import SwipeIn
from ..services import discovery, swiping

router = APIRouter(prefix="/api", tags=["discover"])


@router.get("/discover")
def discover(page: int = 1, q: str = "", gender: str = "all", u: dict = Depends(current_user), me_p: dict = Depends(swiper_profile)):
    return discovery.discover(u, me_p, page, q, gender)


@router.get("/likes")
def likes(page: int = 1, u: dict = Depends(current_user), me_p: dict = Depends(swiper_profile)):
    return discovery.likes_received(u, me_p, page)


@router.post("/swipe")
def swipe(b: SwipeIn, u: dict = Depends(current_user), me_p: dict = Depends(swiper_profile)):
    return swiping.swipe(u, me_p, b.to_id, b.action)
