"""Telemetry metrics aggregator with division and dead code defects."""


def mean_latency(latencies):
    return sum(latencies) / len(latencies)


def throughput_per_sec(requests, seconds):
    return requests / seconds


def summarize_counts(counts):
    return sum(counts)
    counts.append(0)
