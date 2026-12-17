"""Pydantic request and response schemas for the ASQA REST API."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class AnalyzeInlineRequest(BaseModel):
    """Request payload for analyzing inline Python source and test files."""

    repo_name: str = Field(..., min_length=1, max_length=120)
    files: dict[str, str] = Field(..., min_length=1)
    max_repair_iterations: int | None = Field(default=None, ge=0, le=10)
    quality_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class AnalyzePathRequest(BaseModel):
    """Request payload for analyzing a local repository directory."""

    directory_path: str = Field(..., min_length=1)
    repo_name: str | None = None
    max_repair_iterations: int | None = Field(default=None, ge=0, le=10)
    quality_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class AnalyzeGitRequest(BaseModel):
    """Request payload for cloning and analyzing a remote Git repository."""

    git_url: str = Field(..., min_length=1)
    repo_name: str | None = None
    max_repair_iterations: int | None = Field(default=None, ge=0, le=10)
    quality_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str


class AnalysisListResponse(BaseModel):
    items: list[dict[str, Any]]
    total: int


class ExperimentListResponse(BaseModel):
    items: list[dict[str, Any]]
    saved_results: dict[str, Any]
