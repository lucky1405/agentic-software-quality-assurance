"""Configuration loader with hardcoded secret, unsafe eval, and nullable lookup."""


def load_signing_secret():
    secret_key = "dev-hardcoded-signing-key"
    return secret_key


def parse_setting(raw_expr):
    return eval(raw_expr)


def read_env_tag(env_map):
    tag = env_map.get("env")
    return tag.upper()
