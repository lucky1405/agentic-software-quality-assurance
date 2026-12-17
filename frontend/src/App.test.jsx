import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";

describe("ASQA Dashboard App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders workspace header and submits inline QA analysis", async () => {
    const mockAnalysisResponse = {
      analysis_id: "qa_test123",
      repo_name: "sample-qa-service",
      status: "completed",
      summary: {
        initial_defect_count: 3,
        remaining_defect_count: 0,
        patches_generated: 3,
        patches_accepted: 3,
        initial_quality_score: 0.512,
        final_quality_score: 0.892,
        initial_test_pass_rate: 0.25,
        final_test_pass_rate: 1.0,
      },
      defects: [
        {
          id: "def_1",
          file_path: "service/metrics.py",
          line_start: 2,
          severity: "high",
          rule_id: "ASQA-B001",
          message: "Unguarded division by len(values)",
          code_snippet: "return sum(values) / len(values)",
          root_cause: {
            fault_type: "ArithmeticBoundaryFault",
            hypothesis: "Unvalidated divisor reaches division operation.",
          },
        },
      ],
      patches: [
        {
          id: "pat_1",
          file_path: "service/metrics.py",
          rule_id: "ASQA-B001",
          validation_status: "accepted",
          quality_delta: 0.145,
          diff_text: "--- a/service/metrics.py\n+++ b/service/metrics.py",
        },
      ],
      traces: [
        {
          step_order: 1,
          agent_name: "RepositoryIngestionAgent",
          status: "completed",
          duration_ms: 1.5,
          output_summary: "Ingested 1 source files",
        },
      ],
      generated_tests: {},
      initial_metrics: { aggregate: { composite_quality_score: 0.512, maintainability_index: 72, cyclomatic_complexity: 2, halstead_volume: 45, defect_density: 250, test_pass_rate: 0.25 } },
      final_metrics: { aggregate: { composite_quality_score: 0.892, maintainability_index: 78, cyclomatic_complexity: 2.3, halstead_volume: 55, defect_density: 0, test_pass_rate: 1.0 } },
      optimization: { trajectory: [0.512, 0.892] },
    };

    global.fetch = vi.fn((url) => {
      if (url.endsWith("/health")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ status: "ok", app_name: "ASQA", version: "1.0.0" }),
        });
      }
      if (url.endsWith("/analyses")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ items: [], total: 0 }),
        });
      }
      if (url.endsWith("/experiments")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ items: [], saved_results: {} }),
        });
      }
      if (url.endsWith("/analyze/inline")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(mockAnalysisResponse),
        });
      }
      return Promise.reject(new Error(`Unexpected URL: ${url}`));
    });

    render(<App />);

    expect(screen.getByText(/Agentic Software Quality Assurance/i)).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByTestId("backend-status")).toHaveTextContent("API Online");
    });

    fireEvent.click(screen.getByRole("button", { name: /Run Multi-Agent QA/i }));

    await waitFor(() => {
      expect(screen.getByText(/RepositoryIngestionAgent/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/ASQA-B001 · service\/metrics.py:2/i)).toBeInTheDocument();
    expect(screen.getByText(/0.892/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Quality Metrics/i }));
    expect(screen.getByText(/Iterative Quality Convergence/i)).toBeInTheDocument();
  });

  it("renders Experiments & History tab with saved benchmark tables", async () => {
    global.fetch = vi.fn((url) => {
      if (url.endsWith("/health")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ status: "ok", app_name: "ASQA", version: "1.0.0" }),
        });
      }
      if (url.endsWith("/analyses")) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve({ items: [], total: 0 }),
        });
      }
      if (url.endsWith("/experiments")) {
        return Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              items: [],
              saved_results: {
                baseline_comparison: {
                  systems: [
                    {
                      system: "ASQA Full Multi-Agent Framework",
                      avg_initial_quality: 0.5336,
                      avg_final_quality: 0.7862,
                      avg_quality_gain: 0.2526,
                      avg_final_test_pass_rate: 0.8001,
                      defect_resolution_rate: 1.0,
                    },
                  ],
                },
                ablation_study: {
                  variants: [
                    {
                      variant: "Full ASQA (6 Agents)",
                      avg_final_quality: 0.7862,
                      avg_quality_gain: 0.2526,
                      avg_final_test_pass_rate: 0.8001,
                      defect_resolution_rate: 1.0,
                    },
                  ],
                },
              },
            }),
        });
      }
      return Promise.reject(new Error(`Unexpected URL: ${url}`));
    });

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /Experiments & History/i }));

    await waitFor(() => {
      expect(screen.getByText(/ASQA Full Multi-Agent Framework/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Full ASQA \(6 Agents\)/i)).toBeInTheDocument();
  });
});
