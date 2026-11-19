
from fastapi import FastAPI

from app.core.config import settings
from app.api.routes import router

from app.core.logging import (
    configure_logging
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

        "codename": "GENESIS",

        "status": "online",

        "autonomy_level": settings.autonomy_level,

        "documentation": "/docs"
    }
