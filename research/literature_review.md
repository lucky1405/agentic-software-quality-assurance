# Literature Review

## 1. Automated Static Analysis and Defect Prediction

Static application security testing (SAST) and AST-based linters identify structural defects prior to runtime execution [1, 2]. Classic metrics such as McCabe's Cyclomatic Complexity [3] and Halstead's software science measures [4] capture control-flow branching and lexical operator/operand complexity, while Oman and Hagemeister's Maintainability Index (MI) [5] aggregates volume, complexity, and source lines of code into a single maintainability indicator. However, static analyzers alone suffer from high false-positive rates and offer no automated verification that suggested edits preserve behavioral correctness.

## 2. Automated Test Generation and Fault Localization

Automated test generation bridges static warnings and runtime evidence [6]. Property-based and AST-guided generators inspect function signatures, parameter defaults, and branch conditions to synthesize regression and boundary tests. Fault localization combines dynamic test outcomes with static dependency graphs to isolate root causes [7].

## 3. Automated Program Repair (APR) and Self-Healing Systems

Search-based and template-driven Automated Program Repair systems (e.g., GenProg [8], SemFix, Angelix) generate candidate patches and validate them against a test suite. Recent multi-agent software engineering frameworks extend APR by assigning specialized roles—analysis, root cause localization, test generation, patching, and verification—into a coordinated loop [9, 10]. A key challenge highlighted in APR literature is *patch overfitting*, where a patch passes an incomplete test suite while degrading structural maintainability or introducing static defects.

## 4. Research Gap Addressed by ASQA

ASQA addresses patch overfitting and disconnected tooling by uniting:
1. AST-grounded multi-category defect detection,
2. Call-graph and traceback-corroborated Root Cause Analysis,
3. Boundary-aware automated `pytest` synthesis, and
4. A closed-loop mathematical quality gate $Q(S)$ that requires every accepted patch to preserve test pass rate without degrading composite maintainability and defect density.
