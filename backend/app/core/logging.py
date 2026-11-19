
import logging

import structlog

from app.core.config import settings


def configure_logging():

    log_level = getattr(
        logging,
        settings.log_level,
        logging.INFO
    )

    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(
                fmt="iso",
                utc=True
            ),
            structlog.processors.JSONRenderer()
        ],

        wrapper_class=structlog.make_filtering_bound_logger(
            log_level
        ),

        logger_factory=structlog.PrintLoggerFactory(),

        cache_logger_on_first_use=True
    )


def get_logger(component: str):

    return structlog.get_logger().bind(
        application=settings.app_name,
        server=settings.server_id,
        component=component
    )
