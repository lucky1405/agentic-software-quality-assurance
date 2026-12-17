# Research Methodology

## 1. Multi-Agent Pipeline Design

ASQA orchestrates six deterministic, composable agents:

1. **RepositoryIngestionAgent**: Normalizes directory trees, inline files, or Git clones into source and test partitions.
2. **StaticAnalysisAgent**: Executes 14 AST rules spanning reliability bugs (`ASQA-B001`–`ASQA-B008`), security vulnerabilities (`ASQA-S001`–`ASQA-S003`), complexity (`ASQA-C001`, `ASQA-C002`), and syntax failures (`ASQA-R001`).
3. **TestGenerationAgent**: Inspects AST signatures, parameter defaults, and flagged defects to synthesize boundary and state-isolation `pytest` tests, then executes all tests in an isolated subprocess workspace.
4. **RootCauseAnalysisAgent**: Constructs per-file reverse call graphs and correlates static defect locations with failing test tracebacks to assign causal chains and confidence scores.
5. **SelfHealingRepairAgent & PatchValidator**: Iteratively prioritizes defects (`critical > high > medium > low`), synthesizes AST-verified patches, and validates each patch in isolation against tests and $Q(S)$.
6. **QualityOptimizationAgent**: Computes trajectory convergence and emits refactoring recommendations if $Q(S_{\text{final}}) < \tau$.

## 2. Reproducibility & Determinism

All core AST analysis, metrics computation, test synthesis, and surgical repair transforms operate deterministically without requiring external paid API keys, ensuring bit-for-bit reproducible experimental runs across CI and local environments.
