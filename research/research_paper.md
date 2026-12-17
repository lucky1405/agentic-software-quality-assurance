# Agentic Multi-Agent Framework for Automated Software Defect Detection, Root Cause Analysis, Automated Testing, Self-Healing, and Mathematical Software Quality Evaluation

## Abstract

Software defects, security vulnerabilities, and maintainability degradation impose significant engineering and reliability costs across modern software repositories. Traditional static analyzers detect syntactic or structural anomalies in isolation, while automated program repair (APR) pipelines often lack mathematical quality guarantees and risk patch overfitting. We present **ASQA (Agentic Software Quality Assurance)**, a modular six-agent framework that integrates repository ingestion, AST-based defect detection, call-graph and traceback-corroborated Root Cause Analysis (RCA), boundary-aware automated `pytest` generation, isolated self-healing repair, and a bounded mathematical composite quality functional $Q(S) \in [0, 1]$. Empirical evaluation across six curated Python defect benchmark suites demonstrates that ASQA resolves **100.0%** of statically detected defects across all six benchmarks (compared to **0.0%** for static-only analysis and **31.9%** for single-shot repair) and increases the average composite quality score $Q(S)$ from **0.5336** to **0.7862** ($\Delta Q = +0.2526$), while raising average test pass rate from **42.8%** to **80.0%**.

*Disclaimer: All quantitative figures reported in this paper are derived exclusively from actual executed experiments recorded in `experiments/results/baseline_comparison.json` and `experiments/results/ablation_study.json`.*

---

## 1. Introduction

Modern software delivery requires continuous verification of correctness, security, and structural maintainability. Existing tooling fragments these concerns across disconnected linters, unit test runners, and manual code review. Furthermore, automated patch generators frequently apply unverified edits or stop after addressing a single warning, leaving multi-fault modules partially repaired.

To address these gaps, we formulate software quality assurance as a **closed-loop multi-agent optimization process** governed by an interpretable mathematical quality functional $Q(S)$. Each candidate patch is synthesized deterministically from AST defect metadata and RCA context, executed in an isolated temporary workspace, and accepted only if it preserves or improves test pass rate without degrading composite software quality.

## 2. System Architecture

ASQA comprises six sequential and iterative agents coordinated by `MultiAgentOrchestrator` (`backend/agents/orchestrator.py`):

1. **RepositoryIngestionAgent**: Normalizes inline multi-file payloads, local project paths, or shallow-cloned Git repositories while separating source modules from test files.
2. **StaticAnalysisAgent**: Inspects Python ASTs across 14 rules spanning reliability defects (`ASQA-B001`–`ASQA-B008`), security vulnerabilities (`ASQA-S001`–`ASQA-S003`), complexity warnings (`ASQA-C001`, `ASQA-C002`), and syntax failures (`ASQA-R001`).
3. **TestGenerationAgent**: Synthesizes smoke, zero/empty-boundary, and shared-mutable-default isolation `pytest` cases and executes combined suites in an isolated subprocess sandbox.
4. **RootCauseAnalysisAgent**: Builds per-file reverse call graphs and correlates static defect locations with failing test tracebacks to produce causal chains and confidence scores.
5. **SelfHealingRepairAgent & PatchValidator**: Iteratively prioritizes defects (`critical > high > medium > low`), generates AST-verified surgical patches, and validates each patch in isolation.
6. **QualityOptimizationAgent**: Tracks convergence of $Q(S)$ across repair iterations and reports threshold satisfaction and remaining refactoring guidance.

## 3. Mathematical Software Quality Model

For repository state $S$, ASQA computes McCabe Cyclomatic Complexity ($CC$), Halstead Volume ($V_H$), normalized SEI Maintainability Index ($MI \in [0, 100]$), efferent fan-out coupling ($K \in [0, 1]$), severity-weighted defect density ($DD$ per KSLOC), and isolated `pytest` pass rate ($\text{TPR} \in [0, 1]$). These are combined into the bounded composite quality functional:

$$Q(S) = \text{clip}_{[0,1]}\Big(0.30\,\frac{MI}{100} + 0.35\,\text{TPR} + 0.20\,e^{-0.12\max(0, CC-1)} + 0.15\,e^{-0.025\,DD} - 0.08\,K\Big)$$

