"""SQLite database persistence layer for analyses, defects, metrics, patches, and experiments."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


class DatabaseManager:
    """Thread-safe SQLite manager for ASQA artifacts and telemetry."""

    def __init__(self, db_path: str = "./asqa.db") -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    repo_name TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    summary_json TEXT NOT NULL DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS defects (
                    id TEXT PRIMARY KEY,
                    analysis_id TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    line_start INTEGER NOT NULL,
                    line_end INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    rule_id TEXT NOT NULL,
                    message TEXT NOT NULL,
                    code_snippet TEXT NOT NULL DEFAULT '',
                    root_cause_json TEXT NOT NULL DEFAULT '{}',
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS metrics_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    analysis_id TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    loc INTEGER NOT NULL,
                    sloc INTEGER NOT NULL,
                    cyclomatic_complexity REAL NOT NULL,
                    halstead_volume REAL NOT NULL,
                    maintainability_index REAL NOT NULL,
                    coupling_score REAL NOT NULL,
                    defect_density REAL NOT NULL,
                    test_pass_rate REAL NOT NULL,
                    composite_quality_score REAL NOT NULL,
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS patches (
                    id TEXT PRIMARY KEY,
                    analysis_id TEXT NOT NULL,
                    defect_id TEXT,
                    file_path TEXT NOT NULL,
                    original_code TEXT NOT NULL,
                    patched_code TEXT NOT NULL,
                    diff_text TEXT NOT NULL,
                    validation_status TEXT NOT NULL,
                    test_results_json TEXT NOT NULL DEFAULT '{}',
                    quality_delta REAL NOT NULL DEFAULT 0.0,
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS agent_traces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    analysis_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    step_order INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    duration_ms REAL NOT NULL,
                    input_summary TEXT NOT NULL,
                    output_summary TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS experiments (
                    id TEXT PRIMARY KEY,
                    experiment_name TEXT NOT NULL,
                    experiment_type TEXT NOT NULL,
                    dataset_name TEXT NOT NULL,
                    config_json TEXT NOT NULL DEFAULT '{}',
                    results_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                """
            )

    def create_analysis(
        self,
        analysis_id: str,
        repo_name: str,
        source_type: str,
        source_ref: str,
        status: str = "running",
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO analyses (id, repo_name, source_type, source_ref, status, created_at, summary_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (analysis_id, repo_name, source_type, source_ref, status, utc_now_iso(), "{}"),
            )

    def complete_analysis(self, analysis_id: str, status: str, summary: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE analyses
                SET status = ?, completed_at = ?, summary_json = ?
                WHERE id = ?
                """,
                (status, utc_now_iso(), json.dumps(summary), analysis_id),
            )

    def save_defects(self, analysis_id: str, defects: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO defects (
                    id, analysis_id, file_path, line_start, line_end,
                    category, severity, rule_id, message, code_snippet, root_cause_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        d["id"],
                        analysis_id,
                        d["file_path"],
                        int(d["line_start"]),
                        int(d["line_end"]),
                        d["category"],
                        d["severity"],
                        d["rule_id"],
                        d["message"],
                        d.get("code_snippet", ""),
                        json.dumps(d.get("root_cause", {})),
                    )
                    for d in defects
                ],
            )

    def save_metrics_snapshots(
        self, analysis_id: str, phase: str, snapshots: list[dict[str, Any]]
    ) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO metrics_snapshots (
                    analysis_id, phase, file_path, loc, sloc, cyclomatic_complexity,
                    halstead_volume, maintainability_index, coupling_score,
                    defect_density, test_pass_rate, composite_quality_score
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        analysis_id,
                        phase,
                        s["file_path"],
                        int(s["loc"]),
                        int(s["sloc"]),
                        float(s["cyclomatic_complexity"]),
                        float(s["halstead_volume"]),
                        float(s["maintainability_index"]),
                        float(s["coupling_score"]),
                        float(s["defect_density"]),
                        float(s["test_pass_rate"]),
                        float(s["composite_quality_score"]),
                    )
                    for s in snapshots
                ],
            )

    def save_patches(self, analysis_id: str, patches: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO patches (
                    id, analysis_id, defect_id, file_path, original_code,
                    patched_code, diff_text, validation_status, test_results_json, quality_delta
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        p["id"],
                        analysis_id,
                        p.get("defect_id"),
                        p["file_path"],
                        p["original_code"],
                        p["patched_code"],
                        p["diff_text"],
                        p["validation_status"],
                        json.dumps(p.get("test_results", {})),
                        float(p.get("quality_delta", 0.0)),
                    )
                    for p in patches
                ],
            )

    def save_agent_traces(self, analysis_id: str, traces: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO agent_traces (
                    analysis_id, agent_name, step_order, status, duration_ms,
                    input_summary, output_summary, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        analysis_id,
                        t["agent_name"],
                        int(t["step_order"]),
                        t["status"],
                        float(t["duration_ms"]),
                        t["input_summary"],
                        t["output_summary"],
                        t.get("created_at", utc_now_iso()),
                    )
                    for t in traces
                ],
            )

    def save_experiment(
        self,
        experiment_id: str,
        experiment_name: str,
        experiment_type: str,
        dataset_name: str,
        config: dict[str, Any],
        results: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO experiments (
                    id, experiment_name, experiment_type, dataset_name,
                    config_json, results_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    experiment_id,
                    experiment_name,
                    experiment_type,
                    dataset_name,
                    json.dumps(config),
                    json.dumps(results),
                    utc_now_iso(),
                ),
            )

    def list_analyses(self, limit: int = 25) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM analyses ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "repo_name": r["repo_name"],
                "source_type": r["source_type"],
                "source_ref": r["source_ref"],
                "status": r["status"],
                "created_at": r["created_at"],
                "completed_at": r["completed_at"],
                "summary": json.loads(r["summary_json"]),
            }
            for r in rows
        ]

    def get_analysis(self, analysis_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            if row is None:
                return None
            defects = conn.execute(
                "SELECT * FROM defects WHERE analysis_id = ? ORDER BY file_path, line_start",
                (analysis_id,),
            ).fetchall()
            metrics = conn.execute(
                "SELECT * FROM metrics_snapshots WHERE analysis_id = ? ORDER BY id",
                (analysis_id,),
            ).fetchall()
            patches = conn.execute(
                "SELECT * FROM patches WHERE analysis_id = ? ORDER BY id",
                (analysis_id,),
            ).fetchall()
            traces = conn.execute(
                "SELECT * FROM agent_traces WHERE analysis_id = ? ORDER BY step_order",
                (analysis_id,),
            ).fetchall()

        return {
            "id": row["id"],
            "repo_name": row["repo_name"],
            "source_type": row["source_type"],
            "source_ref": row["source_ref"],
            "status": row["status"],
            "created_at": row["created_at"],
            "completed_at": row["completed_at"],
            "summary": json.loads(row["summary_json"]),
            "defects": [
                {
                    "id": d["id"],
                    "file_path": d["file_path"],
                    "line_start": d["line_start"],
                    "line_end": d["line_end"],
                    "category": d["category"],
                    "severity": d["severity"],
                    "rule_id": d["rule_id"],
                    "message": d["message"],
                    "code_snippet": d["code_snippet"],
                    "root_cause": json.loads(d["root_cause_json"]),
                }
                for d in defects
            ],
            "metrics": [dict(m) for m in metrics],
            "patches": [
                {
                    "id": p["id"],
                    "defect_id": p["defect_id"],
                    "file_path": p["file_path"],
                    "original_code": p["original_code"],
                    "patched_code": p["patched_code"],
                    "diff_text": p["diff_text"],
                    "validation_status": p["validation_status"],
                    "test_results": json.loads(p["test_results_json"]),
                    "quality_delta": p["quality_delta"],
                }
                for p in patches
            ],
            "traces": [dict(t) for t in traces],
        }

    def list_experiments(self, limit: int = 25) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM experiments ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "experiment_name": r["experiment_name"],
                "experiment_type": r["experiment_type"],
                "dataset_name": r["dataset_name"],
                "config": json.loads(r["config_json"]),
                "results": json.loads(r["results_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
