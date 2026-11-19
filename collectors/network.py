import psutil

def collect_network() -> dict:
    counters = psutil.net_io_counters()

    if counters is None:
        return {
            "network_sent_bytes": 0,
            "network_recv_bytes": 0
        }

    return {
        "network_sent_bytes": counters.bytes_sent,
        "network_recv_bytes": counters.bytes_recv
    }