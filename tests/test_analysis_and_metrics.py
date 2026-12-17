"""Unit tests for repository ingestion, AST static code analysis, and quality metrics."""

from __future__ import annotations

import pytest

from backend.analysis.ingestion import RepositoryIngestor
from backend.analysis.static_analyzer import StaticCodeAnalyzer
from backend.metrics.calculator import SoftwareMetricsCalculator


def test_ingest_inline_separates_source_and_tests():
    ingestor = RepositoryIngestor()
    snapshot = ingestor.ingest_inline(
        repo_name="demo-repo",
        files={
            "pkg/math_ops.py": "def add(a, b):\n    return a + b\n",
            "tests/test_math_ops.py": "def test_add():\n    assert True\n",
            "README.md": "# ignored",
        },
    )
    assert snapshot.repo_name == "demo-repo"
    assert list(snapshot.source_files.keys()) == ["pkg/math_ops.py"]
    assert list(snapshot.test_files.keys()) == ["tests/test_math_ops.py"]
    assert snapshot.total_loc == 4


def test_ingest_inline_rejects_empty_python_files():
    ingestor = RepositoryIngestor()
    with pytest.raises(ValueError):
        ingestor.ingest_inline(repo_name="empty", files={"README.md": "docs only"})


def test_static_analyzer_detects_multiple_defect_classes():
    code = """
def risky(divisor, items=[]):
    password = "super_secret_password"
    val = eval("1 + 2")
    for i in range(len(items) + 1):
        _ = items[i]
    return val / divisor
    x = 42
"""
    analyzer = StaticCodeAnalyzer()
    defects = analyzer.analyze_file("app/buggy.py", code)
    rule_ids = {d.rule_id for d in defects}

    assert "ASQA-B001" in rule_ids  # unguarded division
    assert "ASQA-B002" in rule_ids  # mutable default
    assert "ASQA-S002" in rule_ids  # hardcoded secret
    assert "ASQA-S001" in rule_ids  # eval()
    assert "ASQA-B006" in rule_ids  # range(len(items) + 1)
    assert "ASQA-B004" in rule_ids  # unreachable x = 42


def test_static_analyzer_respects_zero_guard():
    code = """
def safe_divide(a, b):
    if b == 0:
        raise ValueError("zero")
    return a / b
"""
    analyzer = StaticCodeAnalyzer()
    defects = analyzer.analyze_file("app/safe.py", code)
    assert not any(d.rule_id == "ASQA-B001" for d in defects)


def test_metrics_calculator_produces_bounded_quality_score():
    clean_code = '''
def factorial(n: int) -> int:
    """Compute factorial iteratively."""
    if n < 0:
        raise ValueError("negative")
    acc = 1
    for i in range(2, n + 1):
        acc *= i
    return acc
'''
    analyzer = StaticCodeAnalyzer()
    calc = SoftwareMetricsCalculator()
    defects = analyzer.analyze_file("math_utils.py", clean_code)
    metrics = calc.compute_file_metrics("math_utils.py", clean_code, defects, test_pass_rate=1.0)

    assert metrics.sloc > 0
    assert metrics.cyclomatic_complexity >= 3.0
    assert metrics.halstead_volume > 0.0
    assert 0.0 <= metrics.maintainability_index <= 100.0
    assert 0.0 <= metrics.composite_quality_score <= 1.0
    assert metrics.composite_quality_score > 0.70
