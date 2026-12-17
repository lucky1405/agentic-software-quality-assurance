"""FastAPI REST endpoints for repository QA analysis, metrics, and experiments."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend import __version__
from backend.agents.orchestrator import MultiAgentOrchestrator
from backend.analysis.ingestion import RepositoryIngestor
from backend.api.schemas import (
    AnalysisListResponse,
    AnalyzeGitRequest,
    AnalyzeInlineRequest,
    AnalyzePathRequest,
    ExperimentListResponse,
    HealthResponse,
)
from backend.config import get_settings
from backend.database.db import DatabaseManager

router = APIRouter()

_db_instance: DatabaseManager | None = None


def get_db() -> DatabaseManager:
    global _db_instance
    if _db_instance is None:
        settings = get_settings()
        _db_instance = DatabaseManager(db_path=settings.database_path)
    return _db_instance


def reset_db_cache() -> None:
    """Reset cached DatabaseManager (used in tests)."""
    global _db_instance
    _db_instance = None


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=__version__,
    )


@router.post("/analyze/inline", tags=["analysis"])
def analyze_inline(
    payload: AnalyzeInlineRequest,
    db: DatabaseManager = Depends(get_db),
) -> dict[str, Any]:
    ingestor = RepositoryIngestor()
    try:
        snapshot = ingestor.ingest_inline(
            repo_name=payload.repo_name,
            files=payload.files,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    orchestrator = MultiAgentOrchestrator(
        db=db,
        max_repair_iterations=payload.max_repair_iterations,
        quality_threshold=payload.quality_threshold,
    )
    return orchestrator.run_pipeline(snapshot)


@router.post("/analyze/path", tags=["analysis"])
def analyze_local_path(
    payload: AnalyzePathRequest,
    db: DatabaseManager = Depends(get_db),
) -> dict[str, Any]:
    ingestor = RepositoryIngestor()
    try:
        snapshot = ingestor.ingest_directory(
            directory=payload.directory_path,
            repo_name=payload.repo_name,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    orchestrator = MultiAgentOrchestrator(
        db=db,
        max_repair_iterations=payload.max_repair_iterations,
        quality_threshold=payload.quality_threshold,
    )
    return orchestrator.run_pipeline(snapshot)


@router.post("/analyze/git", tags=["analysis"])
def analyze_git_repo(
    payload: AnalyzeGitRequest,
    db: DatabaseManager = Depends(get_db),
) -> dict[str, Any]:
    ingestor = RepositoryIngestor()
    try:
        snapshot = ingestor.ingest_git_url(
            git_url=payload.git_url,
            repo_name=payload.repo_name,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    orchestrator = MultiAgentOrchestrator(
        db=db,
        max_repair_iterations=payload.max_repair_iterations,
        quality_threshold=payload.quality_threshold,
    )
    return orchestrator.run_pipeline(snapshot)


@router.get("/analyses", response_model=AnalysisListResponse, tags=["analysis"])
def list_analyses(
    limit: int = 25,
    db: DatabaseManager = Depends(get_db),
) -> AnalysisListResponse:
    items = db.list_analyses(limit=limit)
    return AnalysisListResponse(items=items, total=len(items))


@router.get("/analyses/{analysis_id}", tags=["analysis"])
def get_analysis_detail(
    analysis_id: str,
    db: DatabaseManager = Depends(get_db),
) -> dict[str, Any]:
    record = db.get_analysis(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")
    return record


@router.get("/datasets", tags=["datasets"])
def list_datasets() -> dict[str, Any]:
    datasets_dir = Path(__file__).resolve().parents[2] / "datasets"
    if not datasets_dir.exists():
        return {"datasets": []}
    datasets: list[dict[str, Any]] = []
    for sub in sorted(datasets_dir.iterdir()):
        if sub.is_dir() and not sub.name.startswith("."):
            py_files = sorted(p.relative_to(sub).as_posix() for p in sub.rglob("*.py"))
            manifest_path = sub / "manifest.json"
            manifest = (
                json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest_path.exists()
                else {}
            )
            datasets.append(
                {
                    "name": sub.name,
                    "path": str(sub),
                    "file_count": len(py_files),
                    "files": py_files,
                    "manifest": manifest,
                }
            )
    return {"datasets": datasets}


@router.get("/experiments", response_model=ExperimentListResponse, tags=["experiments"])
def get_experiments(db: DatabaseManager = Depends(get_db)) -> ExperimentListResponse:
    items = db.list_experiments()
    results_dir = Path(__file__).resolve().parents[2] / "experiments" / "results"
    saved_results: dict[str, Any] = {}
    if results_dir.exists():
        for json_file in sorted(results_dir.glob("*.json")):
            saved_results[json_file.stem] = json.loads(json_file.read_text(encoding="utf-8"))
    return ExperimentListResponse(items=items, saved_results=saved_results)
