"""Baseline comparison benchmark comparing No-Repair, Single-Shot, and Full ASQA across datasets."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.agents.orchestrator import MultiAgentOrchestrator
from backend.analysis.ingestion import RepositoryIngestor


def evaluate_system_on_datasets(
    system_name: str,
    datasets_dir: Path,
    orchestrator_kwargs: dict[str, Any],
) -> dict[str, Any]:
    ingestor = RepositoryIngestor()
    per_dataset: list[dict[str, Any]] = []

    for ds_dir in sorted(datasets_dir.iterdir()):
        if not ds_dir.is_dir() or ds_dir.name.startswith("."):
            continue
        snapshot = ingestor.ingest_directory(ds_dir, repo_name=ds_dir.name)
        orch = MultiAgentOrchestrator(**orchestrator_kwargs)
        started = time.perf_counter()
        result = orch.run_pipeline(snapshot, persist=False)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        summary = result["summary"]
        init_defects = summary["initial_defect_count"]
        rem_defects = summary["remaining_defect_count"]
        resolution_rate = (
            (init_defects - rem_defects) / init_defects if init_defects > 0 else 1.0
        )
        per_dataset.append(
            {
                "dataset": ds_dir.name,
                "initial_defects": init_defects,
                "remaining_defects": rem_defects,
                "resolution_rate": round(resolution_rate, 4),
                "initial_quality": summary["initial_quality_score"],
                "final_quality": summary["final_quality_score"],
                "quality_gain": round(
                    summary["final_quality_score"] - summary["initial_quality_score"], 4
                ),
                "initial_test_pass_rate": summary["initial_test_pass_rate"],
                "final_test_pass_rate": summary["final_test_pass_rate"],
                "patches_accepted": summary["patches_accepted"],
                "runtime_ms": round(elapsed_ms, 2),
            }
        )

    n = max(1, len(per_dataset))
    return {
        "system": system_name,
        "dataset_count": len(per_dataset),
        "avg_initial_quality": round(sum(r["initial_quality"] for r in per_dataset) / n, 4),
        "avg_final_quality": round(sum(r["final_quality"] for r in per_dataset) / n, 4),
        "avg_quality_gain": round(sum(r["quality_gain"] for r in per_dataset) / n, 4),
        "avg_initial_test_pass_rate": round(
            sum(r["initial_test_pass_rate"] for r in per_dataset) / n, 4
        ),
        "avg_final_test_pass_rate": round(
            sum(r["final_test_pass_rate"] for r in per_dataset) / n, 4
        ),
        "defect_resolution_rate": round(sum(r["resolution_rate"] for r in per_dataset) / n, 4),
        "avg_runtime_ms": round(sum(r["runtime_ms"] for r in per_dataset) / n, 2),
        "per_dataset": per_dataset,
    }


def run_baselines(output_path: Path | None = None) -> dict[str, Any]:
    datasets_dir = ROOT_DIR / "datasets"
    configs = [
        (
            "Static-Only Baseline (No Repair)",
            {"enable_rca": False, "enable_test_gen": False, "enable_repair": False},
        ),
        (
            "Single-Shot Repair Baseline",
            {
                "enable_rca": False,
                "enable_test_gen": False,
                "enable_repair": True,
                "max_repair_iterations": 1,
            },
        ),
        (
            "ASQA Full Multi-Agent Framework",
            {
                "enable_rca": True,
                "enable_test_gen": True,
                "enable_repair": True,
                "max_repair_iterations": 6,
                "quality_threshold": 0.85,
            },
        ),
    ]

    systems = [
        evaluate_system_on_datasets(name, datasets_dir, kwargs) for name, kwargs in configs
    ]
    payload = {"experiment": "baseline_comparison", "systems": systems}
    out = output_path or (ROOT_DIR / "experiments" / "results" / "baseline_comparison.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_baselines()
    print(json.dumps(res, indent=2))
