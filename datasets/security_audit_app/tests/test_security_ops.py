from security_ops import parse_literal, ping_host


def test_parse_literal():
    assert parse_literal("[1, 2, 3]") == [1, 2, 3]


def test_ping_host():
    assert ping_host("ok") == 0
