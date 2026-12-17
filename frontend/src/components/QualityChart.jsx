import React from "react";

export default function QualityChart({ initialMetrics, finalMetrics, trajectory = [] }) {
  if (!initialMetrics || !finalMetrics) {
    return (
      <div className="card">
        <h3>Quality Optimization Trajectory</h3>
        <p className="muted">Run an analysis to inspect initial vs. repaired quality metrics.</p>
      </div>
    );
  }

  const bars = [
    {
      label: "Composite Q(S)",
      before: (initialMetrics.composite_quality_score || 0) * 100,
      after: (finalMetrics.composite_quality_score || 0) * 100,
    },
    {
      label: "Test Pass Rate (%)",
      before: (initialMetrics.test_pass_rate || 0) * 100,
      after: (finalMetrics.test_pass_rate || 0) * 100,
    },
    {
      label: "Maintainability",
      before: initialMetrics.maintainability_index || 0,
      after: finalMetrics.maintainability_index || 0,
    },
  ];

  const width = 420;
  const height = 160;
  const pad = 24;
  const pts = trajectory.length > 1 ? trajectory : [initialMetrics.composite_quality_score || 0, finalMetrics.composite_quality_score || 0];
  const polylinePoints = pts
    .map((val, idx) => {
      const x = pad + (idx / Math.max(1, pts.length - 1)) * (width - pad * 2);
      const y = height - pad - Math.max(0, Math.min(1, val)) * (height - pad * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <div className="grid-2">
      <div className="card">
        <h3>Before vs. After Quality Indicators</h3>
        {bars.map((item) => (
          <div key={item.label} style={{ marginBottom: "14px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginBottom: "4px" }}>
              <span>{item.label}</span>
              <span>
                {item.before.toFixed(1)} → <strong>{item.after.toFixed(1)}</strong>
              </span>
            </div>
            <div style={{ background: "#0b1020", borderRadius: "6px", height: "10px", overflow: "hidden", marginBottom: "4px" }}>
              <div style={{ width: `${Math.min(100, item.before)}%`, background: "#64748b", height: "100%" }} />
            </div>
            <div style={{ background: "#0b1020", borderRadius: "6px", height: "10px", overflow: "hidden" }}>
              <div style={{ width: `${Math.min(100, item.after)}%`, background: "#34d399", height: "100%" }} />
            </div>
          </div>
        ))}
      </div>

      <div className="card">
        <h3>Iterative Quality Convergence Q(S)</h3>
        <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "160px", background: "#0b1020", borderRadius: "8px" }}>
          <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="#27345a" strokeWidth="1" />
          <line x1={pad} y1={pad} x2={pad} y2={height - pad} stroke="#27345a" strokeWidth="1" />
          <polyline fill="none" stroke="#38bdf8" strokeWidth="3" points={polylinePoints} />
          {pts.map((val, idx) => {
            const x = pad + (idx / Math.max(1, pts.length - 1)) * (width - pad * 2);
            const y = height - pad - Math.max(0, Math.min(1, val)) * (height - pad * 2);
            return <circle key={idx} cx={x} cy={y} r="4.5" fill="#34d399" />;
          })}
        </svg>
        <p className="muted" style={{ fontSize: "0.82rem", marginBottom: 0 }}>
          Trajectory points: {pts.map((v) => v.toFixed(3)).join(" → ")}
        </p>
      </div>
    </div>
  );
}
