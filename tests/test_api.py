"""API endpoint tests using FastAPI TestClient."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.api.routes import get_db, reset_db_cache
from backend.database.db import DatabaseManager
from backend.main import create_app


@pytest.fixture()
def client(tmp_path):
    reset_db_cache()
    test_db = DatabaseManager(str(tmp_path / "api_test.db"))
    app = create_app()
    app.dependency_overrides[get_db] = lambda: test_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    reset_db_cache()


def test_health_and_root_endpoints(client: TestClient):
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "service" in root_resp.json()

    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"


def test_analyze_inline_and_retrieve_history(client: TestClient):
    payload = {
        "repo_name": "calc-service",
        "files": {
            "calc.py": "def divide(a, b):\n    return a / b\n",
        },
        "max_repair_iterations": 3,
        "quality_threshold": 0.75,
    }
    resp = client.post("/api/v1/analyze/inline", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    analysis_id = data["analysis_id"]
    assert data["summary"]["patches_accepted"] >= 1

    list_resp = client.get("/api/v1/analyses")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    detail_resp = client.get(f"/api/v1/analyses/{analysis_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["repo_name"] == "calc-service"


def test_analyze_inline_rejects_missing_python_files(client: TestClient):
    resp = client.post(
        "/api/v1/analyze/inline",
        json={"repo_name": "invalid", "files": {"notes.txt": "hello"}},
    )
    assert resp.status_code == 400


def test_datasets_and_experiments_endpoints(client: TestClient):
    ds_resp = client.get("/api/v1/datasets")
    assert ds_resp.status_code == 200
    datasets = ds_resp.json()["datasets"]
    assert len(datasets) >= 6

    exp_resp = client.get("/api/v1/experiments")
    assert exp_resp.status_code == 200
    saved = exp_resp.json()["saved_results"]
    assert "baseline_comparison" in saved
    assert "ablation_study" in saved
