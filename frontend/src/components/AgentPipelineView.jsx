import React from "react";

export default function AgentPipelineView({ traces = [] }) {
  if (!traces.length) {
    return (
      <div className="card">
        <h3>Multi-Agent Execution Trace</h3>
        <p className="muted">No pipeline trace available yet. Run an analysis in the QA Workspace tab.</p>
      </div>
    );
  }

  return (
    <div className="card">
      <h3>Multi-Agent Execution Trace</h3>
      <table>
        <thead>
          <tr>
            <th>Step</th>
            <th>Agent</th>
            <th>Status</th>
            <th>Duration</th>
            <th>Output Summary</th>
          </tr>
        </thead>
        <tbody>
          {traces.map((t) => (
            <tr key={`${t.step_order}-${t.agent_name}`}>
              <td>#{t.step_order}</td>
              <td><strong>{t.agent_name}</strong></td>
              <td>
                <span className={`badge ${t.status}`}>{t.status}</span>
              </td>
              <td>{Number(t.duration_ms).toFixed(1)} ms</td>
              <td>{t.output_summary}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
