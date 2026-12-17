import pytest
from analytics import append_metric, compute_mean, sum_prefix


def test_compute_mean_valid():
    assert compute_mean([2, 4, 6]) == 4.0


def test_compute_mean_empty_raises():
    with pytest.raises(ValueError):
        compute_mean([])


def test_append_metric_isolated():
    a = append_metric("cpu")
    b = append_metric("mem")
    assert a is not b


def test_sum_prefix_valid():
    assert sum_prefix([1, 2, 3]) == 6
