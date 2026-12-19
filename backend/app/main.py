import logging
import os
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app import db
from app.errors import ApiError
from app.models import Base
from app.routers import (
    alerts,
    ask,
    assessment,
    borrowers,
    consents,
    decisions,
    declarations,
    demo,
    documents,
    evidence,
    ledger,
    model_card,
    passport,
    policy,
    reconciliation,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # ponytail: no migrations. create_all adds tables a new slice introduces and never touches existing ones or their
    # data; it cannot add a column to an existing table. Ceiling: a column change needs `seed.py --reset` (synthetic
    # data only) or Alembic.
    Base.metadata.create_all(db.engine)
    yield


app = FastAPI(title="CreditLens API", lifespan=lifespan)
app.include_router(borrowers.router)
app.include_router(alerts.router)
app.include_router(ask.router)
app.include_router(consents.router)
app.include_router(documents.router)
app.include_router(declarations.router)
app.include_router(policy.router)
app.include_router(assessment.router)
app.include_router(evidence.router)
app.include_router(ledger.router)
app.include_router(reconciliation.router)
app.include_router(decisions.router)
app.include_router(demo.router)
app.include_router(model_card.router)
app.include_router(passport.router)
logger = logging.getLogger("creditlens")


def _error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    body = {"code": code, "message": message, "details": details or {}}
    return JSONResponse({"error": body}, status_code=status)


@app.exception_handler(ApiError)
async def _api_error(_: Request, exc: ApiError):
    return _error(exc.status, exc.code, exc.message, exc.details)


@app.exception_handler(HTTPException)
async def _http_error(_: Request, exc: HTTPException):
    code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, "HTTP_ERROR")
    return _error(exc.status_code, code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError):
    errors = [
        {k: v for k, v in e.items() if k not in ("input", "ctx")}
        for e in jsonable_encoder(exc.errors())
    ]
    return _error(422, "VALIDATION_ERROR", "Request validation failed.", {"errors": errors})


# Registered before CORS: add_middleware inserts at 0, so the last added is outermost.
@app.middleware("http")
async def _catch_all(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:  # noqa: BLE001 - deliberate catch-all
        # Never log str(exc): exception messages may contain borrower data.
        logger.error(
            "Unhandled %s on %s %s\n%s",
            type(exc).__name__,
            request.method,
            request.url.path,
            "".join(traceback.format_tb(exc.__traceback__)),
        )
        return _error(500, "INTERNAL_ERROR", "Something went wrong.")


class _LimitUpload:
    # ponytail: the server still accepts the TCP stream up to the limit before refusing; a host/proxy body limit would cut it earlier.
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if not (scope["type"] == "http" and scope["method"] == "POST" and scope["path"].endswith("/documents")):
            return await self.app(scope, receive, send)
        limit = documents.MAX_UPLOAD_BYTES + 64 * 1024
        too_large = _error(413, "FILE_TOO_LARGE", "The file is larger than 10 MB.")
        size = dict(scope["headers"]).get(b"content-length")
        if size is not None:
            if not size.isdigit():
                return await _error(400, "INVALID_CONTENT_LENGTH", "Content-Length is not a number.")(scope, receive, send)
            if int(size) > limit:
                return await too_large(scope, receive, send)
            return await self.app(scope, receive, send)

        total, over = 0, False

        async def counted_receive():
            nonlocal total, over
            if over:
                return {"type": "http.request", "body": b"", "more_body": False}
            msg = await receive()
            if msg["type"] == "http.request":
                total += len(msg.get("body", b""))
                if total > limit:
                    over = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return msg

        refused = False

        async def guarded_send(msg):
            nonlocal refused
            if refused:
                return
            if over and msg["type"] == "http.response.start":
                refused = True
                return await too_large(scope, receive, send)
            await send(msg)

        await self.app(scope, counted_receive, guarded_send)


# Added before CORS so it sits inside CORS (errors keep CORS headers) and outside _catch_all.
app.add_middleware(_LimitUpload)


origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins.split(",") if o.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}
