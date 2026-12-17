import pytest
from pipeline import extract_username, finalize_batch, normalize_ratio, safe_parse_int


def test_normalize_ratio_valid():
    assert normalize_ratio(10, 2) == 5.0


def test_normalize_ratio_zero():
    with pytest.raises(ValueError):
        normalize_ratio(10, 0)


def test_extract_username_valid():
    assert extract_username({"user": " alice "}) == "alice"


def test_extract_username_missing():
    with pytest.raises(ValueError):
        extract_username({})


def test_finalize_batch():
    assert finalize_batch([1, 2]) == 2


def test_safe_parse_int():
    assert safe_parse_int("7") == 7
