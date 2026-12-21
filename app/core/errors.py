from fastapi import HTTPException


def err(status: int, msg) -> HTTPException:
    """`msg` is a string or a dict (extra fields are returned to the client as-is)."""
    return HTTPException(status, msg)
