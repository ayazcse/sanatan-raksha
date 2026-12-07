from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1 import admin, ai_chat, analytics, auth, community, heritage, legal, property_records, public, reports, temples, users
from app.core.config import get_settings
from app.core.rate_limit import limiter

settings = get_settings()

app = FastAPI(
    title="Sanatan Raksha API",
    description=(
        "Backend API for Sanatan Raksha — an AI-powered Sanatan heritage, "
        "temple intelligence and community support platform. "
        "See /docs for interactive OpenAPI documentation."
    ),
    version="0.1.0",
)

# Endpoint-level rate limiting (currently applied to the auth router's
# brute-force-sensitive endpoints — see app/api/v1/auth.py and
# docs/SECURITY.md for exact limits and the honest in-process-only scope).
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)
app.include_router(public.router, prefix=API_PREFIX)
app.include_router(temples.router, prefix=API_PREFIX)
app.include_router(legal.router, prefix=API_PREFIX)\napp.include_router(property_records.router, prefix=API_PREFIX)\napp.include_router(heritage.router, prefix=API_PREFIX)
app.include_router(reports.router, prefix=API_PREFIX)
app.include_router(community.router, prefix=API_PREFIX)
app.include_router(ai_chat.router, prefix=API_PREFIX)
app.include_router(analytics.router, prefix=API_PREFIX)
# Phase 9: heritage preservation archive (Module H) is not yet built — see
# docs/KNOWN_LIMITATIONS.md for current status.


@app.get("/health", tags=["system"])
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.app_env,
        "ai_configured": settings.is_ai_configured,
    }


@app.get("/", tags=["system"])
def root():
    return {
        "message": "Sanatan Raksha API. See /docs for API documentation.",
    }
