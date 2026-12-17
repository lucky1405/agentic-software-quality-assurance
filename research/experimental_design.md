# Experimental Design

## 1. Benchmark Datasets

Experiments are conducted on 6 curated Python benchmark suites located in `datasets/`:
1. `buggy_service` (analytics domain: division by zero, mutable default, off-by-one loop)
2. `security_audit_app` (security domain: hardcoded secret, `eval()`, `shell=True`)
3. `data_pipeline` (ETL domain: division by zero, null dereference, swallowed exception, dead code)
4. `inventory_manager` (operations domain: mutable default, division by zero, off-by-one loop)
5. `metrics_aggregator` (telemetry domain: unguarded division, dead code)
6. `config_loader` (configuration domain: hardcoded secret, `eval()`, nullable lookup dereference)

## 2. Research Questions

- **RQ1 (Effectiveness vs. Baselines)**: Does the full ASQA multi-agent pipeline achieve higher composite quality $Q(S)$, higher test pass rate, and higher defect resolution rate than Static-Only and Single-Shot repair baselines?
- **RQ2 (Component Ablation)**: How do automated test generation, root cause analysis, and multi-iteration validation individually contribute to final software quality and defect elimination?

## 3. Evaluation Metrics

- Initial & Final Composite Quality Score $Q(S) \in [0, 1]$
- Absolute Quality Gain $\Delta Q = Q(S_{\text{final}}) - Q(S_{\text{init}})$
- Initial & Final Test Pass Rate ($\text{TPR}$)
- Defect Resolution Rate $(|\mathcal{D}_{\text{init}}| - |\mathcal{D}_{\text{final}}|) / |\mathcal{D}_{\text{init}}|$
- End-to-End Runtime (ms)
