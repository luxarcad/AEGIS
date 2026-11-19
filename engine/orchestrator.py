
import signal
import threading
import time

from agents.sentinel.agent import Sentinel
from agents.chronos.agent import Chronos

from collectors.system_metrics import (
    collect_system_metrics
)

from collectors.systemd import collect_services
from collectors.journald import collect_journal

from backend.app.core.config import settings

from backend.app.core.logging import (
    configure_logging,
    get_logger
)


class Orchestrator:

    def __init__(self):

        self.sentinel = Sentinel()
        self.chronos = Chronos()

        self.logger = get_logger("ENGINE")

        self.stop_event = threading.Event()


    def run_monitoring_cycle(self):

        metrics = collect_system_metrics()

        metrics["services"] = collect_services()

        observations = self.sentinel.evaluate(
            metrics
        )

        events = self.chronos.persist_cycle(
            metrics,
            observations
        )

        for event in events:

            log_method = {
                "CRITICAL": self.logger.critical,
                "ERROR": self.logger.error,
                "WARNING": self.logger.warning
            }.get(
                event["severity"],
                self.logger.info
            )

            log_method(
                event["event_type"].lower(),
                agent=event["agent"],
                message=event["message"],
                metadata=event["metadata"]
            )

        self.logger.info(
            "monitoring_cycle_completed",
            cpu=metrics["cpu_percent"],
            ram=metrics["ram_percent"],
            disk=metrics["disk_percent"],
            services=len(metrics["services"]),
            new_events=len(events)
        )


    def run_journal_cycle(self):

        entries, truncated = collect_journal()

        self.chronos.save_logs(entries)

        if truncated:

            self.logger.warning(
                "journal_batch_truncated",
                limit=settings.journal_batch_limit
            )

        self.logger.debug(
            "journal_collection_completed",
            entries_observed=len(entries)
        )


    def run(self):

        self.logger.info(
            "engine_started",
            version=settings.app_version,
            interval=settings.monitor_interval,
            autonomy_level=settings.autonomy_level
        )

        while not self.stop_event.is_set():

            started_at = time.monotonic()

            try:

                self.run_monitoring_cycle()

            except Exception as exc:

                self.logger.error(
                    "monitoring_cycle_failed",
                    error_type=type(exc).__name__
                )

            try:

                self.run_journal_cycle()

            except Exception as exc:

                self.logger.error(
                    "journal_cycle_failed",
                    error_type=type(exc).__name__
                )

            elapsed = time.monotonic() - started_at

            wait_time = max(
                1,
                settings.monitor_interval - elapsed
            )

            self.stop_event.wait(wait_time)

        self.logger.info("engine_stopped")


    def shutdown(self, signum=None, frame=None):

        self.logger.info(
            "shutdown_requested",
            signal=signum
        )

        self.stop_event.set()


def main():

    configure_logging()

    orchestrator = Orchestrator()

    signal.signal(
        signal.SIGINT,
        orchestrator.shutdown
    )

    signal.signal(
        signal.SIGTERM,
        orchestrator.shutdown
    )

    orchestrator.run()


if __name__ == "__main__":

    main()
