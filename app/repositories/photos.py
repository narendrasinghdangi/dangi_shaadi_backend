"""Photo bytes in MongoDB GridFS."""
from bson import ObjectId

from ..core.database import photo_fs


def put(data: bytes, owner: ObjectId) -> ObjectId:
    return photo_fs.put(data, content_type="image/jpeg", owner=owner)


def read(file_id: ObjectId) -> bytes | None:
    try:
        return photo_fs.get(file_id).read()
    except Exception:   # gridfs.NoFile or bad id
        return None


def delete(file_id: ObjectId | None) -> None:
    if file_id:
        photo_fs.delete(file_id)
