"""Root Cause Analysis (RCA) agent correlating static defects, AST context, and test failures."""

from __future__ import annotations

import ast
from typing import Any

from backend.analysis.static_analyzer import StaticDefect

RULE_CAUSAL_TEMPLATES: dict[str, dict[str, str]] = {
    "ASQA-B001": {
        "fault_type": "ArithmeticBoundaryFault",
        "mechanism": "Unvalidated divisor reaches division operation, triggering ZeroDivisionError on zero or empty input.",
        "remediation": "Insert an explicit zero/empty guard before the division operation.",
    },
    "ASQA-B002": {
        "fault_type": "SharedMutableStateFault",
        "mechanism": "Default mutable container is evaluated once at function definition time and shared across invocations.",
        "remediation": "Replace mutable default with None and initialize a fresh container inside the function body.",
    },
    "ASQA-B003": {
        "fault_type": "ExceptionSuppressionFault",
        "mechanism": "Broad or bare exception handler silently discards runtime failures and masks downstream state corruption.",
        "remediation": "Catch specific exception types and log or re-raise with contextual diagnostics.",
    },
    "ASQA-B004": {
        "fault_type": "DeadControlFlowFault",
        "mechanism": "Statements placed after an unconditional return/raise/break can never execute.",
        "remediation": "Remove unreachable statements or restructure branching logic.",
    },
    "ASQA-B005": {
        "fault_type": "NullDereferenceFault",
        "mechanism": "Nullable variable from None initialization or dict.get() is dereferenced without a None check.",
        "remediation": "Add an explicit 'is None' guard before accessing attributes.",
    },
    "ASQA-B006": {
        "fault_type": "OffByOneIndexFault",
        "mechanism": "Loop upper bound extends to len(seq) + 1 while indexing seq[i], causing IndexError on final iteration.",
        "remediation": "Bound iteration strictly to range(len(seq)).",
    },
    "ASQA-B007": {
        "fault_type": "ResourceLeakFault",
        "mechanism": "File handle opened without a context manager may remain open if an exception occurs.",
        "remediation": "Wrap open() in a 'with' context manager.",
    },
    "ASQA-B008": {
        "fault_type": "IdentifierShadowingSmell",
        "mechanism": "Local parameter shadows a Python built-in identifier, risking subtle TypeError bugs.",
        "remediation": "Rename parameter to a descriptive non-shadowing identifier.",
    },
    "ASQA-S001": {
        "fault_type": "UnsafeExecutionVulnerability",
        "mechanism": "Dynamic code/shell/pickle evaluation executes untrusted payloads with host privileges.",
        "remediation": "Replace eval with ast.literal_eval, avoid pickle on untrusted data, and disable shell=True.",
    },
    "ASQA-S002": {
        "fault_type": "HardcodedCredentialVulnerability",
        "mechanism": "Static secret literal embedded in source code risks credential leakage via VCS.",
        "remediation": "Load credential from environment variables via os.environ.get().",
    },
    "ASQA-S003": {
        "fault_type": "SQLInjectionVulnerability",
        "mechanism": "Interpolated user variables inside SQL query strings allow arbitrary query manipulation.",
        "remediation": "Use parameterized SQL placeholders instead of string formatting.",
    },
    "ASQA-C001": {
        "fault_type": "HighCyclomaticComplexity",
        "mechanism": "Excessive branching paths inflate testing surface and fault proneness.",
        "remediation": "Decompose function into focused single-responsibility helpers.",
    },
    "ASQA-C002": {
        "fault_type": "DeepControlNesting",
        "mechanism": "Deeply nested conditionals/loops degrade readability and increase cognitive load.",
        "remediation": "Flatten branches with early-return guard clauses.",
    },
    "ASQA-R001": {
        "fault_type": "SyntaxFailure",
        "mechanism": "Invalid Python grammar prevents AST parsing and module import.",
        "remediation": "Fix syntax error at the reported line before downstream execution.",
    },
}


class RootCauseAnalyzerAgent:
    """Synthesizes causal hypotheses linking static defects to AST call context and test failures."""

    def analyze(
        self,
        files: dict[str, str],
        defects: list[StaticDefect],
        test_results: dict[str, Any] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Produce structured root cause records keyed by defect ID."""
        failing_tests = (test_results or {}).get("failing_tests", [])
        failure_text = "\n".join(
            f"{t.get('name', '')} {t.get('message', '')}" for t in failing_tests
        )

        call_graphs = {path: self._extract_call_graph(content) for path, content in files.items()}
        root_causes: dict[str, dict[str, Any]] = {}

        for defect in defects:
            template = RULE_CAUSAL_TEMPLATES.get(
                defect.rule_id,
                {
                    "fault_type": "GeneralSoftwareDefect",
                    "mechanism": defect.message,
                    "remediation": "Review and refactor the flagged statement.",
                },
            )
            callers = call_graphs.get(defect.file_path, {}).get(defect.symbol_name, [])
            corroborated = bool(
                defect.symbol_name
                and defect.symbol_name != "<module>"
                and defect.symbol_name in failure_text
            )
            confidence = 0.94 if corroborated else (0.86 if defect.severity in {"critical", "high"} else 0.74)

            root_causes[defect.id] = {
                "defect_id": defect.id,
                "fault_type": template["fault_type"],
                "affected_file": defect.file_path,
                "affected_symbol": defect.symbol_name or "<module>",
                "line_start": defect.line_start,
                "hypothesis": template["mechanism"],
                "causal_chain": [
                    f"1. Defect rule {defect.rule_id} triggered at {defect.file_path}:{defect.line_start} in '{defect.symbol_name}'.",
                    f"2. Mechanism: {template['mechanism']}",
                    (
                        f"3. Corroborated by failing test trace referencing '{defect.symbol_name}'."
                        if corroborated
                        else f"3. Static call-graph impact covers callers: {callers or ['entry-point / direct call']}."
                    ),
                ],
                "corroborated_by_tests": corroborated,
                "confidence": confidence,
                "remediation_strategy": template["remediation"],
            }

        return root_causes

    @staticmethod
    def _extract_call_graph(content: str) -> dict[str, list[str]]:
        """Build a reverse caller map {callee: [caller, ...]} for one file."""
        reverse_map: dict[str, list[str]] = {}
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return reverse_map

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                caller = node.name
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name):
                        callee = sub.func.id
                        if callee != caller:
                            reverse_map.setdefault(callee, [])
                            if caller not in reverse_map[callee]:
                                reverse_map[callee].append(caller)
        return reverse_map
