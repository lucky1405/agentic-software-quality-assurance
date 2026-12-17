"""Master experiment runner executing baselines, ablation study, and persisting summary reports."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from experiments.ablation.run_ablation import run_ablation
from experiments.baselines.run_baselines import run_baselines


def main() -> None:
    baselines = run_baselines()
    ablation = run_ablation()

    summary_md_lines = [
        "# Executed Experimental Results",
        "",
        "All metrics below were generated directly by running `scripts/run_experiments.py` against the 6 benchmark suites in `datasets/`.",
        "",
        "## Baseline Comparison",
        "",
        "| System | Avg Initial Q | Avg Final Q | Avg ΔQ | Initial TPR | Final TPR | Defect Fix Rate | Avg Runtime (ms) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for s in baselines["systems"]:
        summary_md_lines.append(
            f"| {s['system']} | {s['avg_initial_quality']:.4f} | {s['avg_final_quality']:.4f} | "
            f"{s['avg_quality_gain']:+.4f} | {s['avg_initial_test_pass_rate']*100:.1f}% | "
            f"{s['avg_final_test_pass_rate']*100:.1f}% | {s['defect_resolution_rate']*100:.1f}% | "
            f"{s['avg_runtime_ms']:.1f} |"
        )

    summary_md_lines.extend(
        [
            "",
            "## Ablation Study",
            "",
            "| Variant | Avg Initial Q | Avg Final Q | Avg ΔQ | Final TPR | Defect Fix Rate |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for v in ablation["variants"]:
        summary_md_lines.append(
            f"| {v['variant']} | {v['avg_initial_quality']:.4f} | {v['avg_final_quality']:.4f} | "
            f"{v['avg_quality_gain']:+.4f} | {v['avg_final_test_pass_rate']*100:.1f}% | "
            f"{v['defect_resolution_rate']*100:.1f}% |"
        )

    md_path = ROOT_DIR / "experiments" / "results" / "summary.md"
    md_path.write_text("\n".join(summary_md_lines) + "\n", encoding="utf-8")
    print(f"Wrote baseline results, ablation results, and {md_path}")
    print(json.dumps({"baselines": baselines["systems"], "ablation": ablation["variants"]}, indent=2))


if __name__ == "__main__":
    main()
