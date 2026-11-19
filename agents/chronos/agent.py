
from psycopg.types.json import Jsonb

from backend.app.database.connection import (
    get_connection
)

from backend.app.core.config import settings


class Chronos:

    name = "CHRONOS"

    def save_metrics(self, conn, metrics: dict):

        query = """
            INSERT INTO system_metrics (
                server_id,
                recorded_at,
                cpu_percent,
                ram_percent,
                ram_total_bytes,
                ram_available_bytes,
                disk_percent,
                disk_total_bytes,
                disk_free_bytes,
                swap_percent,
                uptime_seconds,
                network_sent_bytes,
                network_recv_bytes,
                services
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s, %s, %s,
                %s, %s
            )
        """

        conn.execute(query, (
            metrics["server_id"],
            metrics["recorded_at"],
            metrics["cpu_percent"],
            metrics["ram_percent"],
            metrics["ram_total_bytes"],
            metrics["ram_available_bytes"],
            metrics["disk_percent"],
            metrics["disk_total_bytes"],
            metrics["disk_free_bytes"],
            metrics["swap_percent"],
            metrics["uptime_seconds"],
            metrics["network_sent_bytes"],
            metrics["network_recv_bytes"],
            Jsonb(metrics.get("services", {}))
        ))


    def save_logs(self, entries: list[dict]):

        if not entries:
            return

        query = """
            INSERT INTO system_logs (
                server_id,
                recorded_at,
                source,
                service,
                severity,
                message,
                journal_cursor,
                metadata
            )
            VALUES (
                %s, %s, %s, %s,
                %s, %s, %s, %s
            )
            ON CONFLICT (
                server_id,
                journal_cursor
            )
            DO NOTHING
        """

        rows = [
            (
                entry["server_id"],
                entry["recorded_at"],
                entry["source"],
                entry["service"],
                entry["severity"],
                entry["message"],
                entry["journal_cursor"],
                Jsonb(entry["metadata"])
            )
            for entry in entries
        ]

        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.executemany(query, rows)


    def save_event(self, conn, event: dict):

        query = """
            INSERT INTO system_events (
                server_id,
                agent,
                event_type,
                severity,
                message,
                metadata
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        conn.execute(query, (
            settings.server_id,
            event["agent"],
            event["event_type"],
            event["severity"],
            event["message"],
            Jsonb(event.get("metadata", {}))
        ))


    def process_observation(
        self,
        conn,
        observation: dict
    ):

        rule_id = observation["rule_id"]
        active = observation["active"]

        previous = conn.execute(
            """
            SELECT is_active
            FROM alert_states
            WHERE server_id = %s
            AND rule_id = %s
            """,
            (settings.server_id, rule_id)
        ).fetchone()

        previous_active = (
            previous["is_active"]
            if previous
            else False
        )

        if previous is None or previous_active != active:

            conn.execute(
                """
                INSERT INTO alert_states (
                    server_id,
                    rule_id,
                    is_active
                )
                VALUES (%s, %s, %s)

                ON CONFLICT (server_id, rule_id)
                DO UPDATE SET
                    is_active = EXCLUDED.is_active,
                    updated_at = NOW()
                """,
                (
                    settings.server_id,
                    rule_id,
                    active
                )
            )

        if previous_active == active:
            return None

        event = {
            "agent": "SENTINEL",

            "event_type": (
                "ANOMALY_DETECTED"
                if active
                else "CONDITION_RECOVERED"
            ),

            "severity": (
                observation["severity"]
                if active
                else "INFO"
            ),

            "message": observation["message"],

            "metadata": {
                "rule_id": rule_id,
                "active": active,
                **observation["metadata"]
            }
        }

        self.save_event(conn, event)

        return event


    def persist_cycle(
        self,
        metrics: dict,
        observations: list[dict]
    ) -> list[dict]:

        events = []

        with get_connection() as conn:

            self.save_metrics(conn, metrics)

            for observation in observations:

                event = self.process_observation(
                    conn,
                    observation
                )

                if event:
                    events.append(event)

        return events
