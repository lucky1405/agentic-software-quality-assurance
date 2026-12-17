import React from "react";

export default function ExperimentsView({ experiments, analyses = [], onSelectAnalysis }) {
  const baseline = experiments?.saved_results?.baseline_comparison;
  const ablation = experiments?.saved_results?.ablation_study;

  return (
    <div>
      <div className="card">
        <h3>Executed Benchmark Experiments (Baselines)</h3>
        {!baseline?.systems ? (
          <p className="muted">No saved baseline results found. Run scripts/run_experiments.py to generate empirical benchmarks.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>System</th>
                <th>Avg Initial Q</th>
                <th>Avg Final Q</th>
                <th>Avg ΔQ</th>
                <th>Avg Test Pass Rate</th>
                <th>Defect Fix Rate</th>
              </tr>
            </thead>
            <tbody>
              {baseline.systems.map((row) => (
                <tr key={row.system}>
                  <td><strong>{row.system}</strong></td>
                  <td>{Number(row.avg_initial_quality).toFixed(4)}</td>
                  <td>{Number(row.avg_final_quality).toFixed(4)}</td>
                  <td>{Number(row.avg_quality_gain) >= 0 ? "+" : ""}{Number(row.avg_quality_gain).toFixed(4)}</td>
                  <td>{(Number(row.avg_final_test_pass_rate) * 100).toFixed(1)}%</td>
                  <td>{(Number(row.defect_resolution_rate) * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <h3>Ablation Study Results</h3>
        {!ablation?.variants ? (
          <p className="muted">No saved ablation study results found.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Configuration</th>
                <th>Avg Final Q</th>
                <th>Avg ΔQ</th>
                <th>Test Pass Rate</th>
                <th>Defect Fix Rate</th>
              </tr>
            </thead>
            <tbody>
              {ablation.variants.map((row) => (
                <tr key={row.variant}>
                  <td><strong>{row.variant}</strong></td>
                  <td>{Number(row.avg_final_quality).toFixed(4)}</td>
                  <td>{Number(row.avg_quality_gain) >= 0 ? "+" : ""}{Number(row.avg_quality_gain).toFixed(4)}</td>
                  <td>{(Number(row.avg_final_test_pass_rate) * 100).toFixed(1)}%</td>
                  <td>{(Number(row.defect_resolution_rate) * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="card">
        <h3>Persisted Analysis History ({analyses.length})</h3>
        {analyses.length === 0 ? (
          <p className="muted">No analyses persisted yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Repository</th>
                <th>Source</th>
                <th>Defects</th>
                <th>Patches Accepted</th>
                <th>Final Q(S)</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {analyses.map((a) => (
                <tr key={a.id}>
                  <td><strong>{a.repo_name}</strong></td>
                  <td>{a.source_type}</td>
                  <td>{a.summary?.initial_defect_count ?? "-"}</td>
                  <td>{a.summary?.patches_accepted ?? "-"}</td>
                  <td>{a.summary?.final_quality_score ?? "-"}</td>
                  <td>
                    <button className="btn-secondary" onClick={() => onSelectAnalysis(a.id)}>
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
