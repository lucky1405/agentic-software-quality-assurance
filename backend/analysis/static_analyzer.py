"""AST-based static code quality and defect analyzer for Python repositories."""

from __future__ import annotations

import ast
import re
import uuid
from dataclasses import dataclass, field
from typing import Any

SECRET_VAR_PATTERN = re.compile(
    r"^(?:api_key|secret|secret_key|password|passwd|token|auth_token|private_key)$",
    re.IGNORECASE,
)
BUILTIN_SHADOW_NAMES = {"list", "dict", "set", "tuple", "str", "int", "float", "id", "sum", "len", "type"}


@dataclass
class StaticDefect:
    """Represents a statically detected defect, vulnerability, or code smell."""

    id: str
    file_path: str
    line_start: int
    line_end: int
    category: str
    severity: str
    rule_id: str
    message: str
    code_snippet: str = ""
    symbol_name: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "file_path": self.file_path,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "category": self.category,
            "severity": self.severity,
            "rule_id": self.rule_id,
            "message": self.message,
            "code_snippet": self.code_snippet,
            "symbol_name": self.symbol_name,
            "metadata": self.metadata,
        }


class StaticCodeAnalyzer:
    """Performs multi-rule AST inspection across Python source files."""

    def analyze_files(self, files: dict[str, str]) -> list[StaticDefect]:
        """Analyze a mapping of file paths to Python source text."""
        all_defects: list[StaticDefect] = []
        for file_path, content in sorted(files.items()):
            all_defects.extend(self.analyze_file(file_path, content))
        return all_defects

    def analyze_file(self, file_path: str, content: str) -> list[StaticDefect]:
        """Analyze a single Python file and return detected defects."""
        lines = content.splitlines()
        try:
            tree = ast.parse(content, filename=file_path)
        except SyntaxError as exc:
            line_no = exc.lineno or 1
            return [
                StaticDefect(
                    id=self._make_id(),
                    file_path=file_path,
                    line_start=line_no,
                    line_end=line_no,
                    category="reliability",
                    severity="critical",
                    rule_id="ASQA-R001",
                    message=f"SyntaxError: {exc.msg}",
                    code_snippet=self._snippet(lines, line_no),
                    metadata={"error_type": "SyntaxError"},
                )
            ]

        visitor = _FileASTVisitor(file_path=file_path, lines=lines)
        visitor.visit(tree)
        return visitor.defects

    @staticmethod
    def _make_id() -> str:
        return f"def_{uuid.uuid4().hex[:10]}"

    @staticmethod
    def _snippet(lines: list[str], line_no: int) -> str:
        if 1 <= line_no <= len(lines):
            return lines[line_no - 1].strip()
        return ""


