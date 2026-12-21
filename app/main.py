"""Dangi Shaadi API – app setup only. Business code lives in routers/ services/ repositories/."""
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from .core.config import get_settings
from .core.database import init_indexes
from .routers import admin, auth, discover, matches, profile, public, uploads

S = get_settings()
dev = S.app_env == "development"

app = FastAPI(title="Dangi Shaadi", docs_url="/api/docs" if dev else None, redoc_url=None,
              openapi_url="/api/openapi.json" if dev else None)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in S.cors_origins.split(",") if o.strip()],
                   allow_methods=["*"], allow_headers=["*"])


if S.jwt_secret in ("", "change-me-long-random") or len(S.jwt_secret) < 32:   # fail fast (also on Vercel cold start)
    raise RuntimeError("Set a strong JWT_SECRET (32+ chars) in the environment variables")

_indexes_ready = False


@app.middleware("http")
async def security_headers(request: Request, call_next):
    # Serverless hosts (Vercel) may not run startup events, so create the MongoDB indexes once per instance on first use.
    global _indexes_ready
    if not _indexes_ready and request.url.path.startswith("/api/") and request.url.path != "/api/health":
        try:
            await run_in_threadpool(init_indexes)
            _indexes_ready = True
        except Exception:   # never block requests because of index creation; it is retried on the next request
            logging.getLogger("uvicorn.error").exception("init_indexes failed")
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "same-origin"
    return r


@app.get("/", include_in_schema=False)
@app.get("/api/health", include_in_schema=False)
def health():
    return {"service": "dangi-shaadi-api", "status": "ok"}


@app.exception_handler(HTTPException)
async def http_error(_, e: HTTPException):
    """Errors are returned as {"error": "..."} (or the dict given to err())."""
    body = e.detail if isinstance(e.detail, dict) else {"error": e.detail}
    return JSONResponse(body, status_code=e.status_code)


for r in (public.router, auth.router, profile.router, uploads.router, discover.router, matches.router, admin.router):
    app.include_router(r)
