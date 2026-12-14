import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from . import models
from .db import SessionLocal, init_schema
from .problems import problem, register_handlers
from .routers import auth, measurements, sensors, series
from .security import hash_password

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

JSON_MEDIA_TYPES = ("application/json", "application/problem+json", "application/*", "*/*")
# Server-Sent Events endpoint, the only one that does not answer with JSON.
STREAM_PATH = "/api/measurements/stream"


def create_admin():
    """Creates the admin account from environment variables if it does not exist yet."""
    username = os.environ["ADMIN_USERNAME"]
    with SessionLocal() as db:
        if db.scalar(select(models.User).where(models.User.username == username)) is None:
            db.add(models.User(username=username, password_hash=hash_password(os.environ["ADMIN_PASSWORD"])))
            db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_schema()
    create_admin()
    yield


app = FastAPI(title="ZAI 26Z - Serie pomiarowe", lifespan=lifespan)
register_handlers(app)


@app.middleware("http")
async def check_content_negotiation(request: Request, call_next):
    if request.url.path.startswith("/api"):
        accept = request.headers.get("accept", "")
        accepted = JSON_MEDIA_TYPES + ("text/event-stream",) if request.url.path == STREAM_PATH else JSON_MEDIA_TYPES
        if accept and not any(media_type in accept for media_type in accepted):
            return problem(406, "Only application/json responses are available")

        has_body = int(request.headers.get("content-length", "0") or 0) > 0
        content_type = request.headers.get("content-type", "")
        if request.method in ("POST", "PUT", "PATCH") and has_body and not content_type.startswith("application/json"):
            return problem(415, "Request body must be application/json")

    return await call_next(request)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


# Added last, so it runs first and also covers error responses from the middlewares above.
# Only the frontend origin is allowed; the token travels in a header, so no credentials are needed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin for origin in os.environ.get("FRONTEND_ORIGIN", "").split(",") if origin],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
    expose_headers=["Location"],
)


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(series.router)
app.include_router(sensors.router)
app.include_router(measurements.router)
