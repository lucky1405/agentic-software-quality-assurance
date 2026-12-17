# Executed Experimental Results

All metrics below were generated directly by running `scripts/run_experiments.py` against the 6 benchmark suites in `datasets/`.

## Baseline Comparison

| System | Avg Initial Q | Avg Final Q | Avg ΔQ | Initial TPR | Final TPR | Defect Fix Rate | Avg Runtime (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Static-Only Baseline (No Repair) | 0.5538 | 0.5538 | +0.0000 | 48.6% | 48.6% | 0.0% | 486.1 |
| Single-Shot Repair Baseline | 0.5538 | 0.6032 | +0.0494 | 48.6% | 66.7% | 31.9% | 891.8 |
| ASQA Full Multi-Agent Framework | 0.5336 | 0.7862 | +0.2526 | 42.8% | 80.0% | 100.0% | 2051.1 |

## Ablation Study

| Variant | Avg Initial Q | Avg Final Q | Avg ΔQ | Final TPR | Defect Fix Rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full ASQA (6 Agents) | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% |
| w/o Automated Test Generation | 0.5538 | 0.8562 | +0.3023 | 100.0% | 100.0% |
| w/o Root Cause Analysis | 0.5336 | 0.7862 | +0.2526 | 80.0% | 100.0% |
| w/o Iterative Loop (1 Iteration) | 0.5336 | 0.5725 | +0.0389 | 57.9% | 31.9% |
| w/o Self-Healing Repair | 0.5336 | 0.5336 | +0.0000 | 42.8% | 0.0% |
