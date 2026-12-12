import logging
import os
import traceback

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.errors import ApiError
from app.routers import borrowers, consents, documents

app = FastAPI(title="CreditLens API")
app.include_router(borrowers.router)
app.include_router(consents.router)
app.include_router(documents.router)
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


@app.middleware("http")
async def _limit_upload(request: Request, call_next):
    # ponytail: chunked uploads have no Content-Length and bypass this; a host-level body limit is the real ceiling.
    size = request.headers.get("content-length")
    if (request.method == "POST" and request.url.path.endswith("/documents")
            and size and size.isdigit() and int(size) > documents.MAX_UPLOAD_BYTES + 64 * 1024):
        return _error(413, "FILE_TOO_LARGE", "The file is larger than 10 MB.")
    return await call_next(request)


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
