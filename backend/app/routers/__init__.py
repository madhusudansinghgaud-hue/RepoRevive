from app.routers.auth import router as auth_router
from app.routers.repositories import router as repositories_router
from app.routers.discovery import router as discovery_router
from app.routers.analysis import router as analysis_router
from app.routers.proposals import router as proposals_router
from app.routers.dashboard import router as dashboard_router
from app.routers.settings import router as settings_router
from app.routers.jobs import router as jobs_router

__all__ = [
    "auth_router",
    "repositories_router",
    "discovery_router",
    "analysis_router",
    "proposals_router",
    "dashboard_router",
    "settings_router",
    "jobs_router"
]
