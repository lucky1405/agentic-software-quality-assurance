# System Architecture

## Overview

The **Agentic Software Quality Assurance (ASQA)** platform follows a modular, layered multi-agent architecture separating repository ingestion, AST static analysis, root cause synthesis, isolated test execution, surgical patch generation, and mathematical quality optimization.

## Component Layers

1. **Ingestion Layer (`backend/analysis/ingestion.py`)**
   - Normalizes inline multi-file payloads, local project directories, and shallow-cloned Git repositories into a `RepositorySnapshot`.
   - Separates production modules from `test_*.py` / `tests/` suites and filters virtual environments and build caches.

2. **Static Analysis & Metrics Layer (`backend/analysis/static_analyzer.py`, `backend/metrics/calculator.py`)**
   - Parses Python ASTs to detect 14 rule families covering arithmetic boundary faults (`ASQA-B001`), mutable default arguments (`ASQA-B002`), swallowed exceptions (`ASQA-B003`), dead control flow (`ASQA-B004`), null dereferences (`ASQA-B005`), off-by-one loops (`ASQA-B006`), resource leaks (`ASQA-B007`), shadowing (`ASQA-B008`), unsafe execution (`ASQA-S001`), hardcoded secrets (`ASQA-S002`), SQL injection (`ASQA-S003`), and complexity thresholds (`ASQA-C001`, `ASQA-C002`).
   - Computes Cyclomatic Complexity, Halstead Volume, Maintainability Index, Fan-out Coupling, Weighted Defect Density, and the composite quality score $Q(S) \in [0, 1]$.

3. **Multi-Agent Orchestration Layer (`backend/agents/`)**
   - `RepositoryIngestionAgent`: Normalizes input artifacts.
   - `StaticAnalysisAgent`: Scans ASTs for defects and computes baseline metrics.
   - `TestGenerationAgent`: Synthesizes smoke, boundary, and state-isolation `pytest` cases and runs all tests in an isolated temporary workspace.
   - `RootCauseAnalysisAgent`: Builds per-file reverse call graphs and correlates static defects with failing test tracebacks.
   - `SelfHealingRepairAgent` + `PatchValidator`: Generates AST-verified surgical patches and accepts only patches that satisfy syntax validity, zero test regression ($\Delta TPR \ge 0$), and non-negative quality gain ($\Delta Q \ge 0$) or defect reduction.
   - `QualityOptimizationAgent`: Tracks iterative convergence of $Q(S)$ toward the target threshold and emits actionable refactoring recommendations.

4. **Persistence & API Layer (`backend/database/db.py`, `backend/api/`)**
   - Persists analyses, defects, initial/final metric snapshots, diffs, agent execution traces, and experiment records in SQLite.
   - Exposes REST endpoints under `/api/v1` via FastAPI.

5. **Presentation Layer (`frontend/`)**
   - React + Vite single-page console providing interactive code/path submission, agent trace inspection, RCA and unified diff viewers, quality convergence SVG charts, and empirical experiment tables.
