import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.database import init_db
from app.auth import rate_limiter
from app.routers import (
    auth_router,
    repositories_router,
    discovery_router,
    analysis_router,
    proposals_router,
    dashboard_router,
    settings_router,
    jobs_router
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables and extensions are created
    await init_db()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="RepoRevive: An AI-Powered Framework for Abandoned Software Project Recovery",
    lifespan=lifespan
)

logger = logging.getLogger("reporevive.api")

# Rate limiting, security headers and an error boundary so clients receive a
# readable JSON error instead of an opaque browser "Failed to fetch".
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "127.0.0.1"
    
    # Exclude health check and options
    if request.method != "OPTIONS" and not request.url.path.endswith("/health"):
        if not rate_limiter.is_allowed(client_ip):
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Too many requests. Please slow down."}
            )

    try:
        response = await call_next(request)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unhandled error processing %s %s", request.method, request.url.path)
        response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error. Check the backend logs for details."}
        )

    # Security response headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response

# CORS must be registered last so it is the outermost middleware. This lets it
# attach CORS headers to error responses produced by the middleware above.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all API v1 routers
prefix = settings.API_V1_STR
app.include_router(auth_router, prefix=prefix)
app.include_router(repositories_router, prefix=prefix)
app.include_router(discovery_router, prefix=prefix)
app.include_router(analysis_router, prefix=prefix)
app.include_router(proposals_router, prefix=prefix)
app.include_router(dashboard_router, prefix=prefix)
app.include_router(settings_router, prefix=prefix)
app.include_router(jobs_router, prefix=prefix)

@app.get("/health", tags=["Health"])
@app.get(f"{prefix}/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": "RepoRevive API",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT
    }
