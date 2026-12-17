"""Patch validation engine verifying syntax, test regression safety, and quality gain."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.analysis.static_analyzer import StaticCodeAnalyzer
from backend.metrics.calculator import SoftwareMetricsCalculator
from backend.repair.patcher import CandidatePatch
from backend.testing.runner import IsolatedPytestRunner


@dataclass
class PatchValidationOutcome:
    """Result of validating a candidate patch against tests and quality metrics."""

    accepted: bool
    status: str
    quality_delta: float
    before_quality: float
    after_quality: float
    test_results: dict[str, Any]
    remaining_defects: int


class PatchValidator:
    """Validates candidate patches in isolation before committing to working repository state."""

    def __init__(
        self,
        analyzer: StaticCodeAnalyzer | None = None,
        metrics: SoftwareMetricsCalculator | None = None,
        runner: IsolatedPytestRunner | None = None,
    ) -> None:
        self.analyzer = analyzer or StaticCodeAnalyzer()
        self.metrics = metrics or SoftwareMetricsCalculator()
        self.runner = runner or IsolatedPytestRunner()

    def validate(
        self,
        patch: CandidatePatch,
        current_sources: dict[str, str],
        test_files: dict[str, str],
        before_quality: float,
        before_pass_rate: float,
        before_defect_count: int,
    ) -> PatchValidationOutcome:
        """Apply patch to a copy of sources and check tests + composite quality improvement."""
        candidate_sources = dict(current_sources)
        candidate_sources[patch.file_path] = patch.patched_code

        test_res = self.runner.run(candidate_sources, test_files)
        after_defects = self.analyzer.analyze_files(candidate_sources)
        _, after_agg = self.metrics.compute_repository_metrics(
            candidate_sources,
            after_defects,
            test_pass_rate=test_res.pass_rate,
        )

        quality_delta = after_agg.composite_quality_score - before_quality
        no_test_regression = test_res.pass_rate + 1e-6 >= before_pass_rate
        defect_reduced = len(after_defects) < before_defect_count

        accepted = no_test_regression and (quality_delta >= -1e-4 or defect_reduced)
        status = "accepted" if accepted else "rejected"

        return PatchValidationOutcome(
            accepted=accepted,
            status=status,
            quality_delta=round(quality_delta, 4),
            before_quality=round(before_quality, 4),
            after_quality=round(after_agg.composite_quality_score, 4),
            test_results=test_res.to_dict(),
            remaining_defects=len(after_defects),
        )
