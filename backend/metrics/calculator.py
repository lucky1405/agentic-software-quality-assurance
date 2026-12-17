"""Software quality metrics calculator: Cyclomatic Complexity, Halstead, Maintainability Index, Coupling, and Defect Density."""

from __future__ import annotations

import ast
import math
from dataclasses import dataclass
from typing import Any

from backend.analysis.static_analyzer import StaticDefect, _compute_ast_cyclomatic_complexity

SEVERITY_WEIGHTS: dict[str, float] = {
    "critical": 4.0,
    "high": 2.5,
    "medium": 1.5,
    "low": 0.5,
}


@dataclass
class FileQualityMetrics:
    """Quantitative quality metrics for a single Python file."""

    file_path: str
    loc: int
    sloc: int
    cyclomatic_complexity: float
    halstead_volume: float
    maintainability_index: float
    coupling_score: float
    defect_density: float
    test_pass_rate: float
    composite_quality_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "loc": self.loc,
            "sloc": self.sloc,
            "cyclomatic_complexity": round(self.cyclomatic_complexity, 3),
            "halstead_volume": round(self.halstead_volume, 3),
            "maintainability_index": round(self.maintainability_index, 3),
            "coupling_score": round(self.coupling_score, 3),
            "defect_density": round(self.defect_density, 3),
            "test_pass_rate": round(self.test_pass_rate, 3),
            "composite_quality_score": round(self.composite_quality_score, 4),
        }


