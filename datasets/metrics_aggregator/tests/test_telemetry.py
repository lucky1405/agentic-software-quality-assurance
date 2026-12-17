import pytest
from telemetry import mean_latency, summarize_counts, throughput_per_sec


def test_mean_latency_empty():
    with pytest.raises(ValueError):
        mean_latency([])


def test_throughput_zero_seconds():
    with pytest.raises(ValueError):
        throughput_per_sec(10, 0)


def test_summarize_counts():
    assert summarize_counts([1, 2, 3]) == 6