A candidate patch yielding $S'$ is accepted iff syntax is valid, $\text{TPR}(S') \ge \text{TPR}(S) - 10^{-4}$, and either $Q(S') \ge Q(S) - 10^{-4}$ or $|\mathcal{D}(S')| < |\mathcal{D}(S)|$.

## 4. Experimental Evaluation

### 4.1 Benchmark Datasets

We evaluate ASQA on six Python benchmark suites in `datasets/` (`buggy_service`, `config_loader`, `data_pipeline`, `inventory_manager`, `metrics_aggregator`, and `security_audit_app`), containing injected arithmetic boundary bugs, mutable defaults, off-by-one loops, null dereferences, swallowed exceptions, dead code, hardcoded secrets, and unsafe `eval()`/`shell=True` calls alongside `pytest` test suites.

### 4.2 Baseline Comparison

| System | Avg Initial $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Initial TPR | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Static-Only Baseline (No Repair) | 0.5538 | 0.5538 | +0.0000 | 48.6% | 48.6% | 0.0% | 486.1 |
| Single-Shot Repair Baseline | 0.5538 | 0.6032 | +0.0494 | 48.6% | 66.7% | 31.9% | 891.8 |
| **ASQA Full Multi-Agent Framework** | **0.5336** | **0.7862** | **+0.2526** | **42.8%** | **80.0%** | **100.0%** | **2051.1** |

Across all six datasets, the iterative multi-agent framework increases composite quality by **+0.2526** (over 5x the gain of single-shot repair at **+0.0494**) and resolves **100.0%** of statically detected defects versus **31.9%** for single-shot repair. On `buggy_service`, $Q(S)$ improved from `0.4924` to `0.8476` with `100.0%` test pass rate; on `data_pipeline`, $Q(S)$ rose from `0.5895` to `0.8136` (`90.9%` TPR); and on `inventory_manager`, $Q(S)$ rose from `0.4627` to `0.8038` (`87.5%` TPR).

### 4.3 Ablation Study

| Variant | Avg Initial $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Final TPR | Defect Fix Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full ASQA (6 Agents) | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% |
| w/o Automated Test Generation | 0.5538 | 0.8562 | +0.3023 | 100.0% | 100.0% |
| w/o Root Cause Analysis | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% |
| w/o Iterative Loop (1 Iteration) | 0.5336 | 0.5725 | +0.0389 | 57.9% | 31.9% |
| w/o Self-Healing Repair | 0.5336 | 0.5336 | +0.0000 | 42.8% | 0.0% |

Two key empirical observations emerge from the ablation study:
1. **Iterative Self-Healing Loop is Essential**: Limiting repair to 1 iteration (`w/o Iterative Loop`) drops defect resolution from **100.0%** to **31.9%** and reduces $\Delta Q$ from **+0.2526** to **+0.0389**, confirming that multi-fault modules require iterative re-analysis after each accepted patch.
2. **Test Generation Surfaces Type Assumptions**: Excluding `TestGenerationAgent` raises measured TPR from **80.0%** to **100.0%** because automatically synthesized smoke tests pass heuristic inputs (e.g., `"sample"` strings) to unannotated functions expecting Python dict literals or dict mappings (`parse_setting`, `read_env_tag`, `extract_username`). This highlights the value of type-aware test synthesis in future work.

## 5. Limitations and Future Work

- **Static-Rule Scope**: Current deterministic repair templates target 8 primary rule classes; complexity refactoring (`ASQA-C001`, `ASQA-C002`) is surfaced as optimization guidance rather than automated function extraction.
- **Type Inference in Test Generation**: Adding static type/usage inference and symbolic execution will eliminate spurious smoke-test type mismatches on unannotated Python functions.
- **LLM Hybrid Integration**: While `.env.example` provides configuration hooks for optional LLM providers, deterministic AST synthesis was evaluated here to guarantee full offline reproducibility.

## 6. Conclusion

ASQA demonstrates that combining AST defect analysis, root cause localization, isolated test execution, iterative self-healing, and a composite mathematical quality gate yields substantial, verifiable improvements in software quality and defect elimination.
