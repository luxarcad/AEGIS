import platform
import subprocess

from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger("COLLECTOR.SYSTEMD")

def collect_service_status(service: str) -> dict:
    command = [
        "systemctl",
        "show",
        "--property=LoadState,ActiveState,SubState",
        "--",
        service
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )

        properties = {}

        for line in result.stdout.splitlines():
            key, separator, value = line.partition("=")

            if separator:
                properties[key] = value

        return {
            "load_state": properties.get(
                "LoadState", "unknown"
            ),
            "active_state": properties.get(
                "ActiveState", "unknown"
            ),
            "sub_state": properties.get(
                "SubState", "unknown"
            )
        }

    except (OSError, subprocess.TimeoutExpired) as exc:
        logger.warning(
            "service_query_failed",
            service=service,
            error_type=type(exc).__name__
        )

        return {
            "load_state": "unknown",
            "active_state": "unknown",
            "sub_state": "unknown"
        }

def collect_services() -> dict:
    if platform.system() != "Linux":
        return {}

    return {
        service: collect_service_status(service)
        for service in settings.monitored_services
    }

if __name__ == "__main__":
    import json
    print(json.dumps(
        collect_services(),
        indent=4
    ))