"""Mathematical software quality optimization and evaluation module."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from backend.metrics.calculator import FileQualityMetrics


@dataclass
class OptimizationSummary:
    """Quantifies before/after mathematical quality optimization across iterations."""

    initial_score: float
    final_score: float
    absolute_gain: float
    relative_gain_pct: float
    threshold: float
    threshold_satisfied: bool
    trajectory: list[float]
    dimension_deltas: dict[str, float]
    recommendations: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "initial_score": round(self.initial_score, 4),
            "final_score": round(self.final_score, 4),
            "absolute_gain": round(self.absolute_gain, 4),
            "relative_gain_pct": round(self.relative_gain_pct, 2),
            "threshold": round(self.threshold, 4),
            "threshold_satisfied": self.threshold_satisfied,
            "trajectory": [round(v, 4) for v in self.trajectory],
            "dimension_deltas": {k: round(v, 4) for k, v in self.dimension_deltas.items()},
            "recommendations": self.recommendations,
        }


class QualityOptimizer:
    """Evaluates convergence of Q(S) toward target quality threshold and recommends next refactors."""

    def __init__(self, quality_threshold: float = 0.75) -> None:
        self.quality_threshold = quality_threshold

    def evaluate_optimization(
        self,
        initial: FileQualityMetrics,
        final: FileQualityMetrics,
        trajectory: list[float],
        remaining_defect_rules: list[str],
    ) -> OptimizationSummary:
        abs_gain = final.composite_quality_score - initial.composite_quality_score
        rel_gain = (
            (abs_gain / initial.composite_quality_score) * 100.0
            if initial.composite_quality_score > 1e-6
            else (abs_gain * 100.0)
        )

        deltas = {
            "maintainability_index": final.maintainability_index - initial.maintainability_index,
            "cyclomatic_complexity": final.cyclomatic_complexity - initial.cyclomatic_complexity,
            "defect_density": final.defect_density - initial.defect_density,
            "test_pass_rate": final.test_pass_rate - initial.test_pass_rate,
            "coupling_score": final.coupling_score - initial.coupling_score,
        }

        recommendations: list[str] = []
        if final.composite_quality_score < self.quality_threshold:
            recommendations.append(
                f"Composite quality score ({final.composite_quality_score:.3f}) is below target "
                f"threshold ({self.quality_threshold:.3f})."
            )
        if final.cyclomatic_complexity > 8.0:
            recommendations.append(
                "Decompose high-complexity functions to lower average Cyclomatic Complexity below 8.0."
            )
        if final.test_pass_rate < 1.0:
            recommendations.append(
                "Resolve remaining failing tests to maximize Test Pass Rate (TPR = 1.0)."
            )
        if "ASQA-C001" in remaining_defect_rules or "ASQA-C002" in remaining_defect_rules:
            recommendations.append(
                "Refactor deeply nested blocks and complex functions into modular helpers."
            )
        if not recommendations:
            recommendations.append("Quality threshold satisfied with zero critical/high unresolved defects.")

        return OptimizationSummary(
            initial_score=initial.composite_quality_score,
            final_score=final.composite_quality_score,
            absolute_gain=abs_gain,
            relative_gain_pct=rel_gain,
            threshold=self.quality_threshold,
            threshold_satisfied=final.composite_quality_score >= self.quality_threshold,
            trajectory=trajectory,
            dimension_deltas=deltas,
            recommendations=recommendations,
        )
