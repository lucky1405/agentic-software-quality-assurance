# Agentic Software Quality Assurance (`agentic-software-quality-assurance`)

> **An Agentic Multi-Agent Framework for Automated Software Defect Detection, Root Cause Analysis, Automated Testing, Self-Healing, and Mathematical Software Quality Evaluation.**

[![CI Pipeline](https://github.com/lucky1405/agentic-software-quality-assurance/actions/workflows/ci.yml/badge.svg)](https://github.com/lucky1405/agentic-software-quality-assurance/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## Research Abstract

Software defects, security vulnerabilities, and structural complexity impose significant maintenance and reliability costs across modern repositories. Traditional static analyzers report isolated syntactic warnings without runtime verification, whereas automated program repair (APR) pipelines often stop after single-shot edits or risk patch overfitting against weak test suites. **ASQA** models software quality assurance as a closed-loop, six-agent optimization process integrating AST defect detection, call-graph and traceback-corroborated Root Cause Analysis (RCA), boundary-aware automated `pytest` synthesis, isolated self-healing patch validation, and a bounded mathematical composite quality functional $Q(S) \in [0, 1]$. Across six curated Python benchmark suites (`datasets/`), ASQA resolves **100.0%** of statically detected defects (vs. **0.0%** static-only and **31.9%** single-shot repair) and increases average composite quality $Q(S)$ from **0.5336** to **0.7862** ($\Delta Q = +0.2526$), while raising average test pass rate from **42.8%** to **80.0%**.

> **Experimental Disclaimer:** All experimental numbers, benchmark tables, and ablation comparisons reported in this repository are based **exclusively on actual executed experiments** run via `scripts/run_experiments.py` and recorded verbatim in [experiments/results/summary.md](experiments/results/summary.md), [experiments/results/baseline_comparison.json](experiments/results/baseline_comparison.json), and [experiments/results/ablation_study.json](experiments/results/ablation_study.json).

---

## Problem Statement

1. **Fragmented QA Tooling**: Static linters, test runners, root-cause debuggers, and code repair scripts typically operate as disconnected tools with no shared feedback loop.
2. **Patch Overfitting & Regressions**: Unvalidated code edits may silence a static rule while breaking runtime invariants or degrading code maintainability.
3. **Lack of Quantitative Quality Gates**: Engineering teams lack a unified, reproducible mathematical objective to verify whether automated repairs genuinely improve overall software quality.

---

## Research Objectives

1. Design a modular multi-agent QA orchestration architecture spanning ingestion, static analysis, test generation, root cause analysis, self-healing repair, and optimization.
2. Formulate a deterministic, bounded mathematical software quality functional $Q(S) \in [0, 1]$ integrating Maintainability Index, Cyclomatic Complexity, Halstead Volume, Coupling, Defect Density, and Test Pass Rate.
3. Enforce isolated patch validation so candidate fixes are accepted only when syntax is valid, test pass rate does not regress, and composite quality improves or defect count strictly decreases.
4. Empirically benchmark the full framework against static-only and single-shot baselines as well as component-level ablations.

---

## Key Contributions

- **14-Rule AST Defect & Security Analyzer** (`backend/analysis/static_analyzer.py`) detecting arithmetic boundary faults (`ASQA-B001`), mutable defaults (`ASQA-B002`), swallowed exceptions (`ASQA-B003`), dead code (`ASQA-B004`), null dereferences (`ASQA-B005`), off-by-one loops (`ASQA-B006`), resource leaks (`ASQA-B007`), builtin shadowing (`ASQA-B008`), unsafe execution (`ASQA-S001`), hardcoded credentials (`ASQA-S002`), SQL injection (`ASQA-S003`), and complexity thresholds (`ASQA-C001`, `ASQA-C002`, `ASQA-R001`).
- **Automated Boundary & Isolation Test Synthesis** (`backend/testing/generator.py`) paired with isolated subprocess `pytest` execution (`backend/testing/runner.py`).
- **Call-Graph & Traceback-Corroborated RCA** (`backend/agents/root_cause.py`) synthesizing structured causal chains and confidence scores.
- **Closed-Loop Self-Healing & Mathematical Optimization** (`backend/repair/patcher.py`, `backend/repair/validator.py`, `backend/evaluation/optimizer.py`).
- **Interactive Full-Stack Engineering Console** (`backend/` FastAPI + SQLite, `frontend/` React + Vite).

---

## System Architecture

```mermaid
flowchart LR
    A[Repository Ingestion<br/>Inline / Local / Git] --> B[Static Analysis Agent<br/>14 AST Rules]
    B --> C[Test Generation Agent<br/>Smoke, Boundary & Isolation]
    C --> D[Isolated Pytest Runner]
    B --> E[Root Cause Analysis Agent<br/>Call Graph + Traceback Correlation]
    D --> E
    E --> F[Self-Healing Repair Agent<br/>AST Surgical Patching]
    F --> G[Patch Validator<br/>Isolated Pytest + Q Gate]
    G -->|Accepted: ΔTPR ≥ 0 & ΔQ ≥ 0| H{Q ≥ τ or No Defects?}
    G -->|Rejected| F
    H -->|Continue Loop| F
    H -->|Converged| I[Quality Optimization Agent & SQLite Persistence]
    I --> J[FastAPI REST API & React Dashboard]
```

---

## Technology Stack

- **Backend**: Python 3.13, FastAPI, Uvicorn, Pydantic v2, Pydantic-Settings, SQLite (`sqlite3`), NumPy
- **Static Analysis & Repair**: Python standard `ast`, `difflib`, `subprocess` isolated workspaces
- **Testing**: `pytest`, `pytest-asyncio`, `httpx` / FastAPI `TestClient`
- **Frontend**: React 18, Vite 5, Vitest, React Testing Library, JSDOM, SVG data visualization
- **DevOps & CI**: Docker, Docker Compose, GitHub Actions (`.github/workflows/ci.yml`)

---

## Multi-Agent Workflow

1. **RepositoryIngestionAgent**: Reads inline files, local directories, or Git clones and separates source modules from existing `pytest` suites.
2. **StaticAnalysisAgent**: Runs AST rules to identify defects and compute initial software metrics.
3. **TestGenerationAgent**: Synthesizes smoke, zero/empty-division, and mutable-default isolation tests and measures baseline Test Pass Rate (`TPR`).
4. **RootCauseAnalysisAgent**: Maps reverse call-graph callers and correlates failing test traces with flagged symbols.
5. **SelfHealingRepairAgent & PatchValidator**: Iteratively patches prioritized defects (`critical > high > medium > low`) and validates every patch in an isolated temporary workspace.
6. **QualityOptimizationAgent**: Evaluates convergence trajectory of $Q(S)$ relative to `QUALITY_THRESHOLD` and outputs refactoring guidance.

---

## Mathematical Formulation Overview

For a repository state $S$, ASQA computes the composite quality index $Q(S) \in [0, 1]$:

$$Q(S) = \text{clip}_{[0,1]}\Big(0.30\,\tilde{M}(S) + 0.35\,\text{TPR}(S) + 0.20\,\tilde{C}(S) + 0.15\,(1 - \tilde{D}(S)) - 0.08\,\bar{K}(S)\Big)$$

where:
- $\tilde{M}(S) = \overline{MI}(S)/100$: SLOC-weighted Maintainability Index
- $\text{TPR}(S) \in [0, 1]$: Isolated `pytest` pass rate
- $\tilde{C}(S) = \exp(-0.12 \cdot \max(0, \overline{CC}(S) - 1))$: Cyclomatic Complexity score
- $\tilde{D}(S) = 1 - \exp(-0.025 \cdot DD(S))$: Severity-weighted Defect Density penalty per KSLOC
- $\bar{K}(S) \in [0, 1]$: Mean module efferent fan-out coupling

Full mathematical derivations are documented in [research/mathematical_model.md](research/mathematical_model.md).

---

## Software Quality Metrics

| Metric | Module | Range / Unit | Role in $Q(S)$ |
| --- | --- | --- | --- |
| Physical & Source LOC (`LOC`, `SLOC`) | `backend/metrics/calculator.py` | Lines | Normalization & defect density denominator |
| McCabe Cyclomatic Complexity (`CC`) | `backend/metrics/calculator.py` | $\ge 1$ | Exponential complexity penalty ($\tilde{C}$) |
| Halstead Volume ($V_H$) | `backend/metrics/calculator.py` | Bits | Input to SEI Maintainability Index |
| Maintainability Index (`MI`) | `backend/metrics/calculator.py` | $0\text{--}100$ | Weighted structural health ($\tilde{M}$) |
| Fan-Out Coupling (`K`) | `backend/metrics/calculator.py` | $0\text{--}1$ | Dependency penalty ($\bar{K}$) |
| Weighted Defect Density (`DD`) | `backend/metrics/calculator.py` | Weighted / KSLOC | Defect penalty ($\tilde{D}$) |
| Test Pass Rate (`TPR`) | `backend/testing/runner.py` | $0.0\text{--}1.0$ | Primary behavioral correctness signal |

---

## Experimental Methodology & Executed Results

Experiments evaluate 6 Python benchmark suites in `datasets/` (`buggy_service`, `config_loader`, `data_pipeline`, `inventory_manager`, `metrics_aggregator`, `security_audit_app`).

### Baseline Comparison (Actual Executed Run)

| System | Avg Initial $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Initial TPR | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Static-Only Baseline (No Repair) | 0.5538 | 0.5538 | +0.0000 | 48.6% | 48.6% | 0.0% | 486.1 |
| Single-Shot Repair Baseline | 0.5538 | 0.6032 | +0.0494 | 48.6% | 66.7% | 31.9% | 891.8 |
| **ASQA Full Multi-Agent Framework** | **0.5336** | **0.7862** | **+0.2526** | **42.8%** | **80.0%** | **100.0%** | **2051.1** |

### Ablation Study (Actual Executed Run)

| Variant | Avg Initial $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Final TPR | Defect Fix Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full ASQA (6 Agents) | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% |
| w/o Automated Test Generation | 0.5538 | 0.8562 | +0.3023 | 100.0% | 100.0% |
| w/o Root Cause Analysis | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% |
| w/o Iterative Loop (1 Iteration) | 0.5336 | 0.5725 | +0.0389 | 57.9% | 31.9% |
| w/o Self-Healing Repair | 0.5336 | 0.5336 | +0.0000 | 42.8% | 0.0% |

---

## Installation Instructions

```bash
git clone https://github.com/lucky1405/agentic-software-quality-assurance.git
cd agentic-software-quality-assurance
cp .env.example .env
```

### Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

---

## Environment Variable Configuration

Copy `.env.example` to `.env` and adjust as needed (no external API keys are required for deterministic AST/heuristic execution):

| Variable | Default | Description |
| --- | --- | --- |
| `API_HOST` | `0.0.0.0` | FastAPI bind address |
| `API_PORT` | `8000` | FastAPI port |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |
| `DATABASE_PATH` | `./asqa.db` | SQLite database file path |
| `LLM_PROVIDER` | `heuristic` | Execution mode (`heuristic` runs fully offline) |
| `MAX_REPAIR_ITERATIONS` | `3` | Maximum iterative repair cycles |
| `QUALITY_THRESHOLD` | `0.75` | Target $Q(S)$ convergence threshold |
| `TEST_TIMEOUT_SECONDS` | `15` | Per-run `pytest` subprocess timeout |
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | Frontend API base URL |

---

## How to Run the Backend

```bash
source .venv/bin/activate
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

- Health check: `GET http://localhost:8000/api/v1/health`
- Interactive Swagger docs: `http://localhost:8000/docs`
- Backend test suite: `pytest -v`

---

## How to Run the Frontend

```bash
cd frontend
npm run dev
```

- Open `http://localhost:5173` to access the four console views:
  1. **QA Workspace**: Submit inline Python code or a local repository path and trigger the 6-agent pipeline.
  2. **Analysis & Self-Healing**: Inspect the 6-step agent trace table, AST defect cards with RCA hypotheses, unified patch diffs, and generated `pytest` suites.
  3. **Quality Metrics**: View before/after quality bars, iterative $Q(S)$ convergence chart, and metric deltas.
  4. **Experiments & History**: Inspect executed baseline/ablation tables and persisted SQLite analysis runs.
- Frontend test suite: `cd frontend && npm test`

---

## How to Execute Experiments

```bash
source .venv/bin/activate
python scripts/run_experiments.py
```

This runs both `experiments/baselines/run_baselines.py` and `experiments/ablation/run_ablation.py` across all datasets in `datasets/` and writes:
- `experiments/results/baseline_comparison.json`
- `experiments/results/ablation_study.json`
- `experiments/results/summary.md`

---

## Research Paper & Documentation

- **Full Research Paper**: [research/research_paper.md](research/research_paper.md)
- **Literature Review**: [research/literature_review.md](research/literature_review.md)
- **Mathematical Model**: [research/mathematical_model.md](research/mathematical_model.md)
- **Methodology & Experimental Design**: [research/methodology.md](research/methodology.md), [research/experimental_design.md](research/experimental_design.md)
- **Bibliography**: [research/references.bib](research/references.bib)
- **Architecture & Setup Docs**: [docs/architecture.md](docs/architecture.md), [docs/setup.md](docs/setup.md), [docs/methodology.md](docs/methodology.md)

---

## Future Improvements

- Type-aware symbolic argument inference in `AutomatedTestGenerator` to eliminate heuristic type mismatches on unannotated functions.
- Automated extract-function refactoring for complexity rules (`ASQA-C001`, `ASQA-C002`).
- Multi-language AST adapters (TypeScript/JavaScript and Go).
- Optional hybrid LLM patch synthesis gated behind the same isolated `PatchValidator` and $Q(S)$ acceptance constraint.

---

## References

1. McCabe, T. J. (1976). *A complexity measure*. IEEE Transactions on Software Engineering.
2. Halstead, M. H. (1977). *Elements of Software Science*. Elsevier.
3. Oman, P., & Hagemeister, J. (1992). *Metrics for assessing a software system's maintainability*. IEEE CSM.
4. Le Goues, C., et al. (2012). *GenProg: A generic method for automatic software repair*. IEEE TSE.
5. Wong, W. E., et al. (2016). *A survey on software fault localization*. IEEE TSE.
6. Fraser, G., & Arcuri, A. (2011). *EvoSuite: automatic test suite generation for object-oriented software*. ACM ESEC/FSE.
7. Hong, S., et al. (2023). *MetaGPT: Meta programming for a multi-agent collaborative framework*. arXiv:2308.00352.
8. Xia, C. S., et al. (2024). *Agentless: Demystifying LLM-based software engineering agents*. arXiv:2407.01489.
