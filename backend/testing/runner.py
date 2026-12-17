"""Isolated pytest execution engine for verifying repository and generated tests."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class TestExecutionResult:
    """Structured outcome of running pytest inside an isolated workspace."""

    passed: int = 0
    failed: int = 0
    errors: int = 0
    total: int = 0
    pass_rate: float = 0.0
    returncode: int = 0
    stdout: str = ""
    stderr: str = ""
    failing_tests: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "failed": self.failed,
            "errors": self.errors,
            "total": self.total,
            "pass_rate": round(self.pass_rate, 4),
            "returncode": self.returncode,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "failing_tests": self.failing_tests,
        }


class IsolatedPytestRunner:
    """Writes source + test files to a temporary directory and executes pytest."""

    def __init__(self, timeout_seconds: int = 15) -> None:
        self.timeout_seconds = timeout_seconds

    def run(
        self,
        source_files: dict[str, str],
        test_files: dict[str, str],
    ) -> TestExecutionResult:
        """Execute pytest over combined source and test files."""
        if not test_files:
            return TestExecutionResult(
                passed=0,
                failed=0,
                errors=0,
                total=0,
                pass_rate=1.0,
                returncode=0,
                stdout="No test files to execute.",
            )

        temp_dir = Path(tempfile.mkdtemp(prefix="asqa_pytest_"))
        try:
            all_files = {**source_files, **test_files}
            for rel_path, content in all_files.items():
                dest = temp_dir / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")

            # Ensure package directories are importable
            for rel_path in all_files:
                parent = Path(rel_path).parent
                while str(parent) not in ("", "."):
                    init_file = temp_dir / parent / "__init__.py"
                    if not init_file.exists():
                        init_file.write_text("", encoding="utf-8")
                    parent = parent.parent

            env = os.environ.copy()
            env["PYTHONPATH"] = str(temp_dir)

            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "--tb=short"],
                cwd=str(temp_dir),
                env=env,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
            return self._parse_pytest_output(proc.returncode, proc.stdout, proc.stderr)
        except subprocess.TimeoutExpired as exc:
            return TestExecutionResult(
                passed=0,
                failed=1,
                errors=0,
                total=1,
                pass_rate=0.0,
                returncode=-1,
                stdout=str(exc.stdout or ""),
                stderr=f"Pytest timed out after {self.timeout_seconds}s.",
                failing_tests=[{"name": "timeout", "message": "Test execution timed out."}],
            )
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    @staticmethod
    def _parse_pytest_output(returncode: int, stdout: str, stderr: str) -> TestExecutionResult:
        combined = f"{stdout}\n{stderr}"
        passed = _extract_count(combined, "passed")
        failed = _extract_count(combined, "failed")
        errors = _extract_count(combined, "error")

        total = passed + failed + errors
        if total == 0:
            pass_rate = 1.0 if returncode == 0 else 0.0
        else:
            pass_rate = passed / total

        failing_tests: list[dict[str, str]] = []
        for match in re.finditer(r"^FAILED\s+(\S+)(?:\s+-\s+(.*))?$", combined, re.MULTILINE):
            failing_tests.append(
                {
                    "name": match.group(1),
                    "message": (match.group(2) or "Test assertion or runtime failure").strip(),
                }
            )

        return TestExecutionResult(
            passed=passed,
            failed=failed,
            errors=errors,
            total=total,
            pass_rate=pass_rate,
            returncode=returncode,
            stdout=stdout.strip(),
            stderr=stderr.strip(),
            failing_tests=failing_tests,
        )


def _extract_count(text: str, label: str) -> int:
    match = re.search(rf"(\d+)\s+{label}s?\b", text)
    return int(match.group(1)) if match else 0
