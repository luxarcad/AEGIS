
from datetime import datetime, timezone

import psycopg

from fastapi import APIRouter, Query, HTTPException

from app.core.config import settings

from app.database.connection import (
    get_connection,
    check_connection
)


router = APIRouter(prefix="/api/v1")


def fetch_rows(query: str, params: tuple = ()):

    try:

        with get_connection() as conn:
            return conn.execute(
                query,
                params
            ).fetchall()

    except psycopg.Error:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )


@router.get("/health", tags=["System"])
def health():

    if not check_connection():

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "server": settings.server_id,
        "status": "online",
        "database": "connected",
        "autonomy_level": settings.autonomy_level
    }


@router.get("/metrics/latest", tags=["Metrics"])
def latest_metrics():

    rows = fetch_rows(
        """
        SELECT *
        FROM system_metrics
        WHERE server_id = %s
        ORDER BY recorded_at DESC, id DESC
        LIMIT 1
        """,
        (settings.server_id,)
    )

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="No metrics available"
        )

    metrics = rows[0]

    age = (
        datetime.now(timezone.utc)
        - metrics["recorded_at"]
    ).total_seconds()

    return {
        "data": metrics,
        "age_seconds": round(age, 2),
        "stale": age > settings.monitor_interval * 3
    }


@router.get("/metrics/history", tags=["Metrics"])
def metrics_history(
    limit: int = Query(default=100, ge=1, le=1000)
):

    return fetch_rows(
        """
        SELECT *
        FROM system_metrics
        WHERE server_id = %s
        ORDER BY recorded_at DESC, id DESC
        LIMIT %s
        """,
        (settings.server_id, limit)
    )


@router.get("/logs", tags=["Logs"])
def get_logs(
    severity: str | None = None,
    source: str | None = None,
    limit: int = Query(default=100, ge=1, le=500)
):

    return fetch_rows(
        """
        SELECT *
        FROM system_logs
        WHERE server_id = %s
        AND (
            %s::text IS NULL OR severity = %s
        )
        AND (
            %s::text IS NULL OR source = %s
        )
        ORDER BY recorded_at DESC, id DESC
        LIMIT %s
        """,
        (
            settings.server_id,
            severity,
            severity,
            source,
            source,
            limit
        )
    )


@router.get("/events", tags=["Events"])
def get_events(
    limit: int = Query(default=100, ge=1, le=500)
):

    return fetch_rows(
        """
        SELECT *
        FROM system_events
        WHERE server_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s
        """,
        (settings.server_id, limit)
    )


@router.get("/alerts/active", tags=["Events"])
def active_alerts():

    return fetch_rows(
        """
        SELECT *
        FROM alert_states
        WHERE server_id = %s
        AND is_active = TRUE
        ORDER BY updated_at DESC
        """,
        (settings.server_id,)
    )


@router.get("/services", tags=["System"])
def services():

    rows = fetch_rows(
        """
        SELECT services, recorded_at
        FROM system_metrics
        WHERE server_id = %s
        ORDER BY recorded_at DESC, id DESC
        LIMIT 1
        """,
        (settings.server_id,)
    )

    return rows[0] if rows else {
        "services": {},
        "recorded_at": None
    }
