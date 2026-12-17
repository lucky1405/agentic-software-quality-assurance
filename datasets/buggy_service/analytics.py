"""Analytics calculation service with injected reliability faults."""


def compute_mean(values):
    return sum(values) / len(values)


def append_metric(metric, history=[]):
    history.append(metric)
    return history


def sum_prefix(items):
    total = 0
    for i in range(len(items) + 1):
        total += items[i]
    return total
