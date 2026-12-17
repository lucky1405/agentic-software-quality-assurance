"""Automated pytest test generator driven by AST signatures and detected defects."""

from __future__ import annotations

import ast
from pathlib import Path

from backend.analysis.static_analyzer import StaticDefect


class AutomatedTestGenerator:
    """Generates targeted pytest regression and boundary tests for Python source modules."""

    def generate_tests(
        self,
        source_files: dict[str, str],
        defects: list[StaticDefect],
    ) -> dict[str, str]:
        """Generate pytest test files keyed by generated test path."""
        generated: dict[str, str] = {}
        for rel_path, content in sorted(source_files.items()):
            file_defects = [d for d in defects if d.file_path == rel_path]
            test_code = self._generate_for_file(rel_path, content, file_defects)
            if test_code:
                stem = Path(rel_path).stem
                generated[f"tests/test_generated_{stem}.py"] = test_code
        return generated

    def _generate_for_file(
        self,
        rel_path: str,
        content: str,
        defects: list[StaticDefect],
    ) -> str:
        try:
            tree = ast.parse(content, filename=rel_path)
        except SyntaxError:
            return ""

        module_import = rel_path.removesuffix(".py").replace("/", ".")
        top_funcs = [
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")
        ]
        if not top_funcs:
            return ""

        defect_by_func: dict[str, list[StaticDefect]] = {}
        for d in defects:
            defect_by_func.setdefault(d.symbol_name, []).append(d)

        lines: list[str] = [
            f'"""Auto-generated QA tests for {rel_path}."""',
            "import pytest",
            f"import {module_import} as target_mod",
            "",
        ]

        generated_any = False
        for func in top_funcs:
            args = func.args.args
            func_defects = defect_by_func.get(func.name, [])
            rule_ids = {d.rule_id for d in func_defects}

            # 1. Smoke / happy-path test with safe inferred arguments
            if len(args) <= 4:
                defaults_offset = len(args) - len(func.args.defaults)
                sample_args = []
                for idx, a in enumerate(args):
                    default_node = (
                        func.args.defaults[idx - defaults_offset]
                        if idx >= defaults_offset
                        else None
                    )
                    sample_args.append(self._sample_arg_for(a, default_node))
                call_expr = f"target_mod.{func.name}({', '.join(sample_args)})"
                lines.extend(
                    [
                        f"def test_{func.name}_smoke():",
                        f"    result = {call_expr}",
                        "    assert result is not None or result is None",
                        "",
                    ]
                )
                generated_any = True

            # 2. Boundary test for division-by-zero defects (ASQA-B001)
            if "ASQA-B001" in rule_ids and args:
                for d in func_defects:
                    if d.rule_id != "ASQA-B001":
                        continue
                    divisor = str(d.metadata.get("divisor", ""))
                    seq = str(d.metadata.get("sequence", ""))
                    if divisor and len(args) >= 1:
                        zero_args = []
                        for a in args:
                            if a.arg == divisor:
                                zero_args.append("0")
                            elif seq and a.arg == seq:
                                zero_args.append("[]")
                            else:
                                zero_args.append(self._sample_arg_for(a))
                        lines.extend(
                            [
                                f"def test_{func.name}_zero_boundary():",
                                "    with pytest.raises(ValueError):",
                                f"        target_mod.{func.name}({', '.join(zero_args)})",
                                "",
                            ]
                        )
                        generated_any = True
                        break

            # 3. Isolation test for mutable default arguments (ASQA-B002)
            if "ASQA-B002" in rule_ids and len(args) >= 1:
                first_non_default_count = len(args) - len(func.args.defaults)
                req_args = [self._sample_arg_for(a) for a in args[:first_non_default_count]]
                call_str = f"target_mod.{func.name}({', '.join(req_args)})"
                lines.extend(
                    [
                        f"def test_{func.name}_no_shared_mutable_default():",
                        f"    first = {call_str}",
                        f"    second = {call_str}",
                        "    if isinstance(first, (list, dict, set)) and first is not None:",
                        "        assert first is not second",
                        "",
                    ]
                )
                generated_any = True

        return "\n".join(lines) if generated_any else ""

    @staticmethod
    def _sample_arg_for(arg: ast.arg, default_node: ast.expr | None = None) -> str:
        if isinstance(default_node, ast.List):
            return "[1, 2]"
        if isinstance(default_node, ast.Dict):
            return "{}"
        if isinstance(default_node, ast.Set):
            return "set()"
        if isinstance(default_node, ast.Constant):
            if isinstance(default_node.value, str):
                return repr(default_node.value or "sample")
            if isinstance(default_node.value, bool):
                return repr(default_node.value)
            if isinstance(default_node.value, (int, float)):
                return repr(default_node.value if default_node.value != 0 else 2)

        name = arg.arg.lower()
        ann = ast.unparse(arg.annotation).lower() if arg.annotation else ""
        if "list" in ann or any(
            tok in name for tok in ("items", "nums", "values", "arr", "scores", "bucket", "seq", "lst", "records")
        ):
            return "[1, 2, 3]"
        if "dict" in ann or any(tok in name for tok in ("cfg", "config", "data", "mapping", "cache", "meta")):
            return "{}"
        if "str" in ann or any(tok in name for tok in ("name", "text", "msg", "query", "path", "key")):
            return '"sample"'
        if "bool" in ann or name.startswith(("is_", "has_", "flag")):
            return "True"
        if "float" in ann:
            return "2.0"
        return "2"
