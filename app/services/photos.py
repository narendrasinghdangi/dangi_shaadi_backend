"""Profile photo upload/removal (stored in MongoDB GridFS)."""
import io
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from ..core.constants import MAX_PHOTOS, MAX_UPLOAD_BYTES
from ..core.database import oid
from ..core.errors import err
from ..repositories import photos, profiles
from .serializers import photo_urls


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
    out = io.BytesIO()
    im.save(out, "JPEG", quality=82, optimize=True)
    return out.getvalue()


def add_photo(p: dict, data: bytes) -> list[str]:
    if len(p.get("photos", [])) >= MAX_PHOTOS:
        raise err(400, "Maximum 4 photos")
    if len(data) > MAX_UPLOAD_BYTES:
        raise err(400, "Photo must be under 8 MB")
    fid = photos.put(clean_image(data), owner=p["user_id"])
    updated = profiles.push_photo(p["user_id"], str(fid), MAX_PHOTOS)
    if not updated:   # lost a race with another upload
        photos.delete(fid)
        raise err(400, "Maximum 4 photos")
    return photo_urls(updated)


def remove_photo(p: dict, url: str) -> list[str]:
    name = Path(url).name
    updated = profiles.pull_photo(p["user_id"], name)
    if not updated:
        raise err(404, "Photo not found")
    photos.delete(oid(name))
    return photo_urls(updated)
