"""Ablation study evaluating individual contributions of RCA, TestGen, and Iterative Repair."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.baselines.run_baselines import evaluate_system_on_datasets


def run_ablation(output_path: Path | None = None) -> dict[str, Any]:
    datasets_dir = ROOT_DIR / "datasets"
    variants_cfg = [
        (
            "Full ASQA (6 Agents)",
            {
                "enable_rca": True,
                "enable_test_gen": True,
                "enable_repair": True,
                "max_repair_iterations": 6,
                "quality_threshold": 0.85,
            },
        ),
        (
            "w/o Automated Test Generation",
            {
                "enable_rca": True,
                "enable_test_gen": False,
                "enable_repair": True,
                "max_repair_iterations": 6,
                "quality_threshold": 0.85,
            },
        ),
        (
            "w/o Root Cause Analysis",
            {
                "enable_rca": False,
                "enable_test_gen": True,
                "enable_repair": True,
                "max_repair_iterations": 6,
                "quality_threshold": 0.85,
            },
        ),
        (
            "w/o Iterative Loop (1 Iteration)",
            {
                "enable_rca": True,
                "enable_test_gen": True,
                "enable_repair": True,
                "max_repair_iterations": 1,
                "quality_threshold": 0.85,
            },
        ),
        (
            "w/o Self-Healing Repair",
            {
                "enable_rca": True,
                "enable_test_gen": True,
                "enable_repair": False,
                "max_repair_iterations": 0,
                "quality_threshold": 0.85,
            },
        ),
    ]

    variants = []
    for name, kwargs in variants_cfg:
        summary = evaluate_system_on_datasets(name, datasets_dir, kwargs)
        summary["variant"] = summary.pop("system")
        variants.append(summary)

    payload = {"experiment": "ablation_study", "variants": variants}
    out = output_path or (ROOT_DIR / "experiments" / "results" / "ablation_study.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_ablation()
    print(json.dumps(res, indent=2))
