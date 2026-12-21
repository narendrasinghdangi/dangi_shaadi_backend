from fastapi import APIRouter, Request

from ..core.ratelimit import rate_limit
from ..schemas.auth import Credentials, TokenOut
from ..services import accounts

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut)
def register(c: Credentials, request: Request):
    rate_limit("auth:" + request.client.host, 30, 900)
    return {"token": accounts.register(c.phone, c.password)}


@router.post("/login", response_model=TokenOut)
def login(c: Credentials, request: Request):
    rate_limit("auth:" + request.client.host, 30, 900)
    return {"token": accounts.login(c.phone, c.password)}
