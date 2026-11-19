
import os
import socket
from pathlib import Path
from dataclasses import dataclass

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[3]

load_dotenv(BASE_DIR / ".env")


def get_list(name: str) -> tuple[str, ...]:
    return tuple(
        item.strip()
        for item in os.getenv(name, "").split(",")
        if item.strip()
    )


def get_bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).lower() in {
        "true", "1", "yes"
    }


@dataclass(frozen=True)
class Settings:

    app_name: str = os.getenv("APP_NAME", "AEGIS")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    app_env: str = os.getenv("APP_ENV", "development")

    server_id: str = os.getenv(
        "SERVER_ID",
        socket.gethostname()
    )

    db_host: str = os.getenv("DB_HOST", "127.0.0.1")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_name: str = os.getenv("DB_NAME", "aegis_db")
    db_user: str = os.getenv("DB_USER", "aegis_user")
    db_password: str = os.getenv("DB_PASSWORD", "")

    monitor_interval: int = int(
        os.getenv("MONITOR_INTERVAL", "30")
    )

    monitor_path: str = os.getenv("MONITOR_PATH", "/")

    cpu_threshold: float = float(
        os.getenv("CPU_THRESHOLD", "85")
    )

    ram_threshold: float = float(
        os.getenv("RAM_THRESHOLD", "85")
    )

    disk_threshold: float = float(
        os.getenv("DISK_THRESHOLD", "85")
    )

    monitored_services: tuple[str, ...] = get_list(
        "MONITORED_SERVICES"
    )

    journal_units: tuple[str, ...] = get_list(
        "JOURNAL_UNITS"
    )

    journal_lookback: int = int(
        os.getenv("JOURNAL_LOOKBACK_MINUTES", "5")
    )

    journal_batch_limit: int = int(
        os.getenv("JOURNAL_BATCH_LIMIT", "200")
    )

    journal_store_messages: bool = get_bool(
        "JOURNAL_STORE_MESSAGES"
    )

    autonomy_level: int = int(
        os.getenv("AUTONOMY_LEVEL", "0")
    )

    log_level: str = os.getenv(
        "LOG_LEVEL", "INFO"
    ).upper()

    def __post_init__(self):

        if self.monitor_interval < 5:
            raise ValueError(
                "MONITOR_INTERVAL must be at least 5 seconds"
            )

        for threshold in (
            self.cpu_threshold,
            self.ram_threshold,
            self.disk_threshold
        ):
            if not 0 < threshold <= 100:
                raise ValueError("Invalid monitoring threshold")

        if not 1 <= self.journal_lookback <= 60:
            raise ValueError("Invalid journal lookback")

        if not 1 <= self.journal_batch_limit <= 1000:
            raise ValueError("Invalid journal batch limit")

        if self.autonomy_level not in (0, 1):
            raise ValueError(
                "AEGIS Genesis only supports autonomy level 0 and 1"
            )


settings = Settings()
