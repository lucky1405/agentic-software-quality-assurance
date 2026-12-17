import React from "react";

export default function DefectsAndPatchesView({ defects = [], patches = [], generatedTests = {} }) {
  return (
    <div>
      <div className="card">
        <h3>Detected Defects & Root Cause Analysis ({defects.length})</h3>
        {defects.length === 0 ? (
          <p className="muted">No static defects detected.</p>
        ) : (
          defects.map((d) => (
            <div
              key={d.id}
              style={{
                border: "1px solid #27345a",
                borderRadius: "8px",
                padding: "12px",
                marginBottom: "10px",
                background: "#0b1020",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "8px" }}>
                <strong>
                  {d.rule_id} · {d.file_path}:{d.line_start}
                </strong>
                <span className={`badge ${d.severity}`}>{d.severity}</span>
              </div>
              <p style={{ margin: "6px 0" }}>{d.message}</p>
              {d.root_cause?.hypothesis && (
                <p className="muted" style={{ margin: "4px 0", fontSize: "0.84rem" }}>
                  <strong>RCA ({d.root_cause.fault_type}):</strong> {d.root_cause.hypothesis}
                </p>
              )}
              {d.code_snippet && <pre className="diff-box">{d.code_snippet}</pre>}
            </div>
          ))
        )}
      </div>

      <div className="card">
        <h3>Self-Healing Patches & Validation ({patches.length})</h3>
        {patches.length === 0 ? (
          <p className="muted">No patches generated for this run.</p>
        ) : (
          patches.map((p) => (
            <div
              key={p.id}
              style={{
                border: "1px solid #27345a",
                borderRadius: "8px",
                padding: "12px",
                marginBottom: "12px",
                background: "#0b1020",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong>
                  {p.file_path} ({p.rule_id || p.defect_id})
                </strong>
                <span className={`badge ${p.validation_status}`}>
                  {p.validation_status} (ΔQ {p.quality_delta >= 0 ? "+" : ""}
                  {Number(p.quality_delta).toFixed(4)})
                </span>
              </div>
              <pre className="diff-box">{p.diff_text}</pre>
            </div>
          ))
        )}
      </div>

      {Object.keys(generatedTests).length > 0 && (
        <div className="card">
          <h3>Auto-Generated Regression & Boundary Tests</h3>
          {Object.entries(generatedTests).map(([path, code]) => (
            <div key={path} style={{ marginBottom: "12px" }}>
              <strong>{path}</strong>
              <pre className="diff-box">{code}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
