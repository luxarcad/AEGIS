
from typing import Literal

from fastapi import (
    APIRouter,
    Query,
    HTTPException
)

from backend.app.api.routes import fetch_rows

from backend.app.core.config import settings


router = APIRouter(
    prefix="/api/v1/oracle",
    tags=["Oracle Intelligence"]
)


@router.get("/status")
def oracle_status():

    rows = fetch_rows(
        """
        SELECT

            COUNT(*) FILTER (
                WHERE d.status = 'pending'
            ) AS pending,

            COUNT(*) FILTER (
                WHERE d.status = 'processing'
            ) AS processing,

            COUNT(*) FILTER (
                WHERE d.status = 'completed'
            ) AS completed,

            COUNT(*) FILTER (
                WHERE d.status = 'failed'
            ) AS failed,

            MAX(d.updated_at) AS last_activity

        FROM oracle_diagnoses d

        JOIN system_events e
            ON e.id = d.event_id

        WHERE e.server_id = %s
        """,
        (settings.server_id,)
    )

    return {
        "agent": "ORACLE",

        "autonomy_level": settings.autonomy_level,

        "queue": rows[0]
    }


@router.get("/diagnoses")
def get_diagnoses(

    status: Literal[
        "pending",
        "processing",
        "completed",
        "failed"
    ] | None = None,

    limit: int = Query(
        default=20,
        ge=1,
        le=100
    )
):

    return fetch_rows(
        """
        SELECT
            d.event_id,
            d.status,
            d.model,
            d.attempts,
            d.diagnosis,
            d.error_message,
            d.created_at,
            d.completed_at,

            e.severity AS original_severity,
            e.event_type

        FROM oracle_diagnoses d

        JOIN system_events e
            ON e.id = d.event_id

        WHERE e.server_id = %s

        AND (
            %s::text IS NULL
            OR d.status = %s
        )

        ORDER BY d.created_at DESC, d.event_id DESC

        LIMIT %s
        """,
        (
            settings.server_id,
            status,
            status,
            limit
        )
    )


@router.get("/diagnoses/{event_id}")
def get_diagnosis(event_id: int):

    rows = fetch_rows(
        """
        SELECT d.*

        FROM oracle_diagnoses d

        JOIN system_events e
            ON e.id = d.event_id

        WHERE d.event_id = %s
        AND e.server_id = %s
        """,
        (
            event_id,
            settings.server_id
        )
    )

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="Diagnosis not found"
        )

    return rows[0]
