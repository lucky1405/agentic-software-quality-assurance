import React, { useEffect, useState } from "react";
import {
  analyzeInline,
  analyzePath,
  fetchAnalyses,
  fetchAnalysisDetail,
  fetchExperiments,
  fetchHealth,
} from "./api/client.js";
import AgentPipelineView from "./components/AgentPipelineView.jsx";
import DefectsAndPatchesView from "./components/DefectsAndPatchesView.jsx";
import ExperimentsView from "./components/ExperimentsView.jsx";
import QualityChart from "./components/QualityChart.jsx";

const SAMPLE_CODE = `def compute_mean(values):
    return sum(values) / len(values)

def collect_events(event, log=[]):
    log.append(event)
    return log

def sum_window(arr):
    total = 0
    for i in range(len(arr) + 1):
        total += arr[i]
    return total
`;

export default function App() {
  const [activeTab, setActiveTab] = useState("workspace");
  const [health, setHealth] = useState(null);
  const [mode, setMode] = useState("inline");
  const [repoName, setRepoName] = useState("sample-qa-service");
  const [fileName, setFileName] = useState("service/metrics.py");
  const [sourceCode, setSourceCode] = useState(SAMPLE_CODE);
  const [localPath, setLocalPath] = useState("./datasets/buggy_service");
  const [maxIterations, setMaxIterations] = useState(4);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [analysis, setAnalysis] = useState(null);
  const [analyses, setAnalyses] = useState([]);
  const [experiments, setExperiments] = useState(null);

  const loadMetadata = async () => {
    try {
      const [h, hist, exp] = await Promise.allSettled([
        fetchHealth(),
        fetchAnalyses(),
        fetchExperiments(),
      ]);
      if (h.status === "fulfilled") setHealth(h.value);
      if (hist.status === "fulfilled") setAnalyses(hist.value.items || []);
      if (exp.status === "fulfilled") setExperiments(exp.value);
    } catch {
      // ignore initial offline error
    }
  };

  useEffect(() => {
    loadMetadata();
  }, []);

  const handleRunAnalysis = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      let data;
      if (mode === "inline") {
        data = await analyzeInline({
          repo_name: repoName,
          files: { [fileName]: sourceCode },
          max_repair_iterations: Number(maxIterations),
          quality_threshold: 0.75,
        });
      } else {
        data = await analyzePath({
          directory_path: localPath,
          repo_name: repoName || undefined,
          max_repair_iterations: Number(maxIterations),
          quality_threshold: 0.75,
        });
      }
      setAnalysis(data);
      setActiveTab("analysis");
      await loadMetadata();
    } catch (err) {
      setError(err.message || "Failed to execute QA pipeline.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectAnalysis = async (id) => {
    setLoading(true);
    setError("");
    try {
      const detail = await fetchAnalysisDetail(id);
      const initialAgg = (detail.metrics || []).find(
        (m) => m.phase === "initial" && m.file_path === "__repository__"
      );
      const finalAgg = (detail.metrics || []).find(
        (m) => m.phase === "final" && m.file_path === "__repository__"
      );
      setAnalysis({
        ...detail,
        initial_metrics: initialAgg ? { aggregate: initialAgg } : null,
        final_metrics: finalAgg ? { aggregate: finalAgg } : null,
        optimization: detail.summary?.optimization || {},
      });
      setActiveTab("analysis");
    } catch (err) {
      setError(err.message || "Failed to load analysis.");
    } finally {
      setLoading(false);
    }
  };

  const summary = analysis?.summary;
  const initAgg = analysis?.initial_metrics?.aggregate;
  const finalAgg = analysis?.final_metrics?.aggregate;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <h1>Agentic Software Quality Assurance</h1>
          <p>Multi-Agent Defect Detection, RCA, Automated Testing, Self-Healing &amp; Quality Optimization</p>
        </div>
        <div className="status-pill" data-testid="backend-status">
          <span className={`dot ${health?.status === "ok" ? "" : "offline"}`} />
          <span>{health?.status === "ok" ? `API Online (v${health.version})` : "API Offline"}</span>
        </div>
      </header>

      <nav className="tabs" role="tablist">
        <button
          className={`tab-btn ${activeTab === "workspace" ? "active" : ""}`}
          onClick={() => setActiveTab("workspace")}
        >
          QA Workspace
        </button>
        <button
          className={`tab-btn ${activeTab === "analysis" ? "active" : ""}`}
          onClick={() => setActiveTab("analysis")}
        >
          Analysis &amp; Self-Healing
        </button>
        <button
          className={`tab-btn ${activeTab === "metrics" ? "active" : ""}`}
          onClick={() => setActiveTab("metrics")}
        >
          Quality Metrics
        </button>
        <button
          className={`tab-btn ${activeTab === "experiments" ? "active" : ""}`}
          onClick={() => setActiveTab("experiments")}
        >
          Experiments &amp; History
        </button>
      </nav>

      {error && <div className="alert-error">{error}</div>}

      {summary && (
        <section className="kpi-grid" aria-label="Quality Summary KPIs">
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="kpi-label">Composite Quality Q(S)</div>
            <div className="kpi-value">{Number(summary.final_quality_score).toFixed(3)}</div>
            <div className="kpi-sub">
              from {Number(summary.initial_quality_score).toFixed(3)} (
              {summary.final_quality_score - summary.initial_quality_score >= 0 ? "+" : ""}
              {(summary.final_quality_score - summary.initial_quality_score).toFixed(3)})
            </div>
          </div>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="kpi-label">Static Defects</div>
            <div className="kpi-value">{summary.remaining_defect_count}</div>
            <div className="kpi-sub">down from {summary.initial_defect_count} detected</div>
          </div>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="kpi-label">Test Pass Rate</div>
            <div className="kpi-value">{(Number(summary.final_test_pass_rate) * 100).toFixed(0)}%</div>
            <div className="kpi-sub">initial {(Number(summary.initial_test_pass_rate) * 100).toFixed(0)}%</div>
          </div>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="kpi-label">Validated Patches</div>
            <div className="kpi-value">{summary.patches_accepted}</div>
            <div className="kpi-sub">{summary.patches_generated} candidate patches evaluated</div>
          </div>
        </section>
      )}

      {activeTab === "workspace" && (
        <section className="card">
          <h2>Run Multi-Agent QA Pipeline</h2>
          <form onSubmit={handleRunAnalysis}>
            <div className="grid-2">
              <div>
                <label htmlFor="ingestion-mode">Ingestion Mode</label>
                <select
                  id="ingestion-mode"
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                >
                  <option value="inline">Inline Python Module</option>
                  <option value="path">Local Repository Path</option>
                </select>
              </div>
              <div>
                <label htmlFor="repo-name">Repository Name</label>
                <input
                  id="repo-name"
                  type="text"
                  value={repoName}
                  onChange={(e) => setRepoName(e.target.value)}
                  required
                />
              </div>
            </div>

            {mode === "inline" ? (
              <>
                <div className="grid-2">
                  <div>
                    <label htmlFor="file-path">Relative Python File Path</label>
                    <input
                      id="file-path"
                      type="text"
                      value={fileName}
                      onChange={(e) => setFileName(e.target.value)}
                      required
                    />
                  </div>
                  <div>
                    <label htmlFor="max-iters">Max Self-Healing Iterations</label>
                    <input
                      id="max-iters"
                      type="number"
                      min="0"
                      max="10"
                      value={maxIterations}
                      onChange={(e) => setMaxIterations(e.target.value)}
                    />
                  </div>
                </div>
                <label htmlFor="source-editor">Python Source Code</label>
                <textarea
                  id="source-editor"
                  className="code-editor"
                  value={sourceCode}
                  onChange={(e) => setSourceCode(e.target.value)}
                />
              </>
            ) : (
              <div>
                <label htmlFor="local-path">Local Directory Path</label>
                <input
                  id="local-path"
                  type="text"
                  value={localPath}
                  onChange={(e) => setLocalPath(e.target.value)}
                  required
                />
              </div>
            )}

            <div className="btn-row">
              <button type="submit" className="btn-primary" disabled={loading}>
                {loading ? "Running 6-Agent Pipeline..." : "Run Multi-Agent QA"}
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setSourceCode(SAMPLE_CODE)}
              >
                Reset Sample Code
              </button>
            </div>
          </form>
        </section>
      )}

      {activeTab === "analysis" && (
        <>
          <AgentPipelineView traces={analysis?.traces || []} />
          <DefectsAndPatchesView
            defects={analysis?.defects || []}
            patches={analysis?.patches || []}
            generatedTests={analysis?.generated_tests || {}}
          />
        </>
      )}

      {activeTab === "metrics" && (
        <>
          <QualityChart
            initialMetrics={initAgg}
            finalMetrics={finalAgg}
            trajectory={analysis?.optimization?.trajectory || []}
          />
          {finalAgg && (
            <div className="card">
              <h3>Mathematical Metrics Breakdown</h3>
              <table>
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>Initial</th>
                    <th>Final</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Maintainability Index (0-100)</td>
                    <td>{Number(initAgg.maintainability_index).toFixed(2)}</td>
                    <td>{Number(finalAgg.maintainability_index).toFixed(2)}</td>
                  </tr>
                  <tr>
                    <td>Average Cyclomatic Complexity</td>
                    <td>{Number(initAgg.cyclomatic_complexity).toFixed(2)}</td>
                    <td>{Number(finalAgg.cyclomatic_complexity).toFixed(2)}</td>
                  </tr>
                  <tr>
                    <td>Halstead Volume</td>
                    <td>{Number(initAgg.halstead_volume).toFixed(2)}</td>
                    <td>{Number(finalAgg.halstead_volume).toFixed(2)}</td>
                  </tr>
                  <tr>
                    <td>Weighted Defect Density (/KSLOC)</td>
                    <td>{Number(initAgg.defect_density).toFixed(2)}</td>
                    <td>{Number(finalAgg.defect_density).toFixed(2)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      {activeTab === "experiments" && (
        <ExperimentsView
          experiments={experiments}
          analyses={analyses}
          onSelectAnalysis={handleSelectAnalysis}
        />
      )}
    </div>
  );
}
