# Closed-Loop Multi-Agent Software Quality Assurance: AST Defect Detection, Root Cause Analysis, Automated Testing, Self-Healing, and Mathematical Quality Evaluation

**Lucky**  
*Department of Computer Science and Engineering*  
*Repository: [agentic-software-quality-assurance](https://github.com/lucky1405/agentic-software-quality-assurance)*

---

## Abstract

Software defects, security vulnerabilities, and structural maintainability degradation impose persistent reliability costs across software repositories. Static analyzers identify syntactic anomalies without runtime verification, whereas single-shot automated program repair (APR) pipelines often stop after resolving a single fault or risk patch overfitting against incomplete test suites. We study **ASQA (Agentic Software Quality Assurance)**, a bounded, closed-loop six-agent controller that integrates repository ingestion, 14-rule Abstract Syntax Tree (AST) defect detection, call-graph and traceback-corroborated Root Cause Analysis (RCA), boundary-aware automated `pytest` synthesis, AST-verified surgical patching, and a mathematical composite quality gate $Q(S) \in [0, 1]$. We evaluate ASQA against a Static-Only baseline and a Single-Shot Repair baseline across $N = 6$ curated Python benchmark suites (`datasets/`, 208 total LOC across source and test suites), alongside a five-variant ablation study and an exact cost model of isolated subprocess test evaluations. On the frozen benchmark runs, ASQA resolved **100.0%** of statically detected defects across all six datasets (vs. **0.0%** for Static-Only and **31.9%** for Single-Shot Repair), raised average composite quality $Q(S)$ from **0.5336** to **0.7862** ($\Delta Q = +0.2526$, compared to $+0.0494$ for Single-Shot), and improved average test pass rate ($\text{TPR}$) from **42.8%** to **80.0%** (vs. **48.6%** and **66.7%**). In ablation analysis, restricting the loop to a single iteration (`max_repair_iterations = 1`) reduced defect resolution to **31.9%** and $\Delta Q$ to **$+0.0389$**, whereas disabling automated smoke-test synthesis raised observed $\text{TPR}$ from **80.0%** to **100.0%** ($Q = 0.8562$) because heuristic smoke inputs triggered type-mismatch failures on unannotated functions. ASQA incurs **4.22×** the runtime of static-only analysis ($2051.1\text{ ms}$ vs. $486.1\text{ ms}$ per repository) due to repeated isolated `pytest` validation passes. The study is limited to a small $N = 6$ Python benchmark set and deterministic AST repair rules.

*Index Terms*—Software Quality Assurance, Multi-Agent Systems, Automated Program Repair, Abstract Syntax Tree Analysis, Root Cause Analysis, Automated Test Generation, Software Quality Metrics.

> **Empirical Integrity Disclaimer:** Every numerical value, table entry, and qualitative trace in this paper is taken verbatim from actual executed runs of `scripts/run_experiments.py` archived in `experiments/results/baseline_comparison.json`, `experiments/results/ablation_study.json`, and `experiments/results/summary.md`.

---

## I. Introduction

Modern software repositories accumulate reliability faults, security vulnerabilities, and structural complexity faster than manual code review can intercept them [1], [2]. Standard static application security testing (SAST) tools and linters flag individual lines via pattern matching or AST rules, yet cannot verify whether a proposed fix resolves runtime failures or introduces regressions elsewhere in a module. Conversely, search-based and learning-based Automated Program Repair (APR) systems [4], [5] focus on passing an existing test suite, often terminating after a single patch or producing brittle edits that degrade code maintainability—a failure mode known as *patch overfitting*.

To bridge static analysis, dynamic verification, and quantitative engineering governance, we formulate software quality assurance as a **bounded iterative state-transition controller** rather than an open-ended pipeline. We do not claim a new LLM reasoning paradigm or universal program synthesis; instead, we integrate deterministic AST defect analysis, reverse call-graph RCA, boundary/isolation test synthesis, surgical patch generation, and a composite mathematical quality functional $Q(S)$ into a fully reproducible six-agent architecture evaluated against controlled baselines under identical dataset and subprocess conditions.

Specifically, our contributions are threefold:
1. **Closed-Loop Six-Agent QA Controller**: Couples repository ingestion, 14-rule AST static analysis, boundary-aware `pytest` synthesis, call-graph/traceback RCA, and iterative self-healing repair (`MultiAgentOrchestrator`) under strict isolated subprocess validation (`IsolatedPytestRunner`, `PatchValidator`).
2. **Mathematical Software Quality Gate & Cost Model**: Formalizes a bounded composite quality index $Q(S) \in [0, 1]$ combining Maintainability Index, Cyclomatic Complexity, Halstead Volume, Fan-out Coupling, Weighted Defect Density, and Test Pass Rate, together with exact AST/subprocess evaluation cost equations.
3. **Controlled Baseline & Five-Variant Ablation Evaluation**: Compares Static-Only, Single-Shot Repair, and Full ASQA across $N = 6$ multi-fault Python suites, diagnosing both the necessity of multi-iteration repair and the failure modes of heuristic smoke-test synthesis via non-cherry-picked qualitative case studies.

The remainder of this paper proceeds as follows: Section II positions ASQA relative to prior work; Section III presents the formal problem formulation, mathematical quality model, algorithm, and evaluation cost equations; Section IV details the experimental setup, threats to validity, and reproducibility artifacts; Section V reports baseline, per-dataset, ablation, and qualitative results; Section VI examines limitations; and Section VII concludes.

---

## II. Related Work

### A. Software Quality Metrics and Static Analysis
McCabe's Cyclomatic Complexity [1] and Halstead's software science measures [2] quantify control-flow branching and lexical operator/operand complexity, while Oman and Hagemeister's Maintainability Index (MI) [3] combines volume, complexity, and source lines of code into a single maintainability score. While widely adopted in IDE linters, standalone metric calculators neither localize runtime root causes nor synthesize verified fixes.

### B. Automated Test Generation and Fault Localization
Automated test generators such as EvoSuite [6] and property-based frameworks expose boundary failures without manual test authoring. Fault localization [7] maps failing test traces back to suspicious program locations. ASQA unifies both by inspecting AST parameter defaults, division denominators, and mutable defaults to generate targeted boundary and state-isolation `pytest` cases (`TestGenerationAgent`), then correlating failure traces with per-file reverse call graphs (`RootCauseAnalysisAgent`).

### C. Automated Program Repair and Multi-Agent Software Engineering
Classic APR systems such as GenProg [4] evolve candidate patches until a test suite passes. Recent multi-agent software engineering frameworks (e.g., MetaGPT [8], Agentless [9]) decompose coding workflows into specialized roles. ASQA requires zero external training or paid LLM APIs in its core deterministic mode, making every patch candidate auditable via AST diffing and enforcing a mathematical quality acceptance gate $\Delta Q$ alongside regression-free testing.

### Table I: Positioning of ASQA Relative to Prior QA and Repair Paradigms

| Approach | Defect Scope | Test Synthesis | Root Cause Modeling | Repair Loop | Quality Gate |
| --- | --- | --- | --- | --- | --- |
| Traditional SAST / Linters | Static rules only | None | Rule message only | None | Threshold alert |
| Search-Based APR (e.g., GenProg [4]) | Test-exposed bugs | None (uses existing) | Spectrum-based | Iterative search | Test pass only |
| Single-Shot Heuristic Repair | Single top defect | None | None | $T = 1$ pass | None / Ad-hoc |
| LLM Multi-Agent Pipelines [8], [9] | Prompt-driven | Optional LLM tests | Free-text reasoning | Prompt loop | LLM-as-judge |
| **ASQA (Ours)** | **14 AST rules (bugs, security, complexity)** | **AST boundary + isolation `pytest`** | **Reverse call graph + traceback** | **Bounded iterative ($t \le T$)** | **$\text{TPR}$ + composite $Q(S)$** |

---

## III. Method

### A. Problem Formulation
Given a Python repository snapshot $S_0 = (F_{\text{src}}, F_{\text{test}})$ containing source modules $F_{\text{src}}$ and existing test modules $F_{\text{test}}$, ASQA runs for up to $T$ repair iterations ($T = \text{MAX\_REPAIR\_ITERATIONS}$, default $3$ in config, $6$ in experiments). At iteration $t \in \{0, \dots, T\}$, the controller maintains working source state $S_t$, detects static defects $\mathcal{D}(S_t)$, computes Root Cause Analysis records $\mathcal{C}(S_t)$, evaluates the combined test suite $\mathcal{T} = F_{\text{test}} \cup F_{\text{gen}}$ in an isolated subprocess workspace, and computes the composite quality score $Q(S_t) \in [0, 1]$. The loop terminates at round $K \le T$ returning repaired state $S_K$, accepted patches $\mathcal{P}$, and optimization trajectory $\{Q(S_0), \dots, Q(S_K)\}$.

### B. Architecture Overview
```
[Ingestion Agent] -> [Static Analysis Agent (14 AST Rules)] -> [Test Gen Agent + Isolated Pytest]
                                 |                                       |
                                 v                                       v
                     [Root Cause Analysis Agent (Call Graph + Tracebacks)]
                                 |
                                 v
                     [Self-Healing Repair Agent] <-> [Patch Validator (Q Gate & TPR Gate)]
                                 |
                                 v
                     [Quality Optimization Agent & SQLite Persistence]
```

### C. Mathematical Quality Model
For each module $f_i \in S$, `SoftwareMetricsCalculator` computes:
- **SLOC**: non-empty, non-comment source lines.
- **Cyclomatic Complexity**: $V(g) = 1 + |\mathcal{B}(g)| + \sum_{b \in \text{BoolOps}(g)} (|b.\text{values}| - 1)$ averaged across module functions ($\overline{CC}(S)$ weighted by SLOC).
- **Halstead Volume**: $V_H(f_i) = (N_1 + N_2)\log_2(n_1 + n_2)$ over AST operators and operands.
- **Normalized Maintainability Index**:
  $$MI(f_i) = \text{clip}_{[0, 100]}\left(\frac{171 - 5.2\ln(\max(1, V_H)) - 0.23\,CC - 16.2\ln(\max(1, \text{SLOC}))}{171} \times 100\right) \tag{1}$$
- **Severity-Weighted Defect Density**: With weights $w(\text{critical})=4.0$, $w(\text{high})=2.5$, $w(\text{medium})=1.5$, $w(\text{low})=0.5$:
  $$DD(S) = \frac{1000}{\max(1, \sum_i \text{SLOC}(f_i))} \sum_{d \in \mathcal{D}(S)} w(d.\text{severity}) \tag{2}$$
- **Efferent Fan-Out Coupling**: $K(f_i) = \min\left(1, \frac{|I(f_i)| + 0.5|E(f_i)|}{15}\right)$, where $I(f_i)$ is unique imported root modules and $E(f_i)$ is external attribute calls.

These metrics aggregate into the bounded composite quality functional $Q(S) \in [0, 1]$:
$$Q(S) = \text{clip}_{[0,1]}\Big(0.30\,\tilde{M}(S) + 0.35\,\text{TPR}(S) + 0.20\,\tilde{C}(S) + 0.15\,(1 - \tilde{D}(S)) - 0.08\,\bar{K}(S)\Big) \tag{3}$$
where $\tilde{M}(S) = \overline{MI}(S)/100$, $\tilde{C}(S) = \exp(-0.12\max(0, \overline{CC}(S) - 1))$, $\tilde{D}(S) = 1 - \exp(-0.025\,DD(S))$, and $\text{TPR}(S) \in [0, 1]$ is the isolated `pytest` pass rate.

### D. Self-Healing Controller and Patch Acceptance Gate
**Algorithm 1: ASQA Closed-Loop Self-Healing Controller**
```
Require: Repository S_0 = (F_src, F_test), max iterations T, quality threshold tau
1:  D_0 <- StaticAnalyze(S_0)
2:  F_gen <- GenerateTests(S_0, D_0) if enable_test_gen else {}
3:  T_all <- F_test U F_gen
4:  TPR_0 <- RunIsolatedPytest(S_0, T_all)
5:  C_0 <- RootCauseAnalyze(S_0, D_0, TPR_0) if enable_rca else {}
6:  Q_0 <- ComputeQuality(S_0, D_0, TPR_0);  Attempted <- {}
7:  for t = 0 to T - 1 do
8:      if Q_t >= tau and D_t == {} then break
9:      Order d in D_t by (severity_rank, file_path, line_start)
10:     accepted <- False
11:     for each d not in Attempted do
12:         Attempted <- Attempted U {key(d)}
13:         p <- GeneratePatch(S_t, d, C_0[d])
14:         if p is None or not SyntaxValid(p) then continue
15:         S' <- ApplyPatch(S_t, p)
16:         TPR' <- RunIsolatedPytest(S', T_all);  D' <- StaticAnalyze(S');  Q' <- ComputeQuality(S', D', TPR')
17:         if TPR' + 1e-6 >= TPR_t and (Q' - Q_t >= -1e-4 or |D'| < |D_t|) then
18:             S_{t+1} <- S'; D_{t+1} <- D'; TPR_{t+1} <- TPR'; Q_{t+1} <- Q'; accepted <- True; break
19:         end if
20:     end for
21:     if not accepted then break
22: end for
23: return S_final, patches, trajectory, optimization_summary
```

Notice Line 17: a candidate patch $p$ is accepted iff it introduces zero test regression ($\text{TPR}' + 10^{-6} \ge \text{TPR}_t$) and either maintains/improves composite quality ($\Delta Q \ge -10^{-4}$) or strictly reduces static defect count ($|\mathcal{D}'| < |\mathcal{D}_t|$). This allows security remediations (e.g., replacing hardcoded secrets with `os.environ.get`) that add one import and marginally reduce Halstead/coupling terms by $\approx 0.01$ to still be accepted when they eliminate a critical vulnerability without breaking tests.

### E. Stopping Rules and Evaluation Cost Model
The repair loop halts under four deterministic conditions: (1) **Threshold & Clean State**: $Q_t \ge \tau \land |\mathcal{D}_t| = 0$; (2) **Exhausted Candidates**: no remaining unattempted defect yields a valid patch; (3) **No Progress**: every generated candidate fails the acceptance gate; or (4) **Iteration Cap**: $t = T$.

Because isolated `pytest` subprocess execution dominates runtime, let $A$ denote the number of accepted patches ($0 \le A \le T$) and $R$ the number of rejected patch validations evaluated during search. Each run performs:
$$N_{\text{pytest}} = 1_{\text{init}} + (A + R)_{\text{validate}} + A_{\text{post-commit}} + 1_{\text{final}} = 2 + 2A + R \tag{4}$$
$$N_{\text{AST}} = 1_{\text{init}} + (A + R)_{\text{validate}} + A_{\text{post-commit}} + 1_{\text{final}} = 2 + 2A + R \tag{5}$$
In contrast, the Static-Only baseline executes $N_{\text{pytest}}^{\text{static}} = 2$ (initial + final without repair) and Single-Shot ($T = 1$) executes at most $N_{\text{pytest}}^{\text{1-shot}} \le 4$. Thus, iterative self-healing trades linear subprocess validation cost $O(A)$ for verified multi-defect elimination.

---

## IV. Experimental Setup

### A. Benchmark Datasets
We evaluate ASQA on $N = 6$ curated Python benchmark suites located in `datasets/` (208 total LOC across 6 source modules and 6 accompanying `pytest` suites, 19 total injected defects spanning 7 rule classes):
1. `buggy_service` (`38` LOC, `3` defects: `ASQA-B001`, `ASQA-B002`, `ASQA-B006`)
2. `config_loader` (`30` LOC, `3` defects: `ASQA-S002`, `ASQA-S001`, `ASQA-B005`)
3. `data_pipeline` (`51` LOC, `4` defects: `ASQA-B001`, `ASQA-B005`, `ASQA-B003`, `ASQA-B004`)
4. `inventory_manager` (`34` LOC, `3` defects: `ASQA-B002`, `ASQA-B001`, `ASQA-B006`)
5. `metrics_aggregator` (`30` LOC, `3` defects: `ASQA-B001` $\times 2$, `ASQA-B004`)
6. `security_audit_app` (`25` LOC, `3` defects: `ASQA-S002`, `ASQA-S001` $\times 2$)

### B. Evaluation Protocol
All three baseline configurations—**Static-Only** (`enable_repair=False, enable_test_gen=False`), **Single-Shot Repair** (`max_repair_iterations=1, enable_rca=False, enable_test_gen=False`), and **Full ASQA** (`max_repair_iterations=6, quality_threshold=0.85, enable_rca=True, enable_test_gen=True, enable_repair=True`)—plus all five ablation variants run identically on all 6 datasets via `scripts/run_experiments.py`. We report initial/final $Q(S)$, $\Delta Q$, initial/final $\text{TPR}$, defect resolution rate, and wall-clock runtime (ms).

### C. Threats to Validity
- **Construct Validity**: $Q(S)$ weights ($0.30, 0.35, 0.20, 0.15, 0.08$) and decay constants ($0.12, 0.025$) are fixed analytically rather than calibrated against human maintainability ratings; additionally, `AutomatedTestGenerator` evaluates unannotated functions with heuristic arguments, affecting measured $\text{TPR}$ independently of source correctness.
- **Internal Validity**: Both the analyzer and the repair agent share AST rule schemas for the 8 auto-repaired rule types, meaning defect resolution measures elimination of detected static patterns and verified test passage rather than arbitrary unseen semantic bugs.
- **External Validity**: Experiments cover $N = 6$ compact Python suites (25–51 LOC each); performance on large multi-package production repositories and non-Python codebases is not established by these runs.

### D. Reproducibility
All source code, benchmark datasets, experiment runners, and frozen outputs are archived in the repository:
- Runners: `scripts/run_experiments.py`, `experiments/baselines/run_baselines.py`, `experiments/ablation/run_ablation.py`
- Frozen Outputs: `experiments/results/baseline_comparison.json`, `experiments/results/ablation_study.json`, `experiments/results/summary.md`
- Verification Tests: `tests/test_analysis_and_metrics.py`, `tests/test_orchestrator_and_repair.py`, `tests/test_api.py` (10/10 passing), and `frontend/src/App.test.jsx` (2/2 passing).

---

## V. Results

### A. Baseline Comparison

### Table II: Baseline Benchmark Comparison Across $N = 6$ Datasets

| System | Avg Init $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Init TPR | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Static-Only Baseline (No Repair) | 0.5538 | 0.5538 | +0.0000 | 48.6% | 48.6% | 0.0% | 486.1 |
| Single-Shot Repair Baseline | 0.5538 | 0.6032 | +0.0494 | 48.6% | 66.7% | 31.9% | 891.8 |
| **ASQA Full Multi-Agent Framework** | **0.5336** | **0.7862** | **+0.2526** | **42.8%** | **80.0%** | **100.0%** | **2051.1** |

Full ASQA outperformed both baselines on every quality and repair metric: composite quality gain $\Delta Q = +0.2526$ represents a **5.1×** improvement over Single-Shot Repair ($+0.0494$), defect resolution reached **100.0%** (19/19 static defects resolved) versus **31.9%**, and final test pass rate climbed to **80.0%** despite auto-generated tests lowering initial baseline $\text{TPR}$ from **48.6%** to **42.8%**. Runtime scaled from $486.1\text{ ms}$ (Static-Only) and $891.8\text{ ms}$ (Single-Shot) to $2051.1\text{ ms}$ (**4.22×** Static-Only), matching Equation (4)'s prediction of $O(A)$ subprocess validation passes.

### Table III: Per-Dataset Breakdown for Full ASQA vs. Single-Shot Repair

| Dataset | Init Defects | Full ASQA Init $\to$ Final $Q$ | Full ASQA $\Delta Q$ | Full ASQA Final TPR | Single-Shot $\Delta Q$ | Full ASQA Runtime (ms) |
| --- | ---: | :---: | ---: | ---: | ---: | ---: |
| `buggy_service` | 3 | $0.4924 \to 0.8476$ | +0.3552 | 100.0% | +0.0720 | 1814.4 |
| `config_loader` | 3 | $0.5691 \to 0.7395$ | +0.1704 | 66.7% | -0.0104 | 1908.2 |
| `data_pipeline` | 4 | $0.5895 \to 0.8136$ | +0.2241 | 90.9% | +0.0455 | 2392.5 |
| `inventory_manager` | 3 | $0.4627 \to 0.8038$ | +0.3411 | 87.5% | +0.1021 | 1908.5 |
| `metrics_aggregator` | 3 | $0.4867 \to 0.7830$ | +0.2963 | 75.0% | +0.0974 | 1963.1 |
| `security_audit_app` | 3 | $0.6011 \to 0.7299$ | +0.1288 | 60.0% | -0.0102 | 2320.1 |

Across all 6 datasets (`6/6` wins vs. both Static-Only and Single-Shot on $\Delta Q$ and defect resolution), Full ASQA achieved strictly positive quality gains ranging from $+0.1288$ (`security_audit_app`) to $+0.3552$ (`buggy_service`). Notably, Single-Shot Repair produced negative $\Delta Q$ on `config_loader` ($-0.0104$) and `security_audit_app` ($-0.0102$) because its single allowed iteration fixed only the highest-severity `ASQA-S002` hardcoded secret (adding `import os` and slightly increasing coupling/Halstead terms) without reaching the remaining functional defects.

### B. Ablation Study

### Table IV: Five-Variant Ablation Study Across $N = 6$ Datasets

| Variant | Avg Init $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full ASQA (6 Agents) | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% | 2009.6 |
| w/o Automated Test Generation | 0.5538 | 0.8562 | +0.3023 | 100.0% | 100.0% | 1820.1 |
| w/o Root Cause Analysis | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% | 1983.6 |
| w/o Iterative Loop (1 Iteration) | 0.5336 | 0.5725 | +0.0389 | 57.9% | 31.9% | 960.4 |
| w/o Self-Healing Repair | 0.5336 | 0.5336 | +0.0000 | 42.8% | 0.0% | 484.8 |

Three empirical findings emerge from Table IV:
1. **Multi-Iteration Validation is Critical**: Restricting ASQA to 1 iteration (`w/o Iterative Loop`) slashes defect resolution from **100.0%** to **31.9%** and collapses $\Delta Q$ from **$+0.2526$** to **$+0.0389$** ($\text{TPR} = 57.9\%$). Single-pass repair cannot heal multi-fault files where fixing one defect shifts line offsets and exposes remaining faults.
2. **Test Generation Exposes Smoke-Test Type Assumptions**: Removing `TestGenerationAgent` (`w/o Automated Test Generation`) increased measured final $\text{TPR}$ from **80.0%** to **100.0%** ($Q = 0.8562$). Inspection confirmed that auto-generated smoke tests passed fallback heuristic values (e.g., `"sample"` or `2`) into unannotated functions expecting dict objects or Python literal strings, creating synthetic test failures unrelated to the repaired defects.
3. **Deterministic RCA Overhead is Minimal**: Disabling `RootCauseAnalysisAgent` yielded identical final scores ($Q = 0.7862$, $100.0\%$ fix rate) while saving only $26.0\text{ ms}$ per dataset, because deterministic AST patch templates rely directly on rule metadata (`divisor`, `sequence`, `variable`) whereas RCA primarily furnishes human-auditable causal chains and confidence scores for UI/API inspection.

### C. Qualitative Case Studies
To avoid cherry-picking, we inspect three distinct operational regimes from the frozen runs:
- **Case 1 (`buggy_service` — Complete Multi-Fault Convergence)**: Initially exhibited 3 defects (`ASQA-B001` at `compute_mean` line 5, `ASQA-B002` at `append_metric` line 8, `ASQA-B006` at `sum_prefix` line 15) and 6 failing tests out of 9 (`TPR = 0.3333`, `Q = 0.4924`). ASQA iteratively applied and validated all 3 patches (`+0.0623`, `+0.0670`, `+0.2259`), eliminating 100% of defects and raising $\text{TPR}$ to **1.000** ($Q = 0.8476$).
- **Case 2 (`config_loader` — Security Remediation Trade-Off & Smoke-Test Mismatch)**: Contained `ASQA-S002` (`load_signing_secret`), `ASQA-S001` (`parse_setting` using `eval`), and `ASQA-B005` (`read_env_tag` dereferencing `.get("env")`). Patching `ASQA-S002` and `ASQA-S001` produced small structural metric dips ($\Delta Q = -0.0103$ and $-0.0102$) due to added `import os` / `import ast`, yet both were accepted under Algorithm 1's defect-reduction clause (`|D'| < |D_t|`), followed by `ASQA-B005` (`+0.1909`). Final `TPR` remained `0.6667` solely because auto-generated `test_parse_setting_smoke` passed `"sample"` to `ast.literal_eval` (`ValueError`) and `test_read_env_tag_smoke` passed `2` to `env_map.get(...)` (`AttributeError`).
- **Case 3 (`data_pipeline` — 4-Defect Sequential Recovery)**: Resolved all 4 defects across 4 iterations (`ASQA-B001` $+0.0508$, `ASQA-B005` $+0.0234$, `ASQA-B003` $+0.0161$, `ASQA-B004` $+0.1337$), lifting $Q$ from `0.5895` to `0.8136` and $\text{TPR}$ from `0.6364` to `0.9091` (only the generated smoke test `test_extract_username_smoke` failed due to passing `2` as `payload`).

---

## VI. Limitations

- **Heuristic Smoke-Test Type Mismatches**: `AutomatedTestGenerator` infers sample inputs from parameter names and default values rather than static type/usage analysis, causing spurious smoke failures on unannotated parameters (`payload`, `env_map`, `raw_expr`).
- **Unrepaired Structural Rules**: Complexity rules (`ASQA-C001`, `ASQA-C002`), resource leaks (`ASQA-B007`), and SQL injection (`ASQA-S003`) are detected and explained via RCA/optimization recommendations but lack deterministic auto-refactoring transforms.
- **Small Curated Benchmark Sample ($N = 6$)**: The six benchmark suites are compact (25–51 LOC each) and Python-only, limiting statistical generalization to large multi-module enterprise repositories.
- **Analytical Quality Weights**: Coefficients in Equation (3) are fixed analytically rather than empirically calibrated against human code-quality judgments.
- **Subprocess Validation Overhead**: Re-running `pytest` inside isolated temporary directories after every candidate patch increases average runtime to $2051.1\text{ ms}$ (**4.22×** Static-Only).

---

## VII. Conclusion and Future Work

We presented **ASQA**, a closed-loop multi-agent software quality assurance controller unifying AST defect detection, call-graph RCA, automated test generation, self-healing repair, and mathematical quality evaluation. Across $N = 6$ Python benchmark suites, ASQA achieved **100.0%** static defect resolution (vs. **0.0%** static-only and **31.9%** single-shot), improved average composite quality $Q(S)$ from **0.5336** to **0.7862** ($\Delta Q = +0.2526$), and raised test pass rate from **42.8%** to **80.0%** at **4.22×** the runtime of static-only scanning. Ablations confirmed that multi-iteration validation is essential ($+0.2526$ vs. $+0.0389$ for 1 iteration) while exposing heuristic smoke-test type mismatches as a primary improvement target.

Future work will address five directions:
0. **Type-Aware Test Synthesis**: Infer argument schemas from AST attribute/subscript usage (e.g., `.get()` $\to$ `dict`) to eliminate spurious smoke-test failures.
1. **Automated Complexity Refactoring**: Add extract-helper AST transforms for `ASQA-C001` and early-return flattening for `ASQA-C002`.
2. **Patch Ranking & Batch Validation**: Use RCA call-graph impact to batch independent non-overlapping file patches and cut subprocess `pytest` invocations.
3. **Large-Scale Real-World Benchmarks**: Evaluate ASQA on open-source Python defect corpora (e.g., BugsInPy / SWE-bench subsets) with human audit correlation ($\kappa$).
4. **Hybrid LLM-Assisted Synthesis**: Pair optional LLM repair proposals with the same deterministic AST and $Q(S)$ acceptance gates.

---

## References

[1] T. J. McCabe, "A complexity measure," *IEEE Transactions on Software Engineering*, no. 4, pp. 308–320, 1976.  
[2] M. H. Halstead, *Elements of Software Science*. Elsevier Science Inc., 1977.  
[3] P. Oman and J. Hagemeister, "Metrics for assessing a software system's maintainability," in *Proc. IEEE Conf. on Software Maintenance*, pp. 337–344, 1992.  
[4] C. Le Goues, T. Nguyen, S. Forrest, and W. Weimer, "GenProg: A generic method for automatic software repair," *IEEE Transactions on Software Engineering*, vol. 38, no. 1, pp. 54–72, 2012.  
[5] S. Mechtaev, J. Yi, and A. Roychoudhury, "Angelix: Scalable multiline program patch synthesis via symbolic analysis," in *Proc. ICSE*, pp. 691–701, 2016.  
[6] G. Fraser and A. Arcuri, "EvoSuite: automatic test suite generation for object-oriented software," in *Proc. ACM ESEC/FSE*, pp. 416–419, 2011.  
[7] W. E. Wong, R. Gao, Y. Li, R. Abreu, and F. Wotawa, "A survey on software fault localization," *IEEE Transactions on Software Engineering*, vol. 42, no. 8, pp. 707–740, 2016.  
[8] S. Hong et al., "MetaGPT: Meta programming for a multi-agent collaborative framework," *arXiv preprint arXiv:2308.00352*, 2023.  
[9] C. S. Xia, Y. Deng, S. Dunn, and L. Zhang, "Agentless: Demystifying LLM-based software engineering agents," *arXiv preprint arXiv:2407.01489*, 2024.
