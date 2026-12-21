from fastapi import APIRouter, Query
from fastapi.responses import Response

from ..core.database import oid
from ..core.errors import err
from ..core.security import user_id_from_token
from ..repositories import photos

router = APIRouter(tags=["uploads"])


@router.get("/uploads/{fid}")
def get_photo(fid: str, t: str = Query("")):
    """Photos are only served to logged-in members (token passed as ?t= because <img> can't send headers)."""
    if not user_id_from_token(t):
        raise err(401, "Unauthorized")
    data = photos.read(oid(fid)) if oid(fid) else None
    if data is None:
        raise err(404, "Not found")
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})
