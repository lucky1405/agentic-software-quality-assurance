const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const payload = await response.json();
      if (payload?.detail) detail = payload.detail;
    } catch {
      // keep default message
    }
    throw new Error(detail);
  }
  return response.json();
}

export function fetchHealth() {
  return requestJson("/health");
}

export function analyzeInline(payload) {
  return requestJson("/analyze/inline", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function analyzePath(payload) {
  return requestJson("/analyze/path", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchAnalyses() {
  return requestJson("/analyses");
}

export function fetchAnalysisDetail(id) {
  return requestJson(`/analyses/${id}`);
}

export function fetchExperiments() {
  return requestJson("/experiments");
}
