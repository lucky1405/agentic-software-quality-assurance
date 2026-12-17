"""Self-healing code repair agent generating targeted surgical patches for detected defects."""

from __future__ import annotations

import ast
import difflib
import re
import uuid
from dataclasses import dataclass
from typing import Any

from backend.analysis.static_analyzer import StaticDefect


@dataclass
class CandidatePatch:
    """Represents a proposed source-code repair patch for a defect."""

    id: str
    defect_id: str
    file_path: str
    rule_id: str
    original_code: str
    patched_code: str
    diff_text: str
    rationale: str


class SelfHealingRepairAgent:
    """Generates surgical source code patches guided by AST defect metadata and RCA."""

    def generate_patch(
        self,
        file_path: str,
        source_code: str,
        defect: StaticDefect,
        root_cause: dict[str, Any] | None = None,
    ) -> CandidatePatch | None:
        """Attempt to synthesize a valid, minimal patch for one defect."""
        patched = self._apply_rule_repair(source_code, defect)
        if patched is None or patched == source_code:
            return None

        try:
            ast.parse(patched, filename=file_path)
        except SyntaxError:
            return None

        diff = "\n".join(
            difflib.unified_diff(
                source_code.splitlines(),
                patched.splitlines(),
                fromfile=f"a/{file_path}",
                tofile=f"b/{file_path}",
                lineterm="",
            )
        )
        rationale = (root_cause or {}).get(
            "remediation_strategy",
            f"Resolved {defect.rule_id} at line {defect.line_start}.",
        )
        return CandidatePatch(
            id=f"pat_{uuid.uuid4().hex[:10]}",
            defect_id=defect.id,
            file_path=file_path,
            rule_id=defect.rule_id,
            original_code=source_code,
            patched_code=patched,
            diff_text=diff,
            rationale=rationale,
        )

    def _apply_rule_repair(self, source_code: str, defect: StaticDefect) -> str | None:
        rule = defect.rule_id
        if rule == "ASQA-B001":
            return self._fix_division_by_zero(source_code, defect)
        if rule == "ASQA-B002":
            return self._fix_mutable_default(source_code, defect)
        if rule == "ASQA-B003":
            return self._fix_swallowed_exception(source_code, defect)
        if rule == "ASQA-B004":
            return self._fix_unreachable_code(source_code, defect)
        if rule == "ASQA-B005":
            return self._fix_null_dereference(source_code, defect)
        if rule == "ASQA-B006":
            return self._fix_off_by_one_range(source_code, defect)
        if rule == "ASQA-S001":
            return self._fix_unsafe_execution(source_code, defect)
        if rule == "ASQA-S002":
            return self._fix_hardcoded_secret(source_code, defect)
        return None

    @staticmethod
    def _line_indent(line: str) -> str:
        return line[: len(line) - len(line.lstrip(" \t"))]

    def _fix_division_by_zero(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        idx = defect.line_start - 1
        if not (0 <= idx < len(lines)):
            return None
        target_line = lines[idx]
        indent = self._line_indent(target_line)
        divisor = str(defect.metadata.get("divisor", "")).strip()
        if not divisor or divisor == "0":
            return None

        if divisor.startswith("len(") and divisor.endswith(")"):
            seq = divisor[4:-1].strip()
            guard = f'{indent}if len({seq}) == 0:'
            raise_stmt = f'{indent}    raise ValueError("Cannot divide by empty sequence {seq}.")'
        else:
            guard = f'{indent}if {divisor} == 0:'
            raise_stmt = f'{indent}    raise ValueError("Divisor {divisor} must not be zero.")'

        new_lines = lines[:idx] + [guard, raise_stmt] + lines[idx:]
        return "\n".join(new_lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_mutable_default(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        func_name = defect.metadata.get("function") or defect.symbol_name
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            return None

        target_func: ast.FunctionDef | None = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == func_name:
                target_func = node
                break
        if target_func is None:
            return None

        defaults = list(target_func.args.defaults)
        offset = len(target_func.args.args) - len(defaults)
        replacements: list[tuple[str, str]] = []
        for idx, default in enumerate(defaults):
            if isinstance(default, ast.List):
                arg_name = target_func.args.args[offset + idx].arg
                replacements.append((arg_name, "[]"))
            elif isinstance(default, ast.Dict):
                arg_name = target_func.args.args[offset + idx].arg
                replacements.append((arg_name, "{}"))
            elif isinstance(default, ast.Set):
                arg_name = target_func.args.args[offset + idx].arg
                replacements.append((arg_name, "set()"))

        if not replacements:
            return None

        def_idx = target_func.lineno - 1
        sig_line = lines[def_idx]
        updated_sig = sig_line
        for arg_name, literal in replacements:
            pattern = re.compile(rf"(\b{re.escape(arg_name)}\b(?:\s*:\s*[^=]+)?\s*=\s*){re.escape(literal)}")
            updated_sig = pattern.sub(r"\1None", updated_sig)

        if updated_sig == sig_line:
            return None
        lines[def_idx] = updated_sig

        # Insert initialization at first body statement
        first_stmt = target_func.body[0]
        insert_idx = first_stmt.lineno - 1
        if isinstance(first_stmt, ast.Expr) and isinstance(first_stmt.value, ast.Constant) and isinstance(first_stmt.value.value, str):
            insert_idx = (first_stmt.end_lineno or first_stmt.lineno)
        body_indent = self._line_indent(lines[min(insert_idx, len(lines) - 1)])
        if not body_indent:
            body_indent = self._line_indent(sig_line) + "    "

        init_lines: list[str] = []
        for arg_name, literal in replacements:
            init_lines.append(f"{body_indent}if {arg_name} is None:")
            init_lines.append(f"{body_indent}    {arg_name} = {literal}")

        new_lines = lines[:insert_idx] + init_lines + lines[insert_idx:]
        return "\n".join(new_lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_swallowed_exception(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        idx = defect.line_start - 1
        if not (0 <= idx < len(lines)):
            return None
        line = lines[idx]
        indent = self._line_indent(line)
        stripped = line.strip()
        if stripped.startswith("except:"):
            lines[idx] = f"{indent}except Exception as exc:"
        elif stripped.startswith("except ") and " as " not in stripped and stripped.endswith(":"):
            exc_type = stripped[len("except ") : -1].strip()
            lines[idx] = f"{indent}except {exc_type} as exc:"
        else:
            return None

        if idx + 1 < len(lines) and lines[idx + 1].strip() == "pass":
            body_indent = self._line_indent(lines[idx + 1])
            lines[idx + 1] = f'{body_indent}raise RuntimeError(f"Handled exception: {{exc}}") from exc'
        return "\n".join(lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_unreachable_code(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        start = defect.line_start - 1
        end = defect.line_end
        if not (0 <= start < len(lines)):
            return None
        new_lines = lines[:start] + lines[end:]
        return "\n".join(new_lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_null_dereference(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        idx = defect.line_start - 1
        var_name = defect.metadata.get("variable")
        if not (0 <= idx < len(lines)) or not var_name:
            return None
        indent = self._line_indent(lines[idx])
        guard = [
            f"{indent}if {var_name} is None:",
            f'{indent}    raise ValueError("{var_name} must not be None.")',
        ]
        new_lines = lines[:idx] + guard + lines[idx:]
        return "\n".join(new_lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_off_by_one_range(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        idx = defect.line_start - 1
        seq = defect.metadata.get("sequence")
        if not (0 <= idx < len(lines)) or not seq:
            return None
        pattern = re.compile(rf"range\(\s*len\(\s*{re.escape(str(seq))}\s*\)\s*\+\s*1\s*\)")
        updated = pattern.sub(f"range(len({seq}))", lines[idx])
        if updated == lines[idx]:
            return None
        lines[idx] = updated
        return "\n".join(lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_unsafe_execution(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        idx = defect.line_start - 1
        if not (0 <= idx < len(lines)):
            return None
        call_name = defect.metadata.get("call", "")
        if call_name == "eval":
            lines[idx] = re.sub(r"\beval\(", "ast.literal_eval(", lines[idx])
            if "import ast" not in source_code:
                lines.insert(0, "import ast")
        elif call_name.startswith("subprocess."):
            lines[idx] = re.sub(r"shell\s*=\s*True", "shell=False", lines[idx])
        else:
            return None
        return "\n".join(lines) + ("\n" if source_code.endswith("\n") else "")

    def _fix_hardcoded_secret(self, source_code: str, defect: StaticDefect) -> str | None:
        lines = source_code.splitlines()
        idx = defect.line_start - 1
        var_name = str(defect.metadata.get("variable", ""))
        if not (0 <= idx < len(lines)) or not var_name:
            return None
        indent = self._line_indent(lines[idx])
        env_key = var_name.upper()
        lines[idx] = f'{indent}{var_name} = os.environ.get("{env_key}", "")'
        if "import os" not in source_code:
            lines.insert(0, "import os")
        return "\n".join(lines) + ("\n" if source_code.endswith("\n") else "")
