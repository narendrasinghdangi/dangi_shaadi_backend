from fastapi import APIRouter, Depends, File, UploadFile

from ..core.constants import MAX_UPLOAD_BYTES
from ..deps import current_profile, current_user
from ..repositories import profiles
from ..schemas.profile import PauseIn, PhotoUrlIn, ProfileIn
from ..services import accounts, discovery, membership, photos
from ..services import profile as profile_service
from ..services.serializers import own_profile

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/me")
def me(u: dict = Depends(current_user)):
    p = profiles.get(u["_id"])
    return {"phone": u["phone"], "profile": own_profile(p) if p else None, "quota": membership.quota(u),
            "is_admin": bool(u.get("is_admin")), "likes_count": discovery.likes_count(u) if p else 0,
            **membership.upgrade_info(u, p)}


@router.put("/profile")
def save_profile(b: ProfileIn, u: dict = Depends(current_user)):
    profile_service.save_profile(u["_id"], b)
    return {"ok": True}


@router.post("/profile/photos")
async def add_photo(photo: UploadFile = File(...), p: dict = Depends(current_profile)):
    data = await photo.read(MAX_UPLOAD_BYTES + 1)
    return {"photos": photos.add_photo(p, data)}


@router.delete("/profile/photos")
def delete_photo(b: PhotoUrlIn, p: dict = Depends(current_profile)):
    return {"photos": photos.remove_photo(p, b.url)}


@router.post("/profile/pause")
def pause(b: PauseIn, p: dict = Depends(current_profile)):
    profiles.set_active(p["user_id"], b.active)
    return {"ok": True}


@router.delete("/account")
def delete_account(u: dict = Depends(current_user)):
    accounts.delete_account(u)
    return {"ok": True}
