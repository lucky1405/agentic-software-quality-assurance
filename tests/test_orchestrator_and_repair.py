"""Integration tests for multi-agent orchestration, RCA, test generation, and self-healing repair."""

from __future__ import annotations

from backend.agents.orchestrator import MultiAgentOrchestrator
from backend.analysis.ingestion import RepositoryIngestor
from backend.database.db import DatabaseManager


def test_orchestrator_end_to_end_self_healing(tmp_path):
    db_file = tmp_path / "test_asqa.db"
    db = DatabaseManager(str(db_file))
    ingestor = RepositoryIngestor()

    buggy_source = """
def average_scores(scores):
    return sum(scores) / len(scores)

def append_item(val, bucket=[]):
    bucket.append(val)
    return bucket
"""
    snapshot = ingestor.ingest_inline(
        repo_name="buggy-utils",
        files={"utils.py": buggy_source},
    )

    orchestrator = MultiAgentOrchestrator(db=db, max_repair_iterations=4, quality_threshold=0.75)
    result = orchestrator.run_pipeline(snapshot)

    assert result["status"] == "completed"
    summary = result["summary"]
    assert summary["initial_defect_count"] >= 2
    assert summary["patches_accepted"] >= 1
    assert summary["final_quality_score"] >= summary["initial_quality_score"]
    assert summary["final_test_pass_rate"] == 1.0
    assert len(result["traces"]) == 6

    persisted = db.get_analysis(result["analysis_id"])
    assert persisted is not None
    assert persisted["repo_name"] == "buggy-utils"
    assert len(persisted["patches"]) >= 1