class _FileASTVisitor(ast.NodeVisitor):
    """AST visitor implementing defect, security, and complexity checks."""

    def __init__(self, file_path: str, lines: list[str]) -> None:
        self.file_path = file_path
        self.lines = lines
        self.defects: list[StaticDefect] = []
        self._current_func: str = "<module>"
        self._guarded_nonzero_vars: set[str] = set()
        self._guarded_nonnull_vars: set[str] = set()
        self._nullable_vars: set[str] = set()
        self._nesting_depth: int = 0

    def _add(
        self,
        node: ast.AST,
        category: str,
        severity: str,
        rule_id: str,
        message: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        line_start = getattr(node, "lineno", 1)
        line_end = getattr(node, "end_lineno", line_start)
        snippet = self.lines[line_start - 1].strip() if 1 <= line_start <= len(self.lines) else ""
        self.defects.append(
            StaticDefect(
                id=f"def_{uuid.uuid4().hex[:10]}",
                file_path=self.file_path,
                line_start=line_start,
                line_end=line_end,
                category=category,
                severity=severity,
                rule_id=rule_id,
                message=message,
                code_snippet=snippet,
                symbol_name=self._current_func,
                metadata=metadata or {},
            )
        )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        prev_func = self._current_func
        prev_nonzero = self._guarded_nonzero_vars.copy()
        prev_nonnull = self._guarded_nonnull_vars.copy()
        prev_nullable = self._nullable_vars.copy()

        self._current_func = node.name
        self._guarded_nonzero_vars = set()
        self._guarded_nonnull_vars = set()
        self._nullable_vars = set()

        # Check mutable default arguments (ASQA-B002)
        all_defaults = list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]
        for default in all_defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self._add(
                    default,
                    category="bug",
                    severity="high",
                    rule_id="ASQA-B002",
                    message=f"Mutable default argument in function '{node.name}'.",
                    metadata={"function": node.name, "default_type": type(default).__name__},
                )

        # Check builtin shadowing in parameters (ASQA-B008)
        for arg in node.args.args + node.args.kwonlyargs:
            if arg.arg in BUILTIN_SHADOW_NAMES:
                self._add(
                    arg,
                    category="maintainability",
                    severity="low",
                    rule_id="ASQA-B008",
                    message=f"Parameter '{arg.arg}' shadows Python built-in in '{node.name}'.",
                    metadata={"symbol": arg.arg},
                )

        # Check function cyclomatic complexity (ASQA-C001)
        cc = _compute_ast_cyclomatic_complexity(node)
        if cc > 10:
            self._add(
                node,
                category="complexity",
                severity="medium",
                rule_id="ASQA-C001",
                message=f"Function '{node.name}' has high cyclomatic complexity ({cc} > 10).",
                metadata={"function": node.name, "cyclomatic_complexity": cc},
            )

        # Check unreachable code inside function body (ASQA-B004)
        self._check_unreachable_statements(node.body)

        self.generic_visit(node)

        self._current_func = prev_func
        self._guarded_nonzero_vars = prev_nonzero
        self._guarded_nonnull_vars = prev_nonnull
        self._nullable_vars = prev_nullable

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def visit_If(self, node: ast.If) -> None:
        self._nesting_depth += 1
        if self._nesting_depth >= 4:
            self._add(
                node,
                category="complexity",
                severity="medium",
                rule_id="ASQA-C002",
                message=f"Deeply nested control flow (depth {self._nesting_depth}) in '{self._current_func}'.",
                metadata={"depth": self._nesting_depth},
            )

        # Track early-return / raising guards such as `if divisor == 0: raise ...` or `if not x: return ...`
        if self._body_terminates(node.body):
            zero_var = self._extract_zero_equality_var(node.test)
            if zero_var:
                self._guarded_nonzero_vars.add(zero_var)
            none_var = self._extract_none_equality_var(node.test)
            if none_var:
                self._guarded_nonnull_vars.add(none_var)

        self._check_unreachable_statements(node.body)
        self._check_unreachable_statements(node.orelse)

        # Also temporarily mark guarded inside `if x != 0:` or `if x is not None:`
        added_nonzero = self._extract_nonzero_guard_var(node.test)
        added_nonnull = self._extract_nonnull_guard_var(node.test)
        if added_nonzero:
            self._guarded_nonzero_vars.add(added_nonzero)
        if added_nonnull:
            self._guarded_nonnull_vars.add(added_nonnull)

        for child in node.body:
            self.visit(child)

        if added_nonzero:
            self._guarded_nonzero_vars.discard(added_nonzero)
        if added_nonnull:
            self._guarded_nonnull_vars.discard(added_nonnull)

        for child in node.orelse:
            self.visit(child)

        self._nesting_depth -= 1

    def visit_For(self, node: ast.For) -> None:
        self._nesting_depth += 1
        if self._nesting_depth >= 4:
            self._add(
                node,
                category="complexity",
                severity="medium",
                rule_id="ASQA-C002",
                message=f"Deeply nested loop (depth {self._nesting_depth}) in '{self._current_func}'.",
                metadata={"depth": self._nesting_depth},
            )

        # Off-by-one check: `for i in range(len(arr) + 1): ... arr[i]` (ASQA-B006)
        iter_info = self._detect_range_len_plus_one(node.iter)
        if iter_info and isinstance(node.target, ast.Name):
            index_var = node.target.id
            seq_var = iter_info
            for sub in ast.walk(node):
                if (
                    isinstance(sub, ast.Subscript)
                    and isinstance(sub.value, ast.Name)
                    and sub.value.id == seq_var
                    and isinstance(sub.slice, ast.Name)
                    and sub.slice.id == index_var
                ):
                    self._add(
                        node,
                        category="bug",
                        severity="high",
                        rule_id="ASQA-B006",
                        message=(
                            f"Potential off-by-one IndexError: iterating 'range(len({seq_var}) + 1)' "
                            f"and indexing '{seq_var}[{index_var}]'."
                        ),
                        metadata={"sequence": seq_var, "index_var": index_var},
                    )
                    break

        self._check_unreachable_statements(node.body)
        self.generic_visit(node)
        self._nesting_depth -= 1

    def visit_While(self, node: ast.While) -> None:
        self._nesting_depth += 1
        self._check_unreachable_statements(node.body)
        self.generic_visit(node)
        self._nesting_depth -= 1

    def visit_BinOp(self, node: ast.BinOp) -> None:
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if isinstance(node.right, ast.Constant) and node.right.value == 0:
                self._add(
                    node,
                    category="bug",
                    severity="critical",
                    rule_id="ASQA-B001",
                    message="Literal division by zero detected.",
                    metadata={"divisor": "0"},
                )
            elif isinstance(node.right, ast.Name):
                var_name = node.right.id
                if var_name not in self._guarded_nonzero_vars:
                    self._add(
                        node,
                        category="bug",
                        severity="high",
                        rule_id="ASQA-B001",
                        message=f"Unguarded division by '{var_name}' without explicit zero check.",
                        metadata={"divisor": var_name},
                    )
            elif isinstance(node.right, ast.Call) and isinstance(node.right.func, ast.Name):
                if node.right.func.id == "len":
                    arg_name = ast.unparse(node.right.args[0]) if node.right.args else "items"
                    if arg_name not in self._guarded_nonzero_vars:
                        self._add(
                            node,
                            category="bug",
                            severity="high",
                            rule_id="ASQA-B001",
                            message=f"Unguarded division by 'len({arg_name})' which may be zero on empty input.",
                            metadata={"divisor": f"len({arg_name})", "sequence": arg_name},
                        )
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        # Check hardcoded secrets (ASQA-S002) and nullable variable tracking (ASQA-B005)
        for target in node.targets:
            if isinstance(target, ast.Name):
                if (
                    SECRET_VAR_PATTERN.match(target.id)
                    and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                    and len(node.value.value) >= 4
                ):
                    self._add(
                        node,
                        category="security",
                        severity="critical",
                        rule_id="ASQA-S002",
                        message=f"Hardcoded secret literal assigned to '{target.id}'.",
                        metadata={"variable": target.id},
                    )
                if self._is_nullable_expr(node.value):
                    self._nullable_vars.add(target.id)
                elif target.id in self._nullable_vars:
                    self._nullable_vars.discard(target.id)

                # Detect open() outside `with` statement (ASQA-B007)
                if (
                    isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name)
                    and node.value.func.id == "open"
                ):
                    self._add(
                        node,
                        category="reliability",
                        severity="medium",
                        rule_id="ASQA-B007",
                        message="File opened with 'open()' without a 'with' context manager (resource leak risk).",
                        metadata={"variable": target.id},
                    )
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if (
            isinstance(node.value, ast.Name)
            and node.value.id in self._nullable_vars
            and node.value.id not in self._guarded_nonnull_vars
        ):
            self._add(
                node,
                category="bug",
                severity="high",
                rule_id="ASQA-B005",
                message=f"Potential None dereference: '{node.value.id}.{node.attr}' accessed without None check.",
                metadata={"variable": node.value.id, "attribute": node.attr},
            )
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        is_bare = node.type is None
        is_swallowed = len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
        if is_bare or is_swallowed:
            self._add(
                node,
                category="reliability",
                severity="medium",
                rule_id="ASQA-B003",
                message="Bare or silently swallowed exception handler hides failures.",
                metadata={"bare": is_bare, "swallowed": is_swallowed},
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func_name = self._get_call_name(node.func)
        if func_name in {"eval", "exec"}:
            self._add(
                node,
                category="security",
                severity="critical",
                rule_id="ASQA-S001",
                message=f"Unsafe dynamic code execution via '{func_name}()'.",
                metadata={"call": func_name},
            )
        elif func_name == "pickle.loads":
            self._add(
                node,
                category="security",
                severity="high",
                rule_id="ASQA-S001",
                message="Unsafe deserialization via 'pickle.loads()'.",
                metadata={"call": func_name},
            )
        elif func_name.startswith("subprocess.") and any(
            kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True
            for kw in node.keywords
        ):
            self._add(
                node,
                category="security",
                severity="high",
                rule_id="ASQA-S001",
                message=f"Command injection risk: '{func_name}(..., shell=True)'.",
                metadata={"call": func_name},
            )
        elif func_name.endswith(".execute") and node.args:
            arg0 = node.args[0]
            if isinstance(arg0, (ast.JoinedStr, ast.BinOp)):
                self._add(
                    node,
                    category="security",
                    severity="critical",
                    rule_id="ASQA-S003",
                    message="Potential SQL injection via dynamic string formatting in '.execute()'.",
                    metadata={"call": func_name},
                )
        self.generic_visit(node)

    def _check_unreachable_statements(self, stmts: list[ast.stmt]) -> None:
        terminated = False
        for stmt in stmts:
            if terminated:
                self._add(
                    stmt,
                    category="bug",
                    severity="medium",
                    rule_id="ASQA-B004",
                    message="Unreachable code detected after control-flow termination statement.",
                    metadata={"stmt_type": type(stmt).__name__},
                )
                break
            if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                terminated = True

    @staticmethod
    def _body_terminates(stmts: list[ast.stmt]) -> bool:
        return bool(stmts) and isinstance(stmts[-1], (ast.Return, ast.Raise))

    @staticmethod
    def _extract_zero_equality_var(test: ast.expr) -> str | None:
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and len(test.comparators) == 1:
            op = test.ops[0]
            left, right = test.left, test.comparators[0]
            if isinstance(op, (ast.Eq, ast.LtE)) and isinstance(right, ast.Constant) and right.value == 0:
                if isinstance(left, ast.Name):
                    return left.id
                if isinstance(left, ast.Call) and isinstance(left.func, ast.Name) and left.func.id == "len" and left.args:
                    return ast.unparse(left.args[0])
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not) and isinstance(test.operand, ast.Name):
            return test.operand.id
        return None

    @staticmethod
    def _extract_nonzero_guard_var(test: ast.expr) -> str | None:
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and len(test.comparators) == 1:
            op = test.ops[0]
            left, right = test.left, test.comparators[0]
            if isinstance(op, (ast.NotEq, ast.Gt)) and isinstance(right, ast.Constant) and right.value == 0:
                if isinstance(left, ast.Name):
                    return left.id
                if isinstance(left, ast.Call) and isinstance(left.func, ast.Name) and left.func.id == "len" and left.args:
                    return ast.unparse(left.args[0])
        if isinstance(test, ast.Name):
            return test.id
        return None

    @staticmethod
    def _extract_none_equality_var(test: ast.expr) -> str | None:
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and len(test.comparators) == 1:
            if isinstance(test.ops[0], ast.Is) and isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value is None:
                if isinstance(test.left, ast.Name):
                    return test.left.id
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not) and isinstance(test.operand, ast.Name):
            return test.operand.id
        return None

    @staticmethod
    def _extract_nonnull_guard_var(test: ast.expr) -> str | None:
        if isinstance(test, ast.Compare) and len(test.ops) == 1 and len(test.comparators) == 1:
            if isinstance(test.ops[0], ast.IsNot) and isinstance(test.comparators[0], ast.Constant) and test.comparators[0].value is None:
                if isinstance(test.left, ast.Name):
                    return test.left.id
        if isinstance(test, ast.Name):
            return test.id
        return None

    @staticmethod
    def _detect_range_len_plus_one(expr: ast.expr) -> str | None:
        if (
            isinstance(expr, ast.Call)
            and isinstance(expr.func, ast.Name)
            and expr.func.id == "range"
            and expr.args
        ):
            arg = expr.args[-1]
            if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Add):
                if (
                    isinstance(arg.left, ast.Call)
                    and isinstance(arg.left.func, ast.Name)
                    and arg.left.func.id == "len"
                    and arg.left.args
                    and isinstance(arg.left.args[0], ast.Name)
                    and isinstance(arg.right, ast.Constant)
                    and arg.right.value == 1
                ):
                    return arg.left.args[0].id
        return None

    @staticmethod
    def _is_nullable_expr(expr: ast.expr) -> bool:
        if isinstance(expr, ast.Constant) and expr.value is None:
            return True
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) and expr.func.attr == "get":
            return len(expr.args) < 2
        return False

    @staticmethod
    def _get_call_name(func: ast.expr) -> str:
        if isinstance(func, ast.Name):
            return func.id
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            return f"{func.value.id}.{func.attr}"
        return ""


def _compute_ast_cyclomatic_complexity(node: ast.AST) -> int:
    """Compute McCabe Cyclomatic Complexity for a function AST node."""
    complexity = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)
        elif isinstance(child, ast.comprehension):
            complexity += 1 + len(child.ifs)
    return complexity
