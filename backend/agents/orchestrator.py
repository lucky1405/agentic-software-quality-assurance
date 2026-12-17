"""Multi-agent QA orchestration coordinating analysis, RCA, testing, self-healing, and optimization."""

from __future__ import annotations

import time
import uuid
from typing import Any

from backend.agents.base import PipelineContext
from backend.agents.root_cause import RootCauseAnalyzerAgent
from backend.analysis.ingestion import RepositorySnapshot
from backend.analysis.static_analyzer import StaticCodeAnalyzer, StaticDefect
from backend.config import get_settings
from backend.database.db import DatabaseManager
from backend.evaluation.optimizer import QualityOptimizer
from backend.metrics.calculator import SoftwareMetricsCalculator
from backend.repair.patcher import SelfHealingRepairAgent
from backend.repair.validator import PatchValidator
from backend.testing.generator import AutomatedTestGenerator
from backend.testing.runner import IsolatedPytestRunner

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


class MultiAgentOrchestrator:
    """Executes the full 6-stage agentic software quality assurance pipeline."""

    def __init__(
        self,
        db: DatabaseManager | None = None,
        max_repair_iterations: int | None = None,
        quality_threshold: float | None = None,
        enable_rca: bool = True,
        enable_test_gen: bool = True,
        enable_repair: bool = True,
    ) -> None:
        settings = get_settings()
        self.db = db
        self.max_repair_iterations = (
            max_repair_iterations
            if max_repair_iterations is not None
            else settings.max_repair_iterations
        )
        self.quality_threshold = (
            quality_threshold if quality_threshold is not None else settings.quality_threshold
        )
        self.enable_rca = enable_rca
        self.enable_test_gen = enable_test_gen
        self.enable_repair = enable_repair

        self.analyzer = StaticCodeAnalyzer()
        self.metrics_calc = SoftwareMetricsCalculator()
        self.rca_agent = RootCauseAnalyzerAgent()
        self.test_gen = AutomatedTestGenerator()
        self.test_runner = IsolatedPytestRunner(timeout_seconds=settings.test_timeout_seconds)
        self.repair_agent = SelfHealingRepairAgent()
        self.validator = PatchValidator(
            analyzer=self.analyzer,
            metrics=self.metrics_calc,
            runner=self.test_runner,
        )
        self.optimizer = QualityOptimizer(quality_threshold=self.quality_threshold)

    def run_pipeline(
        self,
        snapshot: RepositorySnapshot,
        analysis_id: str | None = None,
        persist: bool = True,
    ) -> dict[str, Any]:
        """Run the complete agentic QA lifecycle on an ingested repository snapshot."""
        aid = analysis_id or f"qa_{uuid.uuid4().hex[:12]}"
        if persist and self.db is not None:
            self.db.create_analysis(
                analysis_id=aid,
                repo_name=snapshot.repo_name,
                source_type=snapshot.source_type,
                source_ref=snapshot.source_ref,
            )

        ctx = PipelineContext(
            analysis_id=aid,
            snapshot=snapshot,
            working_files={p: f.content for p, f in snapshot.source_files.items()},
        )
        existing_tests = {p: f.content for p, f in snapshot.test_files.items()}

        # Stage 1: Ingestion telemetry
        t0 = time.perf_counter()
        ctx.add_trace(
            agent_name="RepositoryIngestionAgent",
            step_order=1,
            status="completed",
            started_at=t0,
            input_summary=f"source={snapshot.source_type} ({snapshot.source_ref})",
            output_summary=(
                f"Ingested {len(ctx.working_files)} source files, "
                f"{len(existing_tests)} test files ({snapshot.total_loc} LOC)."
            ),
        )

        # Stage 2: Static Code Analysis
        t1 = time.perf_counter()
        initial_defects = self.analyzer.analyze_files(ctx.working_files)
        ctx.defects = list(initial_defects)
        ctx.add_trace(
            agent_name="StaticAnalysisAgent",
            step_order=2,
            status="completed",
            started_at=t1,
            input_summary=f"Analyzing {len(ctx.working_files)} Python source modules.",
            output_summary=f"Detected {len(initial_defects)} static defects across AST rules.",
        )

        # Stage 3: Automated Test Generation + Baseline Test Execution
        t2 = time.perf_counter()
        if self.enable_test_gen:
            ctx.generated_tests = self.test_gen.generate_tests(ctx.working_files, initial_defects)
        all_tests = {**existing_tests, **ctx.generated_tests}
        initial_test_res = self.test_runner.run(ctx.working_files, all_tests)
        ctx.initial_test_results = initial_test_res.to_dict()
        ctx.add_trace(
            agent_name="TestGenerationAgent",
            step_order=3,
            status="completed" if self.enable_test_gen else "skipped",
            started_at=t2,
            input_summary=f"Existing tests={len(existing_tests)}, Defects={len(initial_defects)}",
            output_summary=(
                f"Generated {len(ctx.generated_tests)} test files; baseline run: "
                f"{initial_test_res.passed}/{initial_test_res.total} passed "
                f"(TPR={initial_test_res.pass_rate:.2f})."
            ),
        )

        # Stage 4: Root Cause Analysis
        t3 = time.perf_counter()
        if self.enable_rca:
            ctx.root_causes = self.rca_agent.analyze(
                ctx.working_files,
                initial_defects,
                test_results=ctx.initial_test_results,
            )
        ctx.add_trace(
            agent_name="RootCauseAnalysisAgent",
            step_order=4,
            status="completed" if self.enable_rca else "skipped",
            started_at=t3,
            input_summary=f"Correlating {len(initial_defects)} defects with AST call graph and test tracebacks.",
            output_summary=f"Synthesized {len(ctx.root_causes)} root cause hypotheses.",
        )

        # Initial metrics baseline
        initial_per_file, initial_agg = self.metrics_calc.compute_repository_metrics(
            ctx.working_files,
            initial_defects,
            test_pass_rate=initial_test_res.pass_rate,
        )
        ctx.initial_metrics = {
            "aggregate": initial_agg.to_dict(),
            "per_file": [m.to_dict() for m in initial_per_file],
        }

        # Stage 5: Self-Healing Repair + Validation Loop
        t4 = time.perf_counter()
        trajectory = [initial_agg.composite_quality_score]
        current_agg = initial_agg
        current_test_res = initial_test_res
        current_defects = list(initial_defects)
        attempted_keys: set[tuple[str, int, str]] = set()

        if self.enable_repair and current_defects:
            for _iteration in range(self.max_repair_iterations):
                if current_agg.composite_quality_score >= self.quality_threshold and not current_defects:
                    break
                prioritized = sorted(
                    current_defects,
                    key=lambda d: (SEVERITY_ORDER.get(d.severity, 9), d.file_path, d.line_start),
                )
                made_progress = False
                for defect in prioritized:
                    key = (defect.file_path, defect.line_start, defect.rule_id)
                    if key in attempted_keys:
                        continue
                    attempted_keys.add(key)

                    root_cause = ctx.root_causes.get(defect.id)
                    patch = self.repair_agent.generate_patch(
                        file_path=defect.file_path,
                        source_code=ctx.working_files[defect.file_path],
                        defect=defect,
                        root_cause=root_cause,
                    )
                    if patch is None:
                        continue

                    outcome = self.validator.validate(
                        patch=patch,
                        current_sources=ctx.working_files,
                        test_files=all_tests,
                        before_quality=current_agg.composite_quality_score,
                        before_pass_rate=current_test_res.pass_rate,
                        before_defect_count=len(current_defects),
                    )
                    patch_record = {
                        "id": patch.id,
                        "defect_id": patch.defect_id,
                        "file_path": patch.file_path,
                        "rule_id": patch.rule_id,
                        "original_code": patch.original_code,
                        "patched_code": patch.patched_code,
                        "diff_text": patch.diff_text,
                        "rationale": patch.rationale,
                        "validation_status": outcome.status,
                        "test_results": outcome.test_results,
                        "quality_delta": outcome.quality_delta,
                    }
                    ctx.patches.append(patch_record)

                    if outcome.accepted:
                        ctx.working_files[patch.file_path] = patch.patched_code
                        current_defects = self.analyzer.analyze_files(ctx.working_files)
                        current_test_res = self.test_runner.run(ctx.working_files, all_tests)
                        _, current_agg = self.metrics_calc.compute_repository_metrics(
                            ctx.working_files,
                            current_defects,
                            test_pass_rate=current_test_res.pass_rate,
                        )
                        trajectory.append(current_agg.composite_quality_score)
                        made_progress = True
                        break
                if not made_progress:
                    break

        accepted_count = sum(1 for p in ctx.patches if p["validation_status"] == "accepted")
        ctx.add_trace(
            agent_name="SelfHealingRepairAgent",
            step_order=5,
            status="completed" if self.enable_repair else "skipped",
            started_at=t4,
            input_summary=f"Candidate defects={len(initial_defects)}, max_iterations={self.max_repair_iterations}",
            output_summary=f"Generated {len(ctx.patches)} patches; accepted {accepted_count} validated repairs.",
        )

        # Stage 6: Final Metrics & Mathematical Quality Optimization
        t5 = time.perf_counter()
        final_defects = self.analyzer.analyze_files(ctx.working_files)
        final_test_res = self.test_runner.run(ctx.working_files, all_tests)
        ctx.final_test_results = final_test_res.to_dict()
        final_per_file, final_agg = self.metrics_calc.compute_repository_metrics(
            ctx.working_files,
            final_defects,
            test_pass_rate=final_test_res.pass_rate,
        )
        ctx.final_metrics = {
            "aggregate": final_agg.to_dict(),
            "per_file": [m.to_dict() for m in final_per_file],
        }
        opt_summary = self.optimizer.evaluate_optimization(
            initial=initial_agg,
            final=final_agg,
            trajectory=trajectory,
            remaining_defect_rules=[d.rule_id for d in final_defects],
        )
        ctx.optimization_report = opt_summary.to_dict()
        ctx.add_trace(
            agent_name="QualityOptimizationAgent",
            step_order=6,
            status="completed",
            started_at=t5,
            input_summary=f"Initial Q={initial_agg.composite_quality_score:.4f}",
            output_summary=(
                f"Final Q={final_agg.composite_quality_score:.4f} "
                f"(delta={opt_summary.absolute_gain:+.4f}, threshold_met={opt_summary.threshold_satisfied})."
            ),
        )

        # Attach root cause onto defect payloads
        defect_records: list[dict[str, Any]] = []
        for d in initial_defects:
            d_dict = d.to_dict()
            d_dict["root_cause"] = ctx.root_causes.get(d.id, {})
            defect_records.append(d_dict)

        summary = {
            "analysis_id": aid,
            "repo_name": snapshot.repo_name,
            "initial_defect_count": len(initial_defects),
            "remaining_defect_count": len(final_defects),
            "patches_generated": len(ctx.patches),
            "patches_accepted": accepted_count,
            "initial_quality_score": round(initial_agg.composite_quality_score, 4),
            "final_quality_score": round(final_agg.composite_quality_score, 4),
            "initial_test_pass_rate": round(initial_test_res.pass_rate, 4),
            "final_test_pass_rate": round(final_test_res.pass_rate, 4),
            "optimization": ctx.optimization_report,
        }

        if persist and self.db is not None:
            self.db.save_defects(aid, defect_records)
            self.db.save_metrics_snapshots(
                aid,
                "initial",
                [m.to_dict() for m in initial_per_file] + [initial_agg.to_dict()],
            )
            self.db.save_metrics_snapshots(
                aid,
                "final",
                [m.to_dict() for m in final_per_file] + [final_agg.to_dict()],
            )
            self.db.save_patches(aid, ctx.patches)
            self.db.save_agent_traces(aid, [t.to_dict() for t in ctx.traces])
            self.db.complete_analysis(aid, "completed", summary)

        return {
            "analysis_id": aid,
            "repo_name": snapshot.repo_name,
            "source_type": snapshot.source_type,
            "source_ref": snapshot.source_ref,
            "status": "completed",
            "summary": summary,
            "defects": defect_records,
            "remaining_defects": [d.to_dict() for d in final_defects],
            "generated_tests": ctx.generated_tests,
            "initial_test_results": ctx.initial_test_results,
            "final_test_results": ctx.final_test_results,
            "initial_metrics": ctx.initial_metrics,
            "final_metrics": ctx.final_metrics,
            "patches": ctx.patches,
            "optimization": ctx.optimization_report,
            "traces": [t.to_dict() for t in ctx.traces],
            "repaired_files": ctx.working_files,
        }
