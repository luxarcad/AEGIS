import time
import httpx
from psycopg.types.json import Jsonb

from agents.oracle.agent import Oracle
from intelligence.llm.ollama_client import OllamaClient

from backend.app.core.config import settings
from backend.app.core.oracle_config import oracle_settings
from backend.app.database.connection import get_connection
from backend.app.core.logging import (
    configure_logging,
    get_logger
)

class OracleWorker:

    def __init__(self, llm: OllamaClient):

        self.llm = llm
        self.oracle = Oracle(llm)
        self.logger = get_logger("ORACLE.WORKER")


    def enqueue_events(self, conn):

        conn.execute(
            """
            INSERT INTO oracle_diagnoses (event_id)

            SELECT e.id
            FROM system_events e

            WHERE e.server_id = %s
            AND e.agent = 'SENTINEL'
            AND e.event_type = 'ANOMALY_DETECTED'

            AND NOT EXISTS (
                SELECT 1
                FROM oracle_diagnoses d
                WHERE d.event_id = e.id
            )

            ORDER BY e.id ASC

            LIMIT 100

            ON CONFLICT (event_id) DO NOTHING
            """,
            (settings.server_id,)
        )


    def recover_interrupted_jobs(self, conn):

        conn.execute(
            """
            UPDATE oracle_diagnoses d

            SET
                status = CASE
                    WHEN d.attempts >= %s
                    THEN 'failed'
                    ELSE 'pending'
                END,

                error_message = 'Interrupted inference',

                updated_at = NOW(),

                next_retry_at = NOW()

            FROM system_events e

            WHERE e.id = d.event_id
            AND e.server_id = %s
            AND d.status = 'processing'
            """,
            (
                oracle_settings.max_retries,
                settings.server_id
            )
        )


    def get_pending_job(self, conn):

        return conn.execute(
            """
            SELECT d.event_id, d.attempts

            FROM oracle_diagnoses d

            JOIN system_events e
                ON e.id = d.event_id

            WHERE d.status = 'pending'

            AND e.server_id = %s

            AND d.next_retry_at <= NOW()

            AND d.attempts < %s

            ORDER BY d.created_at ASC, d.event_id ASC

            LIMIT 1
            """,
            (
                settings.server_id,
                oracle_settings.max_retries
            )
        ).fetchone()


    def get_event(self, conn, event_id):

        return conn.execute(
            """
            SELECT *
            FROM system_events

            WHERE id = %s
            AND server_id = %s
            """,
            (
                event_id,
                settings.server_id
            )
        ).fetchone()


    def get_metrics(self, conn, event):

        return conn.execute(
            """
            SELECT
                id,
                recorded_at,
                cpu_percent,
                ram_percent,
                disk_percent,
                swap_percent

            FROM system_metrics

            WHERE server_id = %s

            AND recorded_at <= %s

            AND recorded_at >= (
                %s::timestamptz
                - (%s * INTERVAL '1 minute')
            )

            ORDER BY recorded_at DESC, id DESC

            LIMIT %s
            """,
            (
                settings.server_id,
                event["created_at"],
                event["created_at"],
                oracle_settings.context_minutes,
                oracle_settings.context_metrics
            )
        ).fetchall()


    def get_log_summary(self, conn, event):

        return conn.execute(
            """
            SELECT
                severity,
                COUNT(*) AS total

            FROM system_logs

            WHERE server_id = %s

            AND recorded_at <= %s

            AND recorded_at >= (
                %s::timestamptz
                - (%s * INTERVAL '1 minute')
            )

            GROUP BY severity

            ORDER BY severity
            """,
            (
                settings.server_id,
                event["created_at"],
                event["created_at"],
                oracle_settings.context_minutes
            )
        ).fetchall()


    def mark_processing(self, conn, event_id):

        conn.execute(
            """
            UPDATE oracle_diagnoses

            SET
                status = 'processing',
                attempts = attempts + 1,
                model = %s,
                updated_at = NOW(),
                error_message = NULL

            WHERE event_id = %s
            """,
            (
                oracle_settings.ollama_model,
                event_id
            )
        )


    def mark_completed(
        self,
        conn,
        event_id,
        context,
        diagnosis
    ):

        conn.execute(
            """
            UPDATE oracle_diagnoses

            SET
                status = 'completed',
                context = %s,
                diagnosis = %s,
                error_message = NULL,
                completed_at = NOW(),
                updated_at = NOW()

            WHERE event_id = %s
            """,
            (
                Jsonb(context),
                Jsonb(diagnosis),
                event_id
            )
        )


    def mark_failed_attempt(
        self,
        conn,
        event_id,
        error_type
    ):

        conn.execute(
            """
            UPDATE oracle_diagnoses

            SET
                status = CASE
                    WHEN attempts >= %s
                    THEN 'failed'
                    ELSE 'pending'
                END,

                error_message = %s,

                updated_at = NOW(),

                next_retry_at = NOW()
                    + (%s * INTERVAL '1 second')

            WHERE event_id = %s
            """,
            (
                oracle_settings.max_retries,
                error_type,
                oracle_settings.retry_seconds,
                event_id
            )
        )


    def run_cycle(self):

        with get_connection() as conn:

            conn.autocommit = True

            lock = conn.execute(
                """
                SELECT pg_try_advisory_lock(
                    hashtext(%s),
                    hashtext(%s)
                ) AS acquired
                """,
                (
                    settings.server_id,
                    "aegis-oracle"
                )
            ).fetchone()

            if not lock["acquired"]:

                self.logger.debug(
                    "oracle_worker_already_running"
                )

                return

            # La conexión mantiene el bloqueo
            # hasta que termina este ciclo.

            self.recover_interrupted_jobs(conn)

            self.enqueue_events(conn)

            job = self.get_pending_job(conn)

            if not job:
                return

            event_id = job["event_id"]

            if not self.llm.available():

                self.logger.warning(
                    "ollama_unavailable",
                    pending_event=event_id
                )

                return

            self.mark_processing(
                conn,
                event_id
            )

            try:

                event = self.get_event(
                    conn,
                    event_id
                )

                if event is None:
                    raise ValueError("Event not found")

                metrics = self.get_metrics(
                    conn,
                    event
                )

                log_counts = self.get_log_summary(
                    conn,
                    event
                )

                context, diagnosis = self.oracle.analyze(
                    event,
                    metrics,
                    log_counts
                )

                self.mark_completed(
                    conn,
                    event_id,
                    context,
                    diagnosis
                )

                self.logger.info(
                    "diagnosis_completed",
                    event_id=event_id
                )

            except Exception as exc:

                error_type = type(exc).__name__

                self.mark_failed_attempt(
                    conn,
                    event_id,
                    error_type
                )

                self.logger.error(
                    "diagnosis_failed",
                    event_id=event_id,
                    error_type=error_type
                )


    def run(self):

        self.logger.info(
            "oracle_worker_started",
            model=oracle_settings.ollama_model,
            autonomy_level=settings.autonomy_level
        )

        while True:

            try:

                self.run_cycle()

            except Exception as exc:

                self.logger.error(
                    "oracle_cycle_failed",
                    error_type=type(exc).__name__
                )

            time.sleep(
                oracle_settings.interval
            )


def main():

    configure_logging()

    logger = get_logger("ORACLE.WORKER")

    if not oracle_settings.enabled:

        logger.info("oracle_disabled")

        return

    with httpx.Client(
        timeout=oracle_settings.timeout,
        trust_env=False,
        follow_redirects=False
    ) as client:

        llm = OllamaClient(client)

        worker = OracleWorker(llm)

        try:
            worker.run()

        except KeyboardInterrupt:
            logger.info("oracle_worker_stopped")


if __name__ == "__main__":

    main()
