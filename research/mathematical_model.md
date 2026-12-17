# Mathematical Formulation of Software Quality Evaluation

## 1. Individual Quality Metrics

Let a Python repository state $S = \{f_1, f_2, \dots, f_m\}$ consist of $m$ source modules.

### 1.1 Source Lines of Code (SLOC)
For module $f_i$, $\text{SLOC}(f_i)$ counts non-empty, non-comment lines.

### 1.2 McCabe Cyclomatic Complexity
For each function $g \in \text{Funcs}(f_i)$, Cyclomatic Complexity is computed from AST decision predicates:
$$V(g) = 1 + |\mathcal{B}(g)| + \sum_{b \in \text{BoolOps}(g)} (|b.\text{values}| - 1)$$
where $\mathcal{B}(g)$ includes `If`, `For`, `AsyncFor`, `While`, `ExceptHandler`, `With`, `IfExp`, and comprehension clauses. Module complexity $CC(f_i)$ is the mean across functions.

### 1.3 Halstead Volume
With distinct operators $n_1$, distinct operands $n_2$, total operators $N_1$, and total operands $N_2$:
$$V_H(f_i) = (N_1 + N_2) \log_2(n_1 + n_2)$$

### 1.4 Normalized Maintainability Index
Using the SEI formulation normalized to $[0, 100]$:
$$MI(f_i) = \max\left(0,\; \min\left(100,\; \frac{171 - 5.2 \ln(\max(1, V_H)) - 0.23\, CC - 16.2 \ln(\max(1, \text{SLOC}))}{171} \times 100\right)\right)$$

### 1.5 Severity-Weighted Defect Density
Given static defects $\mathcal{D}(S)$ with severity weights $w(\text{critical})=4.0$, $w(\text{high})=2.5$, $w(\text{medium})=1.5$, $w(\text{low})=0.5$:
$$DD(S) = \frac{1000}{\max(1, \sum_i \text{SLOC}(f_i))} \sum_{d \in \mathcal{D}(S)} w(d.\text{severity})$$

### 1.6 Efferent Fan-Out Coupling
For each module $f_i$, coupling $K(f_i) \in [0, 1]$ is modeled from unique imported packages $I(f_i)$ and distinct external attribute calls $E(f_i)$:
$$K(f_i) = \min\left(1,\; \frac{|I(f_i)| + 0.5 |E(f_i)|}{15}\right)$$

## 2. Composite Software Quality Functional $Q(S)$

We define the bounded composite quality index $Q(S) \in [0, 1]$ as:
$$Q(S) = \text{clip}_{[0,1]}\Big(0.30\,\tilde{M}(S) + 0.35\,\text{TPR}(S) + 0.20\,\tilde{C}(S) + 0.15\,(1 - \tilde{D}(S)) - 0.08\,\bar{K}(S)\Big)$$
where:
- $\tilde{M}(S) = \overline{MI}(S) / 100$ (SLOC-weighted mean Maintainability Index),
- $\text{TPR}(S) \in [0, 1]$ is the isolated `pytest` pass rate,
- $\tilde{C}(S) = \exp(-0.12 \cdot \max(0, \overline{CC}(S) - 1))$ is exponential complexity decay,
- $\tilde{D}(S) = 1 - \exp(-0.025 \cdot DD(S))$ is bounded defect-density penalty, and
- $\bar{K}(S)$ is mean module coupling.

## 3. Constrained Self-Healing Optimization Objective

At iteration $t$, given candidate patch $p$ yielding state $S' = \text{apply}(S_t, p)$, the validator accepts $p$ iff:
$$\text{SyntaxValid}(S') \;\land\; \big(\text{TPR}(S') \ge \text{TPR}(S_t) - \epsilon\big) \;\land\; \Big(\big(Q(S') - Q(S_t) \ge -\epsilon\big) \;\lor\; \big(|\mathcal{D}(S')| < |\mathcal{D}(S_t)|\big)\Big)$$
with $\epsilon = 10^{-4}$ for numerical tolerance, driving monotonic defect elimination and quality convergence toward threshold $\tau$.
