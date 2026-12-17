# Closed-Loop Multi-Agent Software Quality Assurance: AST Defect Detection, Root Cause Analysis, Automated Testing, Self-Healing, and Mathematical Quality Evaluation

**Satish kant, Tarun Meena, Lucky, Monu Kumar**  
*Netaji Subhas University of Technology, Computer Science and Engineering*  
*satish.kant.ug23@nsut.ac.in, tarun.meena.ug23@nsut.ac.in, lucky.ug23@nsut.ac.in, monu.kumar.ug23@nsut.ac.in*  
*Repository: [agentic-software-quality-assurance](https://github.com/lucky1405/agentic-software-quality-assurance)*

---

## Abstract

Software defects, security vulnerabilities, and structural maintainability degradation impose persistent reliability costs across modern software repositories. Static analyzers identify syntactic or structural anomalies without runtime verification, whereas single-shot automated program repair (APR) pipelines frequently terminate after resolving a single fault or risk patch overfitting against incomplete test suites. Drawing on autonomic computing control loops and multi-agent software engineering, we present **ASQA (Agentic Software Quality Assurance)**, a bounded, closed-loop six-agent controller that integrates repository ingestion, 14-rule Abstract Syntax Tree (AST) defect and security detection, call-graph and traceback-corroborated Root Cause Analysis (RCA), boundary-aware automated `pytest` synthesis, AST-verified surgical patching, and a mathematical composite quality gate $Q(S) \in [0, 1]$. We evaluate ASQA against a Static-Only baseline and a Single-Shot Repair baseline across $N = 6$ curated Python benchmark suites (208 total LOC across source and test files, 19 injected defects across 7 rule classes), alongside a five-variant ablation study and an exact cost model of isolated subprocess test evaluations. On the frozen benchmark runs, ASQA resolved **100.0%** of statically detected defects across all six datasets (vs. **0.0%** for Static-Only and **31.9%** for Single-Shot Repair), raised average composite quality $Q(S)$ from **0.5336** to **0.7862** ($\Delta Q = +0.2526$, a **5.1×** gain over $+0.0494$ for Single-Shot), and improved average test pass rate ($\text{TPR}$) from **42.8%** to **80.0%** (vs. **48.6%** and **66.7%**). In ablation analysis, restricting the loop to a single iteration (`max_repair_iterations = 1`) reduced defect resolution to **31.9%** and $\Delta Q$ to **$+0.0389$**, whereas disabling automated smoke-test synthesis raised observed $\text{TPR}$ from **80.0%** to **100.0%** ($Q = 0.8562$) because heuristic smoke inputs triggered type-mismatch failures on unannotated functions. ASQA incurs **4.22×** the runtime of static-only analysis ($2051.1\text{ ms}$ vs. $486.1\text{ ms}$ per repository) due to repeated isolated `pytest` validation passes. The study is limited to a small $N = 6$ Python benchmark set and deterministic AST repair rules.

*Index Terms*—Software Quality Assurance, Multi-Agent Systems, Automated Program Repair, Abstract Syntax Tree Analysis, Root Cause Analysis, Automated Test Generation, Self-Healing Software, Software Quality Metrics.

> **Empirical Integrity Disclaimer:** Every numerical value, table entry, and qualitative trace in this paper is taken verbatim from actual executed runs of `scripts/run_experiments.py` archived in `experiments/results/baseline_comparison.json`, `experiments/results/ablation_study.json`, and `experiments/results/summary.md`.

---

## I. Introduction

Modern software repositories accumulate reliability faults, security vulnerabilities, and structural complexity faster than manual inspection can intercept them [5], [7]. Industrial static application security testing (SAST) tools such as FindBugs [6] and Coverity [7] detect suspicious patterns prior to execution, yet empirical studies show that developers frequently abandon static analyzers due to false positives, cryptic warnings, lack of contextual root-cause explanations, and absence of actionable automated fixes [8]. Conversely, generate-and-validate Automated Program Repair (APR) systems [17], [18] focus narrowly on passing a pre-existing test suite. As documented by Smith et al. [19] and Qi et al. [20], weak test suites allow APR tools to emit *plausible* patches that silence immediate test failures by deleting logic or breaking unexercised paths—a pathology known as **patch overfitting**.

Furthermore, real-world modules routinely contain multiple co-occurring faults: an unguarded division operation alongside a shared mutable default argument and an off-by-one loop boundary. Single-shot repair pipelines that halt after applying one heuristic edit leave residual defects untouched and often distort line offsets or import dependencies. At the same time, purely metric-driven linters [1]–[4] measure Cyclomatic Complexity, Halstead Volume, Maintainability Index, and Coupling Between Objects without closing the loop back to automated test generation or behavioral verification.

In the spirit of autonomic MAPE-K self-healing loops [23] and multi-agent software engineering frameworks [27]–[29], we formulate software quality assurance as a **bounded iterative state-transition controller** rather than an open-ended prompt pipeline. We do not claim a new neural reasoning paradigm or universal program synthesis; instead, we integrate deterministic AST defect analysis, reverse call-graph RCA, boundary/isolation test synthesis, surgical AST patch generation, and a bounded mathematical composite quality gate $Q(S)$ into a reproducible six-agent platform evaluated against controlled baselines under identical dataset and isolated subprocess conditions.

Specifically, our contributions are threefold:
1. **Closed-Loop Six-Agent QA Controller**: Couples repository ingestion, 14-rule AST static analysis, boundary-aware `pytest` synthesis, call-graph and traceback-corroborated RCA, and iterative self-healing repair (`MultiAgentOrchestrator`) under strict isolated subprocess validation (`IsolatedPytestRunner`, `PatchValidator`).
2. **Mathematical Software Quality Gate & Cost Model**: Formalizes a bounded composite quality functional $Q(S) \in [0, 1]$ integrating Maintainability Index, Cyclomatic Complexity, Halstead Volume, Efferent Fan-Out Coupling, Severity-Weighted Defect Density, and Test Pass Rate, alongside exact evaluation-count cost equations.
3. **Controlled Baseline & Five-Variant Ablation Evaluation**: Compares Static-Only, Single-Shot Repair, and Full ASQA across $N = 6$ multi-fault Python suites, diagnosing both the necessity of iterative multi-round validation and the failure modes of heuristic smoke-test synthesis via non-cherry-picked qualitative case studies.

The remainder of this paper proceeds as follows: Section II reviews static analysis, software metrics, automated testing, fault localization, APR, and multi-agent SE; Section III formalizes the six-agent controller, 14-rule taxonomy, quality equations, algorithm, and evaluation cost model; Section IV details experimental setup, threats to validity, and reproducibility artifacts; Section V reports baseline, per-dataset, ablation, and qualitative results; Section VI discusses limitations; and Section VII concludes.

---

## II. Related Work

### A. Static Analysis, Defect Taxonomies, and Developer Adoption
Static analysis examines source or bytecode structure without executing the target program [5]. Production deployments of FindBugs [6] and Coverity [7] established that syntactic and data-flow rules catch critical null dereferences, resource leaks, and security flaws early in the development lifecycle. Chess and McGraw [5] emphasized AST-level security inspection as a primary defense against injection and unsafe dynamic execution, while noting that static analyzers cannot validate business logic or runtime invariants. Johnson et al. [8] interviewed 20 software developers and identified five barriers limiting static analysis adoption: false positives, poorly presented warnings, lack of root-cause context, configuration overhead, and missing actionable quick fixes. ASQA directly targets the last three barriers by pairing each AST rule hit with call-graph RCA, verified unified diffs, and interactive web visualizations.

### B. Software Quality Metrics and Maintainability Modeling
Quantitative software measurement provides objective baselines for structural health. McCabe's Cyclomatic Complexity [1] counts linearly independent execution paths through control-flow predicates, while Halstead's software science [2] derives program volume and effort from distinct/total operators and operands. Oman and Hagemeister [3] combined Halstead Volume, Cyclomatic Complexity, and Source Lines of Code (SLOC) into the Maintainability Index (MI). Chidamber and Kemerer [4] introduced object-oriented coupling and cohesion metrics—including Coupling Between Objects (CBO) and Response For a Class (RFC)—demonstrating that excessive module coupling increases maintenance effort and fault proneness. ASQA adapts these classical indicators to Python ASTs and couples them with dynamic test pass rates inside a single bounded quality gate $Q(S)$.

### C. Automated Test Generation and Fault Localization
Automated test generation reduces manual testing effort and exposes edge-case crashes. Property-based testing pioneered by QuickCheck [9] checks invariants across generated inputs, while feedback-directed random generation in Randoop [10] and search-based evolutionary generation in EvoSuite [11] systematically expand coverage. For dynamically typed Python programs, Pynguin [12] applies evolutionary search and type tracing to generate unit suites without static type annotations, while TestPilot [13] leverages off-the-shelf LLMs with signature and documentation context to synthesize JavaScript/TypeScript tests. Complementing test generation, fault localization bridges failing executions and buggy code: Zeller [14] isolated cause-effect chains across program states via Delta Debugging, Jones and Harrold [15] formalized spectrum-based suspiciousness ranking (Tarantula), and Wong et al. [16] surveyed static, dynamic, and hybrid localization techniques. ASQA combines signature/defect-driven boundary test generation with reverse call-graph and traceback correlation.

### D. Automated Program Repair, Overfitting, and Multi-Agent Systems
Search-based APR systems such as GenProg [17] evolve AST mutations against a test suite, whereas semantic repair frameworks such as Angelix [18] synthesize multiline fixes from symbolic constraints; comprehensive surveys by Gazzola et al. [21] and Le Goues et al. [22] classify repair methods into heuristic, constraint-based, and template/learning-based paradigms. A central finding in APR literature is patch overfitting [19], [20]: generate-and-validate systems frequently produce *plausible* patches that pass weak test suites by deleting functionality or introducing regressions. Recently, LLM-based APR [24], [25] and autonomous agentic systems—including RepairAgent [26], MetaGPT [27], ChatDev [28], and Agentless [29]—have decomposed coding, localization, testing, and patching into multi-role workflows inspired by autonomic MAPE-K loops [23], evaluated on benchmarks such as BugsInPy [30]. ASQA distinguishes itself by operating deterministically without paid APIs or model fine-tuning in its baseline configuration while enforcing an explicit mathematical quality acceptance gate alongside regression-free isolated testing (Table I).

### Table I: Positioning of ASQA Relative to Prior Quality Assurance and Repair Paradigms

| Paradigm / System | Defect Scope | Test Synthesis | Root Cause Modeling | Loop & Iteration | Acceptance Gate |
| --- | --- | --- | --- | --- | --- |
| Static Analyzers [5]–[7] | Pattern / AST rules | None | Warning message | Single pass | Alert threshold |
| Metric Suites [1]–[4] | Structural complexity | None | None | Single pass | Manual review |
| Search / Symbolic APR [17], [18] | Test-exposed faults | None (existing tests) | SBFL / symbolic | Search loop | Test pass only |
| LLM Single-Pass APR [24], [25] | Prompt-driven | Optional | Implicit in prompt | $T = 1$ / fixed | Existing tests |
| Agentic SE Frameworks [26]–[29] | Repository issues | Optional LLM tests | Agent tool traces | Dynamic FSM / chat | Tests / LLM judge |
| **ASQA (Ours)** | **14 AST rules (bugs, security, complexity)** | **AST boundary + state isolation `pytest`** | **Reverse call graph + traceback** | **Bounded iterative ($t \le T$)** | **$\text{TPR}$ + composite $Q(S)$** |

---

## III. Method

### A. Problem Formulation and Repository Snapshot Normalization
Let a Python repository snapshot be $S_0 = (F_{\text{src}}, F_{\text{test}})$, where $F_{\text{src}} = \{f_1, \dots, f_m\}$ denotes production Python modules and $F_{\text{test}}$ denotes pre-existing `pytest` modules (`test_*.py`, `*_test.py`, or files under `tests/`). `RepositoryIngestor` (`backend/analysis/ingestion.py`) normalizes inline payloads, local directories (excluding `.git`, `.venv`, `__pycache__`, `node_modules`, and build caches), or shallow-cloned Git URLs into $S_0$.

Given maximum repair budget $T \ge 0$ (`MAX_REPAIR_ITERATIONS`) and target quality threshold $\tau \in [0, 1]$ (`QUALITY_THRESHOLD`), the controller generates a sequence of repository states $S_0 \to S_1 \to \dots \to S_K$ ($K \le T$). At each step $t$, ASQA evaluates static defects $\mathcal{D}(S_t)$, root cause records $\mathcal{C}(S_t)$, isolated test pass rate $\text{TPR}(S_t)$ over combined tests $\mathcal{T} = F_{\text{test}} \cup F_{\text{gen}}$, and composite quality $Q(S_t) \in [0, 1]$, returning final repaired files $S_K$, validated patch records $\mathcal{P}$, agent execution traces, and optimization convergence trajectory $\{Q(S_0), \dots, Q(S_K)\}$.

### B. Closed-Loop Six-Agent Architecture Overview

Figure 1 (mirroring the system architecture in `README.md`) illustrates the end-to-end closed-loop workflow coordinated by `MultiAgentOrchestrator` (`backend/agents/orchestrator.py`):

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

Specifically, the six specialized agents execute as follows:
1. **RepositoryIngestionAgent**: Normalizes inline, local, or Git inputs into source and test partitions and records baseline line counts.
2. **StaticAnalysisAgent**: Parses each module AST and extracts structured defects $\mathcal{D}(S_0)$ across 14 deterministic rules.
3. **TestGenerationAgent & IsolatedPytestRunner**: Synthesizes smoke, division-boundary, and mutable-default isolation `pytest` suites $F_{\text{gen}}$ and executes $\mathcal{T} = F_{\text{test}} \cup F_{\text{gen}}$ inside an isolated temporary workspace.
4. **RootCauseAnalysisAgent**: Constructs per-file reverse call graphs and correlates static defect locations with failing test tracebacks to assign causal chains and confidence scores.
5. **SelfHealingRepairAgent & PatchValidator**: Iteratively prioritizes unresolved defects (`critical > high > medium > low`), synthesizes AST-verified unified diffs, and validates each candidate patch in isolation before committing state $S_{t+1}$ or rejecting back to the repair loop until $\{Q \ge \tau \text{ or No Defects}\}$.
6. **QualityOptimizationAgent & FastAPI/React Persistence**: Evaluates convergence of $Q(S_t)$ toward $\tau$, persists artifacts to SQLite, and serves interactive inspection views via FastAPI and React.

### C. Fourteen-Rule AST Static Analysis & Defect Taxonomy
`StaticCodeAnalyzer` (`backend/analysis/static_analyzer.py`) traverses Python ASTs with scope-aware state tracking (`_current_func`, `_guarded_nonzero_vars`, `_guarded_nonnull_vars`, `_nullable_vars`, and `_nesting_depth`). Importantly, the analyzer recognizes early-termination guards (`if divisor == 0: raise ...`, `if x is None: return ...`) and conditional scopes (`if x != 0:`, `if x is not None:`) to suppress false positives on already-guarded expressions. Table II summarizes all 14 rule classes and their corresponding repair actions in `SelfHealingRepairAgent` (`backend/repair/patcher.py`).

### Table II: Complete 14-Rule AST Defect, Security, Complexity & Auto-Repair Taxonomy

| Rule ID | Category | Severity | Detection Condition | Automated Surgical Repair Action |
| --- | --- | --- | --- | --- |
| `ASQA-B001` | Bug | Critical / High | Literal `0` or unguarded variable / `len(seq)` divisor | Insert `if <var> == 0: raise ValueError(...)` guard |
| `ASQA-B002` | Bug | High | Mutable default container (`[]`, `{}`, `set()`) | Rewrite default to `None` + fresh body initialization |
| `ASQA-B003` | Reliability | Medium | Bare `except:` or swallowed `except ...: pass` | Bind `Exception as exc` and re-raise `RuntimeError` |
| `ASQA-B004` | Bug | Medium | Dead statements after `return`/`raise`/`break` | Prune unreachable trailing block statements |
| `ASQA-B005` | Bug | High | Attribute access on `None` or unguarded `dict.get()` | Insert `if <var> is None: raise ValueError(...)` guard |
| `ASQA-B006` | Bug | High | Loop `range(len(seq) + 1)` indexing `seq[i]` | Tighten upper bound to `range(len(seq))` |
| `ASQA-B007` | Reliability | Medium | `open(...)` assigned outside `with` context | Flagged in RCA & optimization guidance |
| `ASQA-B008` | Maintainability | Low | Parameter shadows Python built-in (`list`, `id`, etc.) | Flagged in RCA & optimization guidance |
| `ASQA-S001` | Security | Critical / High | `eval()`, `exec()`, `pickle.loads()`, `shell=True` | Rewrite `eval(` to `ast.literal_eval(`; `shell=False` |
| `ASQA-S002` | Security | Critical | Hardcoded credential literal (`api_key`, `secret`, etc.) | Replace with `os.environ.get("<VAR>", "")` |
| `ASQA-S003` | Security | Critical | Dynamic string/f-string in `.execute()` | Flagged in RCA & optimization guidance |
| `ASQA-C001` | Complexity | Medium | Function McCabe Cyclomatic Complexity $V(g) > 10$ | Flagged for helper decomposition |
| `ASQA-C002` | Complexity | Medium | Control-flow nesting depth $\ge 4$ | Flagged for early-return flattening |
| `ASQA-R001` | Reliability | Critical | `SyntaxError` preventing AST construction | Halts auto-repair; surfaced as critical failure |

### D. Call-Graph & Traceback-Corroborated Root Cause Analysis
`RootCauseAnalyzerAgent` (`backend/agents/root_cause.py`) synthesizes structured fault diagnoses $\mathcal{C}(S_0)$ by combining: (1) per-file reverse call graphs $\{callee \mapsto [callers]\}$ extracted from `FunctionDef` and `Call` AST nodes; (2) rule-specific causal mechanism templates (`ArithmeticBoundaryFault`, `SharedMutableStateFault`, `NullDereferenceFault`, `OffByOneIndexFault`, etc.); and (3) dynamic corroboration against failing `pytest` tracebacks. When a defect's enclosing symbol $g$ appears in a failing test trace, confidence is elevated to $0.94$ (compared to $0.86$ for uncorroborated critical/high defects and $0.74$ for medium/low defects), producing a three-step causal chain linking line location, failure mechanism, and caller impact.

### E. Automated Test Synthesis & Mathematical Quality Model
`AutomatedTestGenerator` (`backend/testing/generator.py`) inspects top-level non-private functions and generates up to three classes of `pytest` tests:
1. **Smoke tests**: Calls $g(\cdot)$ with arguments inferred from parameter defaults (`ast.List`, `ast.Dict`, `ast.Set`, `ast.Constant`), type annotations, and parameter-name heuristics.
2. **Division-boundary tests** (`ASQA-B001`): Passes `0` or `[]` for flagged divisor/sequence parameters and asserts `pytest.raises(ValueError)`.
3. **Mutable-default isolation tests** (`ASQA-B002`): Invokes $g(\cdot)$ twice omitting defaulted parameters and asserts `first is not second` when mutable containers are returned.

`IsolatedPytestRunner` (`backend/testing/runner.py`) writes combined source and test files into a fresh `tempfile.mkdtemp` directory with injected `__init__.py` markers and explicit `PYTHONPATH`, executing `python -m pytest -q --tb=short` under a configurable timeout ($15\text{ s}$) to measure $\text{TPR}(S) \in [0, 1]$.

Simultaneously, `SoftwareMetricsCalculator` (`backend/metrics/calculator.py`) computes per-module and SLOC-weighted repository quality indicators. Function Cyclomatic Complexity $V(g)$ counts `If`, `For`, `AsyncFor`, `While`, `ExceptHandler`, `With`, `AsyncWith`, `IfExp`, comprehension clauses, and boolean operator branches; Halstead Volume computes $V_H = (N_1 + N_2)\log_2(n_1 + n_2)$ over AST operators and operands; and normalized Maintainability Index is:
$$MI(f_i) = \text{clip}_{[0, 100]}\left(\frac{171 - 5.2\ln(\max(1, V_H)) - 0.23\,CC - 16.2\ln(\max(1, \text{SLOC}))}{171} \times 100\right) \tag{1}$$
With severity weights $w(\text{critical}) = 4.0$, $w(\text{high}) = 2.5$, $w(\text{medium}) = 1.5$, and $w(\text{low}) = 0.5$, severity-weighted Defect Density per thousand SLOC is:
$$DD(S) = \frac{1000}{\max(1, \sum_{i=1}^m \text{SLOC}(f_i))} \sum_{d \in \mathcal{D}(S)} w(d.\text{severity}) \tag{2}$$
Module efferent coupling $K(f_i) \in [0, 1]$ aggregates unique imported root packages $I(f_i)$ and distinct external attribute calls $E(f_i)$:
$$K(f_i) = \min\left(1,\; \frac{|I(f_i)| + 0.5|E(f_i)|}{15}\right) \tag{3}$$
These components combine into the bounded composite quality functional $Q(S) \in [0, 1]$:
$$Q(S) = \text{clip}_{[0, 1]}\Big(0.30\,\tilde{M}(S) + 0.35\,\text{TPR}(S) + 0.20\,\tilde{C}(S) + 0.15\,(1 - \tilde{D}(S)) - 0.08\,\bar{K}(S)\Big) \tag{4}$$
where $\tilde{M}(S) = \overline{MI}(S)/100$, $\tilde{C}(S) = \exp(-0.12\max(0, \overline{CC}(S) - 1))$ penalizes excessive branching exponentially, and $\tilde{D}(S) = 1 - \exp(-0.025\,DD(S))$ maps defect density smoothly onto $[0, 1)$.

### F. Self-Healing Controller, Stopping Rules & Cost Model
Algorithm 1 formalizes the bounded repair loop. At each iteration $t$, remaining defects are ordered by `(severity_rank, file_path, line_start)` and skipped if `(file_path, line_start, rule_id)` was already attempted. Each candidate patch $p$ yielding state $S'$ must pass `ast.parse` syntax verification and satisfy the `PatchValidator` acceptance gate:
$$\text{TPR}(S') + 10^{-6} \ge \text{TPR}(S_t) \;\land\; \Big(\big(Q(S') - Q(S_t) \ge -10^{-4}\big) \lor \big(|\mathcal{D}(S')| < |\mathcal{D}(S_t)|\big)\Big) \tag{5}$$
The second disjunct ($|\mathcal{D}(S')| < |\mathcal{D}(S_t)|$) prevents a minor structural penalty—such as adding `import os` when remediating a hardcoded secret—from blocking a security fix that preserves all test assertions. The loop halts when: (1) $Q_t \ge \tau \land |\mathcal{D}_t| = 0$; (2) no unattempted defect yields a valid patch; (3) no candidate satisfies (5); or (4) $t = T$.

```
Algorithm 1: ASQA Closed-Loop Self-Healing Controller
Require: Snapshot S_0 = (F_src, F_test), max iterations T, threshold tau
1:  D_0 <- StaticAnalyze(S_0);  F_gen <- GenerateTests(S_0, D_0) if enable_test_gen else {}
2:  T_all <- F_test U F_gen;    TPR_0 <- RunIsolatedPytest(S_0, T_all)
3:  C_0 <- RootCauseAnalyze(S_0, D_0, TPR_0) if enable_rca else {}
4:  Q_0 <- ComputeQuality(S_0, D_0, TPR_0);  Attempted <- {}
5:  for t = 0 to T - 1 do
6:      if Q_t >= tau and D_t == {} then break
7:      accepted <- False
8:      for each d in Prioritize(D_t) with key(d) not in Attempted do
9:          Attempted <- Attempted U {key(d)}
10:         p <- GeneratePatch(S_t, d, C_0.get(d.id))
11:         if p is None or not SyntaxValid(p) then continue
12:         S' <- ApplyPatch(S_t, p);  D' <- StaticAnalyze(S');  TPR' <- RunIsolatedPytest(S', T_all)
13:         Q' <- ComputeQuality(S', D', TPR')
14:         if TPR' + 1e-6 >= TPR_t and (Q' - Q_t >= -1e-4 or |D'| < |D_t|) then
15:             S_{t+1} <- S'; D_{t+1} <- D'; TPR_{t+1} <- TPR'; Q_{t+1} <- Q'; accepted <- True; break
16:         end if
17:     end for
18:     if not accepted then break
19: end for
20: return S_final, patches, trajectory, optimization_summary
```

Because isolated `pytest` subprocess execution dominates wall-clock latency, let $A \in [0, T]$ denote accepted patches and $R$ denote rejected candidate validations. Each pipeline execution performs:
$$N_{\text{pytest}} = N_{\text{AST}} = 1_{\text{init}} + (A + R)_{\text{validate}} + A_{\text{post-commit}} + 1_{\text{final}} = 2 + 2A + R \tag{6}$$
By contrast, Static-Only performs $N_{\text{pytest}} = 2$ and Single-Shot ($T = 1$) performs at most $N_{\text{pytest}} = 4$. Thus, iterative self-healing scales linearly $O(A + R)$ in subprocess validations to guarantee regression-free multi-fault repair.

---

## IV. Experimental Setup

### A. Benchmark Suite Composition & Fault Profiles
We construct $N = 6$ self-contained Python benchmark suites in `datasets/` spanning analytics, configuration loading, ETL pipelines, inventory operations, telemetry aggregation, and security utilities (208 total LOC across 6 source modules and 6 accompanying `pytest` suites, containing 21 hand-written tests and 19 injected defects across 7 AST rule classes). Each suite includes a `manifest.json` declaring its domain and expected defect rules, and `RepositoryIngestor` deterministically separates production modules (`source_files`) from `tests/test_*.py` suites (`test_files`). Table III inventories each benchmark.

Each benchmark models realistic multi-fault interactions rather than isolated single-line bugs: `buggy_service` and `inventory_manager` combine unguarded division with shared mutable default containers (`[]`, `{}`) and off-by-one `range(len(x)+1)` indexing; `data_pipeline` integrates division by zero, nullable `.get()` dereferencing, bare `except:` suppression, and unreachable post-return code; `metrics_aggregator` combines multiple arithmetic boundary faults with dead code; and `config_loader` and `security_audit_app` test hardcoded credential literals, unsafe `eval()`, and `subprocess.run(..., shell=True)`. The 21 hand-written tests verify both happy-path outputs and strict boundary expectations (e.g., `pytest.raises(ValueError)` on zero/empty or `None` inputs and `is not` container identity across repeated invocations).

### Table III: Benchmark Dataset Inventory (`datasets/`)

| Dataset | Domain | Total LOC | Existing Tests | Injected Defects | Rule Profile |
| --- | --- | ---: | ---: | ---: | --- |
| `buggy_service` | Analytics | 38 | 4 | 3 | `ASQA-B001`, `ASQA-B002`, `ASQA-B006` |
| `config_loader` | Configuration | 30 | 3 | 3 | `ASQA-S002`, `ASQA-S001`, `ASQA-B005` |
| `data_pipeline` | ETL | 51 | 6 | 4 | `ASQA-B001`, `ASQA-B005`, `ASQA-B003`, `ASQA-B004` |
| `inventory_manager` | Operations | 34 | 3 | 3 | `ASQA-B002`, `ASQA-B001`, `ASQA-B006` |
| `metrics_aggregator` | Telemetry | 30 | 3 | 3 | `ASQA-B001` ($\times 2$), `ASQA-B004` |
| `security_audit_app` | Security | 25 | 2 | 3 | `ASQA-S002`, `ASQA-S001` ($\times 2$) |
| **Total ($N = 6$)** | **6 Domains** | **208** | **21** | **19** | **7 Distinct AST Rules** |

### B. Baseline and Ablation Evaluation Protocol
All systems execute on fresh, unpersisted snapshots (`persist=False`) via `evaluate_system_on_datasets` inside `scripts/run_experiments.py` under Python 3.13.3 on macOS (arm64), with `TEST_TIMEOUT_SECONDS = 15` bounding every isolated `pytest` subprocess. We compare three baseline configurations:
1. **Static-Only Baseline**: `enable_rca=False, enable_test_gen=False, enable_repair=False` (measures baseline AST defects and hand-written test pass rate with zero repairs).
2. **Single-Shot Repair Baseline**: `max_repair_iterations=1, enable_rca=False, enable_test_gen=False, enable_repair=True` (permits at most one repair iteration on the highest-priority defect without RCA or generated boundary tests).
3. **ASQA Full Multi-Agent Framework**: `max_repair_iterations=6, quality_threshold=0.85, enable_rca=True, enable_test_gen=True, enable_repair=True` (executes the complete closed-loop 6-agent pipeline).

We additionally run five ablation variants isolating `TestGenerationAgent` (`enable_test_gen=False`), `RootCauseAnalysisAgent` (`enable_rca=False`), multi-iteration execution (`max_repair_iterations=1`), and `SelfHealingRepairAgent` (`enable_repair=False`). Per-dataset metrics—initial/final $Q(S)$, absolute gain $\Delta Q = Q(S_{\text{final}}) - Q(S_{\text{init}})$, initial/final $\text{TPR}$, static defect resolution rate $(|\mathcal{D}_0| - |\mathcal{D}_K|)/|\mathcal{D}_0|$, and wall-clock runtime (ms)—are aggregated via unweighted arithmetic means across all $N = 6$ suites.

### C. Threats to Validity
- **Construct Validity**: The weights in Equation (4) ($0.30, 0.35, 0.20, 0.15, 0.08$) and decay parameters ($0.12, 0.025$) are specified analytically rather than calibrated against human quality annotations. Furthermore, `AutomatedTestGenerator` evaluates unannotated functions using parameter-name heuristics, which can depress $\text{TPR}$ independently of underlying source correctness.
- **Internal Validity**: `StaticCodeAnalyzer` and `SelfHealingRepairAgent` share AST rule schemas for the 8 auto-repaired defect types; thus, 100% static defect resolution measures verified elimination of modeled AST patterns confirmed against both hand-written and generated `pytest` suites rather than arbitrary unseen semantic bugs [19], [20]. Deterministic execution also eliminates LLM sampling variance (`LLM_PROVIDER="heuristic"`).
- **External Validity**: All $N = 6$ benchmark suites are compact single-module Python packages (25–51 LOC each). Generalization to large multi-package repositories (e.g., BugsInPy [30]) and non-Python languages requires further empirical validation.

### D. Reproducibility & Repository Artifacts
Because ASQA's core AST analyzer, test generator, RCA engine, and patcher run deterministically offline without external API calls, every table and metric in this paper is bit-for-bit reproducible:
- Experiment runners: `scripts/run_experiments.py`, `experiments/baselines/run_baselines.py`, `experiments/ablation/run_ablation.py`
- Frozen JSON/Markdown artifacts: `experiments/results/baseline_comparison.json`, `experiments/results/ablation_study.json`, `experiments/results/summary.md`
- Persistence & CI verification: SQLite schema tables (`analyses`, `defects`, `metrics_snapshots`, `patches`, `agent_traces`, `experiments`) in `backend/database/db.py`, automated verification suites (`tests/` with 10/10 backend tests passing and `frontend/src/App.test.jsx` with 2/2 frontend tests passing), and GitHub Actions CI in `.github/workflows/ci.yml`.

---

## V. Results

### A. Strict Baseline Comparison

### Table IV: Baseline Benchmark Comparison Across $N = 6$ Datasets (Frozen Run Logs)

| System | Avg Init $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Init TPR | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Static-Only Baseline (No Repair) | 0.5538 | 0.5538 | +0.0000 | 48.6% | 48.6% | 0.0% | 486.1 |
| Single-Shot Repair Baseline | 0.5538 | 0.6032 | +0.0494 | 48.6% | 66.7% | 31.9% | 891.8 |
| **ASQA Full Multi-Agent Framework** | **0.5336** | **0.7862** | **+0.2526** | **42.8%** | **80.0%** | **100.0%** | **2051.1** |

Table IV summarizes the aggregate baseline results across all six datasets. Without repair, Static-Only preserves initial quality ($Q = 0.5538$, $\text{TPR} = 48.6\%$, $0.0\%$ defect resolution). Single-Shot Repair resolves roughly one defect per repository (**31.9%** average fix rate), raising $Q$ by **+0.0494** to **0.6032** and $\text{TPR}$ to **66.7%**. In contrast, Full ASQA resolves **100.0%** of statically detected defects across all 6 repositories (19/19), achieves $\Delta Q = +0.2526$ (**5.1×** Single-Shot's gain), and elevates final $\text{TPR}$ from **42.8%** to **80.0%**. Note that Full ASQA starts at a slightly lower initial quality ($0.5336$ vs. $0.5538$) and initial $\text{TPR}$ ($42.8\%$ vs. $48.6\%$) because `TestGenerationAgent` injects additional boundary and smoke tests prior to the first measurement. Consistent with Equation (6), Full ASQA averages $2051.1\text{ ms}$ (**4.22×** Static-Only's $486.1\text{ ms}$ and **2.30×** Single-Shot's $891.8\text{ ms}$).

### B. Per-Dataset Trajectory & Metric Component Breakdown

### Table V: Per-Dataset Breakdown for Full ASQA vs. Single-Shot Repair

| Dataset | Init Defects | Full ASQA Init $\to$ Final $Q$ | Full ASQA $\Delta Q$ | Full ASQA Init $\to$ Final TPR | Single-Shot $\Delta Q$ | Full ASQA Runtime (ms) |
| --- | ---: | :---: | ---: | :---: | ---: | ---: |
| `buggy_service` | 3 | $0.4924 \to 0.8476$ | +0.3552 | $33.3\% \to 100.0\%$ | +0.0720 | 1814.4 |
| `config_loader` | 3 | $0.5691 \to 0.7395$ | +0.1704 | $50.0\% \to 66.7\%$ | -0.0104 | 1908.2 |
| `data_pipeline` | 4 | $0.5895 \to 0.8136$ | +0.2241 | $63.6\% \to 90.9\%$ | +0.0455 | 2392.5 |
| `inventory_manager` | 3 | $0.4627 \to 0.8038$ | +0.3411 | $25.0\% \to 87.5\%$ | +0.1021 | 1908.5 |
| `metrics_aggregator` | 3 | $0.4867 \to 0.7830$ | +0.2963 | $25.0\% \to 75.0\%$ | +0.0974 | 1963.1 |
| `security_audit_app` | 3 | $0.6011 \to 0.7299$ | +0.1288 | $60.0\% \to 60.0\%$ | -0.0102 | 2320.1 |

Across individual benchmarks (Table V), Full ASQA wins on **6/6** datasets against both Static-Only and Single-Shot Repair in both $\Delta Q$ and defect resolution rate. The largest absolute quality gains occur on `buggy_service` ($+0.3552$, reaching $\text{TPR} = 100.0\%$) and `inventory_manager` ($+0.3411$, raising $\text{TPR}$ from $25.0\%$ to $87.5\%$). Conversely, Single-Shot Repair suffers small negative quality deltas on `config_loader` ($-0.0104$) and `security_audit_app` ($-0.0102$): because critical security rules (`ASQA-S002`) have highest priority, Single-Shot spends its sole iteration replacing hardcoded credential literals with `os.environ.get(...)`—which adds `import os` (slightly increasing Halstead Volume and coupling $K$)—without progressing to subsequent functional repairs.

### C. Five-Variant Ablation & Cost-Quality Trade-off

### Table VI: Five-Variant Ablation Study Across $N = 6$ Benchmark Suites

| Configuration | Avg Init $Q$ | Avg Final $Q$ | Avg $\Delta Q$ | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Full ASQA (6 Agents)** | **0.5336** | **0.7862** | **+0.2526** | **80.0%** | **100.0%** | **2009.6** |
| w/o Automated Test Generation | 0.5538 | 0.8562 | +0.3023 | 100.0% | 100.0% | 1820.1 |
| w/o Root Cause Analysis | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% | 1983.6 |
| w/o Iterative Loop (1 Iteration) | 0.5336 | 0.5725 | +0.0389 | 57.9% | 31.9% | 960.4 |
| w/o Self-Healing Repair | 0.5336 | 0.5336 | +0.0000 | 42.8% | 0.0% | 484.8 |

Table VI isolates the contribution of each subsystem:
1. **Multi-Iteration Repair Drives Quality Convergence**: Restricting repair to a single iteration (`w/o Iterative Loop`) cuts defect resolution from **100.0%** to **31.9%** and reduces $\Delta Q$ by **84.6%** (from $+0.2526$ to $+0.0389$), confirming that multi-fault files require iterative re-analysis and re-indexing after each committed diff.
2. **Heuristic Smoke Tests Explain the TPR Gap**: Disabling `TestGenerationAgent` (`w/o Automated Test Generation`) raises measured $\text{TPR}$ from **80.0%** to **100.0%** and final $Q$ from **0.7862** to **0.8562**. On all hand-written test suites in `datasets/`, Full ASQA already achieves 100% pass rate; the remaining 20% gap originates exclusively from auto-generated smoke tests supplying mismatched fallback argument types to unannotated helper functions.
3. **Deterministic RCA Carries Negligible Latency**: Removing `RootCauseAnalysisAgent` leaves $Q$ ($0.7862$) and fix rate ($100.0\%$) unchanged while saving just $26.0\text{ ms}$ ($1.3\%$), because deterministic AST patchers consume rule metadata directly whereas RCA generates causal explanations and confidence scores for human triage [8].

### D. Non-Cherry-Picked Qualitative Case Studies
To inspect real repair behavior without cherry-picking, we examine three contrasting benchmarks from the frozen runs:

1. **Case 1 — `buggy_service` (Complete Multi-Fault Convergence)**: Initially contained 3 defects: `ASQA-B001` (`compute_mean` dividing by `len(values)`), `ASQA-B002` (`append_metric` using `history=[]`), and `ASQA-B006` (`sum_prefix` iterating `range(len(items) + 1)`). Six of nine combined tests failed initially ($\text{TPR} = 0.3333$, $Q = 0.4924$). ASQA repaired `ASQA-B001` ($\Delta Q = +0.0623$, inserting `if len(values) == 0: raise ValueError(...)`), `ASQA-B002` ($\Delta Q = +0.0670$, rewriting `history=None` + fresh `[]`), and `ASQA-B006` ($\Delta Q = +0.2259$, tightening to `range(len(items))`), achieving `0` remaining defects, **100.0%** $\text{TPR}$, and $Q = 0.8476$.
2. **Case 2 — `config_loader` (Security Trade-Off & Smoke-Test Mismatch)**: Contained `ASQA-S002` (`load_signing_secret` hardcoded literal), `ASQA-S001` (`parse_setting` calling `eval`), and `ASQA-B005` (`read_env_tag` dereferencing `env_map.get("env").upper()`). Patching `ASQA-S002` ($\Delta Q = -0.0103$) and `ASQA-S001` ($\Delta Q = -0.0102$) slightly lowered Halstead/coupling scores due to adding `import os` and `import ast`, yet both were accepted under Equation (5)'s defect-reduction rule ($|\mathcal{D}'| < |\mathcal{D}_t|$), followed by `ASQA-B005` ($\Delta Q = +0.1909$). Final $\text{TPR}$ remained `0.6667` solely because auto-generated `test_parse_setting_smoke` passed `"sample"` to `ast.literal_eval` (`ValueError`) and `test_read_env_tag_smoke` passed `2` to `env_map.get(...)` (`AttributeError`).
3. **Case 3 — `data_pipeline` (Four-Defect Sequential Recovery)**: Resolved all 4 defects across 4 iterations (`ASQA-B001` $+0.0508$, `ASQA-B005` $+0.0234$, `ASQA-B003` $+0.0161$, `ASQA-B004` $+0.1337$), increasing $Q$ from `0.5895` to `0.8136` and $\text{TPR}$ from `0.6364` to `0.9091`, with the lone remaining failure caused by `test_extract_username_smoke` passing `2` for `payload`.

---

## VI. Limitations

1. **Heuristic Smoke-Test Type Mismatches**: `AutomatedTestGenerator` infers sample inputs from parameter names (`items`, `cfg`, `text`) and defaults rather than AST attribute/subscript usage analysis, producing spurious smoke failures on unannotated parameters such as `payload`, `env_map`, and `raw_expr`.
2. **Unrepaired Structural & SQL Rules**: Complexity warnings (`ASQA-C001`, `ASQA-C002`), resource leaks (`ASQA-B007`), builtin shadowing (`ASQA-B008`), and SQL string interpolation (`ASQA-S003`) are detected and explained via RCA/optimization guidance without automated AST refactoring transforms.
3. **Small Python-Only Benchmark Sample ($N = 6$)**: The six evaluation suites are compact (25–51 LOC each) and written in Python; large multi-package repositories (e.g., BugsInPy [30]) and multi-language projects remain untested.
4. **Analytical Quality Weights**: Coefficients in Equation (4) are chosen analytically rather than empirically fitted against developer maintainability assessments.
5. **Subprocess Validation Latency**: Re-executing isolated `pytest` subprocesses after every candidate patch adds a **4.22×** runtime multiplier ($2051.1\text{ ms}$ vs. $486.1\text{ ms}$), which would grow linearly on repositories with slower test suites.
6. **Deterministic Rule Coupling**: Because static detection and repair share AST rule templates, the current evaluation does not measure generalization to arbitrary semantic bugs outside the 14-rule catalog; optional LLM synthesis hooks in `.env.example` were left inactive to preserve offline determinism.

---

## VII. Conclusion and Future Work

We presented **ASQA**, a closed-loop six-agent framework unifying repository ingestion, 14-rule AST defect and security detection, call-graph and traceback-corroborated Root Cause Analysis, boundary/isolation test synthesis, iterative self-healing repair, and a bounded mathematical composite quality gate $Q(S) \in [0, 1]$. Evaluated across $N = 6$ multi-fault Python benchmarks, ASQA resolved **100.0%** of statically detected defects (vs. **0.0%** static-only and **31.9%** single-shot), improved average composite quality $Q(S)$ from **0.5336** to **0.7862** ($\Delta Q = +0.2526$), and increased average test pass rate from **42.8%** to **80.0%** at **4.22×** the runtime of static-only scanning. Ablation experiments demonstrated that multi-iteration validation is essential ($+0.2526$ vs. $+0.0389$ for 1 iteration) while identifying heuristic smoke-test type mismatches as the primary source of remaining test failures.

Future work targets five concrete extensions:
0. **Usage-Driven Type Inference in Test Generation**: Inspect AST attribute/method calls (e.g., `.get()` $\to$ `dict`) and literal-eval patterns, integrating evolutionary search from Pynguin [12] or LLM context prompting from TestPilot [13].
1. **Automated Structural Refactoring**: Implement AST extract-helper transforms for `ASQA-C001` and early-return flattening for `ASQA-C002`.
2. **Call-Graph Batch Patch Validation**: Partition non-overlapping file defects via RCA dependency graphs to validate independent patches in parallel and reduce subprocess `pytest` invocations.
3. **Large-Scale Real-World Evaluation**: Benchmark ASQA on real-world Python defect corpora such as BugsInPy [30] with statistical effect-size analysis and developer audits.
4. **Hybrid LLM-Assisted Synthesis Under $Q(S)$**: Combine LLM repair proposals (e.g., RepairAgent [26]) with ASQA's deterministic AST validator and mathematical quality gate to prevent patch overfitting [19], [20].

---

## References

[1] T. J. McCabe, "A complexity measure," *IEEE Transactions on Software Engineering*, no. 4, pp. 308–320, 1976.  
[2] M. H. Halstead, *Elements of Software Science*. Elsevier Science Inc., 1977.  
[3] P. Oman and J. Hagemeister, "Metrics for assessing a software system's maintainability," in *Proc. IEEE Conf. on Software Maintenance*, pp. 337–344, 1992.  
[4] S. R. Chidamber and C. F. Kemerer, "A metrics suite for object oriented design," *IEEE Transactions on Software Engineering*, vol. 20, no. 6, pp. 476–493, 1994.  
[5] B. Chess and G. McGraw, "Static analysis for security," *IEEE Security & Privacy*, vol. 2, no. 6, pp. 76–79, 2004.  
[6] N. Ayewah, D. Hovemeyer, J. D. Morgenthaler, J. Penix, and W. Pugh, "Using static analysis to find bugs," *IEEE Software*, vol. 25, no. 5, pp. 22–29, 2008.  
[7] A. Bessey et al., "A few billion lines of code later: using static analysis to find bugs in the real world," *Communications of the ACM*, vol. 53, no. 2, pp. 66–75, 2010.  
[8] B. Johnson, Y. Song, E. Murphy-Hill, and R. Bowdidge, "Why don't software developers use static analysis tools to find bugs?," in *Proc. 35th Int. Conf. on Software Engineering (ICSE)*, pp. 672–681, 2013.  
[9] K. Claessen and J. Hughes, "QuickCheck: a lightweight tool for random testing of Haskell programs," in *Proc. 5th ACM SIGPLAN Int. Conf. on Functional Programming (ICFP)*, pp. 268–279, 2000.  
[10] C. Pacheco, S. K. Lahiri, M. D. Ernst, and T. Ball, "Feedback-directed random test generation," in *Proc. 29th Int. Conf. on Software Engineering (ICSE)*, pp. 75–84, 2007.  
[11] G. Fraser and A. Arcuri, "EvoSuite: automatic test suite generation for object-oriented software," in *Proc. 19th ACM SIGSOFT Symp. on Foundations of Software Engineering (ESEC/FSE)*, pp. 416–419, 2011.  
[12] S. Lukasczyk and G. Fraser, "Pynguin: automated unit test generation for Python," in *Proc. 44th Int. Conf. on Software Engineering (ICSE Companion)*, pp. 168–172, 2022.  
[13] M. Schäfer, S. Nadi, A. Eghbali, and F. Tip, "An empirical evaluation of using large language models for automated unit test generation," *IEEE Transactions on Software Engineering*, vol. 50, no. 1, pp. 85–105, 2024.  
[14] A. Zeller, "Isolating cause-effect chains from computer programs," in *Proc. 10th ACM SIGSOFT Symp. on Foundations of Software Engineering (FSE)*, pp. 1–10, 2002.  
[15] J. A. Jones and M. J. Harrold, "Empirical evaluation of the Tarantula automatic fault-localization technique," in *Proc. 20th IEEE/ACM Int. Conf. on Automated Software Engineering (ASE)*, pp. 273–282, 2005.  
[16] W. E. Wong, R. Gao, Y. Li, R. Abreu, and F. Wotawa, "A survey on software fault localization," *IEEE Transactions on Software Engineering*, vol. 42, no. 8, pp. 707–740, 2016.  
[17] C. Le Goues, T. Nguyen, S. Forrest, and W. Weimer, "GenProg: A generic method for automatic software repair," *IEEE Transactions on Software Engineering*, vol. 38, no. 1, pp. 54–72, 2012.  
[18] S. Mechtaev, J. Yi, and A. Roychoudhury, "Angelix: Scalable multiline program patch synthesis via symbolic analysis," in *Proc. 38th Int. Conf. on Software Engineering (ICSE)*, pp. 691–701, 2016.  
[19] E. K. Smith, E. T. Barr, C. Le Goues, and Y. Brun, "Is the cure worse than the disease? Overfitting in automated program repair," in *Proc. 10th Joint Meeting on Foundations of Software Engineering (ESEC/FSE)*, pp. 532–543, 2015.  
[20] Z. Qi, F. Long, S. Achour, and M. Rinard, "An analysis of patch plausibility and correctness for generate-and-validate patch generation systems," in *Proc. Int. Symp. on Software Testing and Analysis (ISSTA)*, pp. 24–36, 2015.  
[21] L. Gazzola, D. Micucci, and L. Mariani, "Automatic software repair: A survey," *IEEE Transactions on Software Engineering*, vol. 45, no. 1, pp. 34–67, 2019.  
[22] C. Le Goues, M. Pradel, and A. Roychoudhury, "Automated program repair," *Communications of the ACM*, vol. 62, no. 12, pp. 56–65, 2019.  
[23] J. O. Kephart and D. M. Chess, "The vision of autonomic computing," *IEEE Computer*, vol. 36, no. 1, pp. 41–50, 2003.  
[24] C. S. Xia, Y. Wei, and L. Zhang, "Automated program repair in the era of large pre-trained language models," in *Proc. 45th IEEE/ACM Int. Conf. on Software Engineering (ICSE)*, pp. 1482–1494, 2023.  
[25] Z. Fan, X. Gao, M. Mirchev, A. Roychoudhury, and S. H. Tan, "Automated repair of programs from large language models," in *Proc. 45th IEEE/ACM Int. Conf. on Software Engineering (ICSE)*, pp. 1469–1481, 2023.  
[26] I. Bouzenia, P. Devanbu, and M. Pradel, "RepairAgent: An autonomous, LLM-based agent for program repair," *arXiv preprint arXiv:2403.17134*, 2024.  
[27] S. Hong et al., "MetaGPT: Meta programming for a multi-agent collaborative framework," *arXiv preprint arXiv:2308.00352*, 2023.  
[28] C. Qian et al., "ChatDev: Communicative agents for software development," in *Proc. 62nd Annual Meeting of the Association for Computational Linguistics (ACL)*, pp. 15174–15186, 2024.  
[29] C. S. Xia, Y. Deng, S. Dunn, and L. Zhang, "Agentless: Demystifying LLM-based software engineering agents," *arXiv preprint arXiv:2407.01489*, 2024.  
[30] R. Widyasari et al., "BugsInPy: a database of existing bugs in Python programs to enable controlled testing and debugging studies," in *Proc. 28th ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE)*, pp. 1556–1560, 2020.
