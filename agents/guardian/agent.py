
from security.sanitizer import (
    safe_identifier,
    safe_number
)


class Guardian:

    name = "GUARDIAN"

    allowed_metrics = {
        "cpu_percent",
        "ram_percent",
        "disk_percent",
        "swap_percent"
    }

    allowed_severities = {
        "CRITICAL",
        "ERROR",
        "WARNING",
        "NOTICE",
        "INFO",
        "DEBUG"
    }

    def prepare_context(
        self,
        event: dict,
        metrics: list[dict],
        log_counts: list[dict]
    ) -> dict:

        metadata = event.get("metadata") or {}

        severity = event.get("severity")

        if severity not in self.allowed_severities:
            severity = "UNKNOWN"

        incident = {
            "evidence_id": f"E-{event['id']}",

            "type": "anomaly",

            "rule": safe_identifier(
                metadata.get("rule_id")
            ),

            "severity": severity,

            "timestamp": event[
                "created_at"
            ].isoformat()
        }

        metric_name = metadata.get("metric")

        if metric_name in self.allowed_metrics:

            incident["metric"] = metric_name

            incident["value"] = safe_number(
                metadata.get("value")
            )

            incident["threshold"] = safe_number(
                metadata.get("threshold")
            )

        if "service" in metadata:

            incident["service"] = safe_identifier(
                metadata["service"]
            )

            status = metadata.get("status") or {}

            incident["service_state"] = {
                key: safe_identifier(status.get(key))
                for key in (
                    "load_state",
                    "active_state",
                    "sub_state"
                )
            }

        evidence = [incident]

        for row in metrics:

            evidence.append({
                "evidence_id": f"M-{row['id']}",

                "type": "system_metrics",

                "timestamp": row[
                    "recorded_at"
                ].isoformat(),

                "cpu_percent": safe_number(
                    row["cpu_percent"]
                ),

                "ram_percent": safe_number(
                    row["ram_percent"]
                ),

                "disk_percent": safe_number(
                    row["disk_percent"]
                ),

                "swap_percent": safe_number(
                    row["swap_percent"]
                )
            })

        for index, row in enumerate(log_counts):

            severity = row.get("severity")

            if severity not in self.allowed_severities:
                continue

            evidence.append({
                "evidence_id": f"L-{index + 1}",

                "type": "journal_summary",

                "severity": severity,

                "count": safe_number(
                    row["total"]
                )
            })

        return {
            "event_id": event["id"],

            "evidence": evidence,

            "limitations": [
                "Raw journal messages are excluded.",
                "Process-level metrics are unavailable.",
                "Correlation does not establish causality."
            ]
        }
