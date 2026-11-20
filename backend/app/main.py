
from fastapi import FastAPI

from app.core.config import settings
from app.api.routes import router

from app.core.logging import (
    configure_logging
)

from backend.app.api.oracle_routes import (
    router as oracle_router
)


configure_logging()


app = FastAPI(
    title="AEGIS Core API",

    description=(
        "Autonomous Environment Guardian "
        "& Infrastructure System"
    ),

    version=settings.app_version
)


app.include_router(router)


@app.get("/", tags=["System"])
def root():

    return {
        "application": settings.app_name,

        "version": settings.app_version,

        "codename": "AWAKENING",

        "status": "online",

        "autonomy_level": settings.autonomy_level,

        "documentation": "/docs"
    }

app.include_router(oracle_router)
