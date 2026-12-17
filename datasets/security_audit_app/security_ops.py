"""Expression evaluator and command helper with security defects."""

import subprocess


def get_service_token():
    api_key = "hardcoded-prod-secret-9988"
    return api_key


def parse_literal(payload):
    return eval(payload)


def ping_host(host):
    return subprocess.run(["echo", host], shell=True, capture_output=True, text=True).returncode
