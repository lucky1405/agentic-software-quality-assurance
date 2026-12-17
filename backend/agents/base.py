"""Base abstractions and context models for the multi-agent QA pipeline."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from backend.analysis.ingestion import RepositorySnapshot
from backend.analysis.static_analyzer import StaticDefect
from backend.metrics.calculator import FileQualityMetrics


@dataclass
class AgentTrace:
    """Telemetry record for one agent execution step."""

    agent_name: str
    step_order: int
    status: str
    duration_ms: float
    input_summary: str
    output_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "step_order": self.step_order,
            "status": self.status,
            "duration_ms": round(self.duration_ms, 2),
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
        }


@dataclass
class PipelineContext:
    """Shared mutable state passed across agents during a QA run."""

    analysis_id: str
    snapshot: RepositorySnapshot
    working_files: dict[str, str] = field(default_factory=dict)
    defects: list[StaticDefect] = field(default_factory=list)
    root_causes: dict[str, dict[str, Any]] = field(default_factory=dict)
    generated_tests: dict[str, str] = field(default_factory=dict)
    initial_test_results: dict[str, Any] = field(default_factory=dict)
    final_test_results: dict[str, Any] = field(default_factory=dict)
    initial_metrics: dict[str, Any] = field(default_factory=dict)
    final_metrics: dict[str, Any] = field(default_factory=dict)
    patches: list[dict[str, Any]] = field(default_factory=list)
    optimization_report: dict[str, Any] = field(default_factory=dict)
    traces: list[AgentTrace] = field(default_factory=list)

    def add_trace(
        self,
        agent_name: str,
        step_order: int,
        status: str,
        started_at: float,
        input_summary: str,
        output_summary: str,
    ) -> None:
        duration_ms = (time.perf_counter() - started_at) * 1000.0
        self.traces.append(
            AgentTrace(
                agent_name=agent_name,
                step_order=step_order,
                status=status,
                duration_ms=duration_ms,
                input_summary=input_summary,
                output_summary=output_summary,
            )
        )


@dataclass
class MetricsBundle:
    """Convenience container for file-level and aggregate metrics."""

    per_file: list[FileQualityMetrics]
    aggregate: FileQualityMetrics
