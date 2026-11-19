import json
import platform
import subprocess
from datetime import datetime, timezone
from backend.app.core.config import settings

PRIORITY_MAP = {
    "0": "CRITICAL",
    "1": "CRITICAL",
    "2": "CRITICAL",
    "3": "ERROR",
    "4": "WARNING",
    "5": "NOTICE",
    "6": "INFO",
    "7": "DEBUG"
}

def normalize_entry(entry: dict) -> dict:
    timestamp = datetime.fromtimestamp(
        int(entry["__REALTIME_TIMESTAMP"]) / 1_000_000,
        tz=timezone.utc
    )

    priority = str(
        entry.get("PRIORITY", "")
    )

    message = "[message omitted by policy]"

    if settings.journal_store_messages:
        raw_message = entry.get("MESSAGE")

        if isinstance(raw_message, str):
            message = raw_message[:2000].replace(
                "\x00", ""
            )

        else: 
            message = "[non-text journal entry]"

    service = entry.get("_SYSTEMD_UNIT")

    if not isinstance(service, str):
        service = entry.get("SYSLOG_IDENTIFIER")

    if not isinstance(service, str):
        service = "unknown"

    return {
        "server_id": settings.server_id,
        "recorded_at": timestamp,
        "source": "journald",
        "service": service[:255],
        "severity": PRIORITY_MAP.get(
            priority, "UNKNOWN"
        ),
        "message": message,
        "journal_cursor": entry["__CURSOR"],
        "metadata": {
            "priority": priority,
            "boot_id": entry.get("_BOOT_ID")
        }
    }

def collect_journal() -> tuple[list[dict], bool]:
    if platform.system() != "Linux":
        return [], False

    if not settings.journal_units:
        return [], False

    fields = (
        "_SYSTEMD_UNIT,"
        "SYSLOG_IDENTIFIER,"
        "PRIORITY,"
        "_BOOT_ID"
    )

    if settings.journal_store_messages:
        fields += ",MESSAGE"

    command = [
        "journalctl",
        "--no-pager",
        "--output=json",
        f"--output-fields={fields}",
        f"--since=-{settings.journal_lookback}min",
        f"--lines={settings.journal_batch_limit + 1}"
    ]

    for unit in settings.journal_units:
        command.append(f"--unit={unit}")

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=10,
        check=True
    )

    if "not seeing messages" in result.stderr.lower():
        raise PermissionError(
            "Insufficient journal permissions"
        )

    entries = [
        json.loads(line)
        for line in result.stdout.splitlines()
        if line.strip()
    ]

    truncated = (
        len(entries) > settings.journal_batch_limit
    )

    selected_entries = entries[
        -settings.journal_batch_limit:
    ] 

    return [
        normalize_entry(entry)
        for entry in selected_entries
    ], truncated

if __name__ == "__main__":
    entries, truncated = collect_journal()

    print(json.dumps(
        {
            "entries": entries,
            "truncated": truncated
        },
        indent=4,
        default=str
    ))