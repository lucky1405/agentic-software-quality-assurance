# Methodology

## Closed-Loop Agentic Quality Assurance

Rather than treating defect detection, testing, and patching as disconnected steps, ASQA models software quality improvement as a closed-loop iterative state transition over a repository $S_t$:

$$S_{t+1} = \mathcal{V}\big(\mathcal{R}(S_t, \mathcal{D}(S_t), \mathcal{C}(S_t)),\; \mathcal{T}(S_t)\big)$$

where:
- $\mathcal{D}(S_t)$ extracts AST defect annotations.
- $\mathcal{C}(S_t)$ produces Root Cause Analysis (RCA) hypotheses linking defects to call-graph callers and failing test symbols.
- $\mathcal{T}(S_t)$ combines existing repository tests with automatically synthesized boundary/isolation `pytest` suites.
- $\mathcal{R}(\cdot)$ synthesizes minimal, AST-parsed candidate patches prioritized by severity (`critical > high > medium > low`).
- $\mathcal{V}(\cdot)$ validates each candidate patch in an isolated temporary directory and commits $S_{t+1}$ only when $\Delta TPR \ge 0$ and $(\Delta Q \ge 0 \lor |\mathcal{D}(S_{t+1})| < |\mathcal{D}(S_t)|)$.

## Why Isolation Matters

Every test execution (`IsolatedPytestRunner`) and candidate patch validation (`PatchValidator`) runs in a fresh `tempfile.mkdtemp` directory with explicit `PYTHONPATH` isolation so partial edits never corrupt the target repository or bias subsequent evaluations.
