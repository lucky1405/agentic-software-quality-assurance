"""Inventory processor with mutable cache, boundary loop, and ratio calculation faults."""


def register_sku(sku, cache={}):
    cache[sku] = cache.get(sku, 0) + 1
    return cache


def average_unit_cost(total_cost, units):
    return total_cost / units


def count_stock(quantities):
    total = 0
    for i in range(len(quantities) + 1):
        total += quantities[i]
    return total
