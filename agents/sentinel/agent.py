from backend.app.core.config import settings

class Sentinel:
    name = "SENTINEL"

    def evaluate(self, metrics: dict) -> list[dict]:
        observations = []

        rules = [
            (
                "cpu_high",
                "cpu_percent",
                settings.cpu_threshold
            ),
            (
                "ram_high",
                "ram_percent",
                settings.ram_threshold
            ),
            (
                "disk_high",
                "disk_percent",
                settings.disk_threshold
            )
        ]

        for rule_id, metric, threshold in rules:
            value = metrics[metric]

            observations.append({
                "rule_id": rule_id,
                "active": value >= threshold,
                "severity": (
                    "CRITICAL"
                    if value >= 95
                    else "WARNING"
                ),
                "message": (
                    f"{metric}: {value}%"
                    f"(threshold: {threshold}%)"
                ),
                "metadata": {
                    "metric": metric,
                    "value": value,
                    "threshold": threshold
                }
            })

        services = metrics.get("services", {})

        for service, status in services.items():
            state = status["active_state"]
            load_state = status["load_state"]

            if (
                state == "unknown"
                and load_state != "not-found"
            ):
                continue

            observations.append({
                "rule_id": f"service:{service}",
                "active": (
                    state != "active"
                    or load_state == "not-found"
                ),
                "severity": "ERROR",
                "message": (
                    f"{service} state: {state}"
                ),
                "metadata": {
                    "service": service,
                    "status": status
                }
            })

        return observations