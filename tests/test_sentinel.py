
from agents.sentinel.agent import Sentinel
from backend.app.core.config import settings


def test_normal_metrics():

    sentinel = Sentinel()

    metrics = {
        "cpu_percent": 0,
        "ram_percent": 0,
        "disk_percent": 0,
        "services": {}
    }

    observations = sentinel.evaluate(metrics)

    active = [
        item for item in observations
        if item["active"]
    ]

    assert len(active) == 0


def test_cpu_threshold():

    sentinel = Sentinel()

    metrics = {
        "cpu_percent": settings.cpu_threshold,
        "ram_percent": 0,
        "disk_percent": 0,
        "services": {}
    }

    observations = sentinel.evaluate(metrics)

    cpu = next(
        item for item in observations
        if item["rule_id"] == "cpu_high"
    )

    assert cpu["active"] is True


def test_critical_resources():
    sentinel = Sentinel()

    metrics = {
        "cpu_percent": 100,
        "ram_percent": 100,
        "disk_percent": 100,
        "services": {}
    }

    observations = sentinel.evaluate(metrics)

    assert len(observations) == 3

    exepected_rules = {
        "cpu_high",
        "ram_high",
        "disk_high"
    }

    detected_rules = {
        item["rule_id"]
        for item in observations
    }

    assert detected_rules == exepected_rules, (
        f"Missing rules: {exepected_rules - detected_rules}"
    )

    assert all(
        item["active"]
        and item["severity"] == "CRITICAL"
        for item in observations
    )


def test_service_failure():

    sentinel = Sentinel()

    metrics = {
        "cpu_percent": 0,
        "ram_percent": 0,
        "disk_percent": 0,

        "services": {
            "nginx.service": {
                "load_state": "loaded",
                "active_state": "failed",
                "sub_state": "failed"
            }
        }
    }

    observations = sentinel.evaluate(metrics)

    service = next(
        item for item in observations
        if item["rule_id"] == "service:nginx.service"
    )

    assert service["active"] is True

    assert service["severity"] == "ERROR"


def test_unknown_service_state():

    sentinel = Sentinel()

    metrics = {
        "cpu_percent": 0,
        "ram_percent": 0,
        "disk_percent": 0,

        "services": {
            "nginx.service": {
                "load_state": "unknown",
                "active_state": "unknown",
                "sub_state": "unknown"
            }
        }
    }

    observations = sentinel.evaluate(metrics)

    assert not any(
        item["rule_id"] == "service:nginx.service"
        for item in observations
    )
