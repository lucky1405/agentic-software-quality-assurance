import pytest
from inventory import average_unit_cost, count_stock, register_sku


def test_register_sku_isolated():
    c1 = register_sku("A1")
    c2 = register_sku("B2")
    assert c1 is not c2


def test_average_unit_cost_zero():
    with pytest.raises(ValueError):
        average_unit_cost(100, 0)


def test_count_stock():
    assert count_stock([3, 4, 5]) == 12
