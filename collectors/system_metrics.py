import time
from datetime import datetime, timezone

import psutil

from collectors.network import collect_network
from backend.app.core.config import settings

def collect_system_metrics() -> dict:
    cpu = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()

    disk = psutil.disk_usage(
        settings.monitor_path
    )

    swap = psutil.swap_memory()

    uptime = max(
        0,
        int(time.time() - psutil.boot_time())
    )

    network = collect_network()

    return {
        "server_id": settings.server_id,
        "recorded_at": datetime.now(timezone.utc),
        "cpu_percent": cpu,
        "ram_percent": memory.percent,
        "ram_total_bytes": memory.total,
        "ram_available_bytes": memory.available,
        "disk_percent": disk.percent,
        "disk_total_bytes": disk.total,
        "disk_free_bytes": disk.free,
        "swap_percent": swap.percent,
        "uptime_seconds": uptime,
        **network
    }

if __name__ == "__main__":
    import json

    metrics = collect_system_metrics()
    print(json.dumps(
        metrics,
        indent=4,
        default=str
    ))