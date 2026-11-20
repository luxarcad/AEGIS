
import os

from dataclasses import dataclass

from backend.app.core.config import settings, get_bool


@dataclass(frozen=True)
class OracleSettings:

    enabled: bool = get_bool(
        "ORACLE_ENABLED", "false"
    )

    ollama_url: str = os.getenv(
        "OLLAMA_URL",
        "http://127.0.0.1:11434"
    ).rstrip("/")

    ollama_model: str = os.getenv(
        "OLLAMA_MODEL",
        "qwen2.5:3b"
    )

    timeout: int = int(
        os.getenv("OLLAMA_TIMEOUT", "90")
    )

    interval: int = int(
        os.getenv("ORACLE_INTERVAL", "30")
    )

    max_retries: int = int(
        os.getenv("ORACLE_MAX_RETRIES", "3")
    )

    retry_seconds: int = int(
        os.getenv("ORACLE_RETRY_SECONDS", "120")
    )

    context_minutes: int = int(
        os.getenv("ORACLE_CONTEXT_MINUTES", "15")
    )

    context_metrics: int = int(
        os.getenv("ORACLE_CONTEXT_METRICS", "10")
    )

    def __post_init__(self):

        allowed_urls = {
            "http://127.0.0.1:11434",
            "http://127.0.0.1:11435"
        }

        if self.ollama_url not in allowed_urls:
            raise ValueError(
                "ORACLE requires a local Ollama endpoint"
            )

        if not 10 <= self.timeout <= 300:
            raise ValueError("Invalid OLLAMA_TIMEOUT")

        if not 10 <= self.interval <= 3600:
            raise ValueError("Invalid ORACLE_INTERVAL")

        if not 1 <= self.max_retries <= 10:
            raise ValueError("Invalid retry limit")

        if not 30 <= self.retry_seconds <= 3600:
            raise ValueError("Invalid retry interval")

        if not 1 <= self.context_minutes <= 60:
            raise ValueError("Invalid context window")

        if not 1 <= self.context_metrics <= 30:
            raise ValueError("Invalid context sample limit")

        if self.enabled and settings.autonomy_level != 1:
            raise ValueError(
                "ORACLE requires autonomy level 1"
            )


oracle_settings = OracleSettings()
