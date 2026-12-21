from fastapi import APIRouter, Depends

from ..deps import admin_actor
from ..schemas.admin import DeactivateIn, MembershipIn, PhoneIn, SettingsIn
from ..services import admin_users, app_settings, membership

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/membership")
def grant(b: MembershipIn, actor: str = Depends(admin_actor)):
    return membership.grant(b.phone, b.plan, actor)


@router.post("/membership/revoke")
def revoke(b: PhoneIn, actor: str = Depends(admin_actor)):
    membership.revoke(b.phone, actor)
    return {"ok": True}


@router.get("/users")
def list_users(q: str = "", page: int = 1, _: str = Depends(admin_actor)):
    return membership.list_members(q, page)


@router.post("/users/deactivate")
def deactivate(b: DeactivateIn, actor: str = Depends(admin_actor)):
    admin_users.set_deactivated(b.phone, b.deactivated, actor)
    return {"ok": True}


@router.post("/users/delete")
def delete_user(b: PhoneIn, actor: str = Depends(admin_actor)):
    admin_users.delete_user(b.phone, actor)
    return {"ok": True}


@router.get("/settings")
def read_settings(_: str = Depends(admin_actor)):
    return app_settings.current()


@router.put("/settings")
def put_settings(b: SettingsIn, actor: str = Depends(admin_actor)):
    return app_settings.update(b.model_dump(), actor)
