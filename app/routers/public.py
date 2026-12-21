from fastapi import APIRouter

from ..services import app_settings

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/config")
def public_config():
    """Shown on the login page."""
    return {"free_swipes_per_day": app_settings.current()["free_swipes_per_day"], "plans": app_settings.plans()}