class SoftwareMetricsCalculator:
    """Computes AST-grounded software engineering metrics and composite quality scores."""

    def compute_file_metrics(
        self,
        file_path: str,
        content: str,
        defects: list[StaticDefect],
        test_pass_rate: float = 1.0,
    ) -> FileQualityMetrics:
        """Compute quality metrics for a single file."""
        lines = content.splitlines()
        loc = len(lines)
        sloc = sum(1 for line in lines if line.strip() and not line.strip().startswith("#"))
        sloc_safe = max(1, sloc)

        try:
            tree = ast.parse(content, filename=file_path)
        except SyntaxError:
            weighted_defects = sum(SEVERITY_WEIGHTS.get(d.severity, 1.0) for d in defects)
            defect_density = (weighted_defects / sloc_safe) * 1000.0
            return FileQualityMetrics(
                file_path=file_path,
                loc=loc,
                sloc=sloc,
                cyclomatic_complexity=1.0,
                halstead_volume=0.0,
                maintainability_index=0.0,
                coupling_score=0.0,
                defect_density=defect_density,
                test_pass_rate=0.0,
                composite_quality_score=0.0,
            )

        func_complexities = [
            _compute_ast_cyclomatic_complexity(node)
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        avg_cc = (
            sum(func_complexities) / len(func_complexities)
            if func_complexities
            else float(_compute_ast_cyclomatic_complexity(tree))
        )

        halstead_volume = self._compute_halstead_volume(tree)
        mi = self._compute_maintainability_index(halstead_volume, avg_cc, sloc_safe)
        coupling = self._compute_coupling_score(tree)

        weighted_defects = sum(SEVERITY_WEIGHTS.get(d.severity, 1.0) for d in defects)
        defect_density = (weighted_defects / sloc_safe) * 1000.0

        composite = self.compute_composite_score(
            maintainability_index=mi,
            cyclomatic_complexity=avg_cc,
            defect_density=defect_density,
            coupling_score=coupling,
            test_pass_rate=test_pass_rate,
        )

        return FileQualityMetrics(
            file_path=file_path,
            loc=loc,
            sloc=sloc,
            cyclomatic_complexity=avg_cc,
            halstead_volume=halstead_volume,
            maintainability_index=mi,
            coupling_score=coupling,
            defect_density=defect_density,
            test_pass_rate=test_pass_rate,
            composite_quality_score=composite,
        )

    def compute_repository_metrics(
        self,
        files: dict[str, str],
        defects: list[StaticDefect],
        test_pass_rate: float = 1.0,
    ) -> tuple[list[FileQualityMetrics], FileQualityMetrics]:
        """Compute per-file metrics and an aggregated repository summary."""
        per_file: list[FileQualityMetrics] = []
        for path, content in sorted(files.items()):
            file_defects = [d for d in defects if d.file_path == path]
            per_file.append(
                self.compute_file_metrics(
                    file_path=path,
                    content=content,
                    defects=file_defects,
                    test_pass_rate=test_pass_rate,
                )
            )

        if not per_file:
            empty = FileQualityMetrics(
                file_path="__repository__",
                loc=0,
                sloc=0,
                cyclomatic_complexity=0.0,
                halstead_volume=0.0,
                maintainability_index=100.0,
                coupling_score=0.0,
                defect_density=0.0,
                test_pass_rate=test_pass_rate,
                composite_quality_score=1.0,
            )
            return [], empty

        total_loc = sum(m.loc for m in per_file)
        total_sloc = sum(m.sloc for m in per_file)
        sloc_weights = [max(1, m.sloc) for m in per_file]
        weight_sum = sum(sloc_weights)

        avg_cc = sum(m.cyclomatic_complexity * w for m, w in zip(per_file, sloc_weights)) / weight_sum
        total_halstead = sum(m.halstead_volume for m in per_file)
        avg_mi = sum(m.maintainability_index * w for m, w in zip(per_file, sloc_weights)) / weight_sum
        avg_coupling = sum(m.coupling_score for m in per_file) / len(per_file)

        weighted_defects = sum(SEVERITY_WEIGHTS.get(d.severity, 1.0) for d in defects)
        repo_dd = (weighted_defects / max(1, total_sloc)) * 1000.0
        repo_composite = self.compute_composite_score(
            maintainability_index=avg_mi,
            cyclomatic_complexity=avg_cc,
            defect_density=repo_dd,
            coupling_score=avg_coupling,
            test_pass_rate=test_pass_rate,
        )

        aggregate = FileQualityMetrics(
            file_path="__repository__",
            loc=total_loc,
            sloc=total_sloc,
            cyclomatic_complexity=avg_cc,
            halstead_volume=total_halstead,
            maintainability_index=avg_mi,
            coupling_score=avg_coupling,
            defect_density=repo_dd,
            test_pass_rate=test_pass_rate,
            composite_quality_score=repo_composite,
        )
        return per_file, aggregate

    @staticmethod
    def _compute_halstead_volume(tree: ast.AST) -> float:
        operators: list[str] = []
        operands: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)):
                operators.append(type(node).__name__)
            elif isinstance(node, (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Is, ast.IsNot, ast.In, ast.NotIn)):
                operators.append(type(node).__name__)
            elif isinstance(node, (ast.And, ast.Or, ast.Not, ast.USub, ast.UAdd)):
                operators.append(type(node).__name__)
            elif isinstance(node, (ast.If, ast.For, ast.While, ast.Return, ast.Assign, ast.AugAssign, ast.Raise, ast.Call)):
                operators.append(type(node).__name__)
            elif isinstance(node, ast.Name):
                operands.append(node.id)
            elif isinstance(node, ast.Constant):
                operands.append(repr(node.value))

        n1 = len(set(operators))
        n2 = len(set(operands))
        total_n1 = len(operators)
        total_n2 = len(operands)
        vocab = n1 + n2
        length = total_n1 + total_n2
        if vocab <= 1 or length == 0:
            return 0.0
        return length * math.log2(vocab)

    @staticmethod
    def _compute_maintainability_index(halstead_volume: float, cc: float, sloc: int) -> float:
        v_term = 5.2 * math.log(max(1.0, halstead_volume)) if halstead_volume > 0 else 0.0
        raw_mi = 171.0 - v_term - 0.23 * cc - 16.2 * math.log(max(1, sloc))
        normalized = max(0.0, min(100.0, (raw_mi / 171.0) * 100.0))
        return normalized

    @staticmethod
    def _compute_coupling_score(tree: ast.AST) -> float:
        """Estimate afferent/efferent fan-out coupling in [0, 1] from imports and external calls."""
        imports: set[str] = set()
        external_calls: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.add(node.module.split(".")[0])
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name):
                    external_calls.add(f"{node.func.value.id}.{node.func.attr}")
        fan_out = len(imports) + 0.5 * len(external_calls)
        return min(1.0, fan_out / 15.0)

    @staticmethod
    def compute_composite_score(
        maintainability_index: float,
        cyclomatic_complexity: float,
        defect_density: float,
        coupling_score: float,
        test_pass_rate: float,
    ) -> float:
        """Compute bounded composite software quality index Q in [0, 1].

        Q = w_m * M_norm + w_t * TPR + w_c * C_norm - w_d * D_pen - w_k * K_pen
        """
        m_norm = max(0.0, min(1.0, maintainability_index / 100.0))
        c_norm = math.exp(-0.12 * max(0.0, cyclomatic_complexity - 1.0))
        d_pen = 1.0 - math.exp(-0.025 * max(0.0, defect_density))
        k_pen = max(0.0, min(1.0, coupling_score))
        tpr = max(0.0, min(1.0, test_pass_rate))

        raw_q = 0.30 * m_norm + 0.35 * tpr + 0.20 * c_norm + 0.15 * (1.0 - d_pen) - 0.08 * k_pen
        return max(0.0, min(1.0, raw_q))
