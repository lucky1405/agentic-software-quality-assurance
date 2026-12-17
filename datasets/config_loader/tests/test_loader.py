import pytest
from loader import parse_setting, read_env_tag


def test_parse_setting():
    assert parse_setting("{'retries': 3}") == {"retries": 3}


def test_read_env_tag_valid():
    assert read_env_tag({"env": "prod"}) == "PROD"


def test_read_env_tag_missing():
    with pytest.raises(ValueError):
        read_env_tag({})
