import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.seed import ensure_system_categories
from app.db.session import SessionLocal

settings = get_settings()
configure_logging()
logger = get_logger("smartspend.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Safely ensure default system categories exist without modifying any user data
    try:
        db = SessionLocal()
        try:
            ensure_system_categories(db)
        finally:
            db.close()
    except Exception as exc:
        logger.warning(
            "Startup category verification skipped (database may not be initialized yet)",
            extra={"extra_fields": {"error": str(exc)}},
        )
    yield


app = FastAPI(
    title="SmartSpend API",
    description="Track Smarter. Spend Better. Cloud-based Personal Expense Tracker & Financial Analytics API.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(
        "HTTP request completed",
        extra={
            "extra_fields": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
        errors.append({"field": loc, "message": err.get("msg", "Invalid value")})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.error(
        "Unhandled server exception",
        extra={"extra_fields": {"error_type": type(exc).__name__}},
        exc_info=exc,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)
