/**
 * NetSage AI - shared API client.
 * All pages call these functions instead of hand-rolling fetch() calls.
 */
const API_BASE = "/api";

if (window.location.protocol === "file:") {
  // Opening index.html directly (double-clicking the file) can't reach the
  // API - fetch("/api/...") has nowhere to resolve to. Fail loudly and
  // clearly instead of a silent/cryptic "Failed to fetch" error.
  document.addEventListener("DOMContentLoaded", () => {
    document.body.innerHTML =
      '<div style="max-width:640px;margin:80px auto;padding:24px;' +
      'font-family:-apple-system,sans-serif;background:#121b2e;color:#e6edf7;' +
      'border-radius:10px;border:1px solid #223049;">' +
      "<h2 style=\"color:#f5a524;margin-top:0;\">This page needs the server running</h2>" +
      "<p>You've opened this HTML file directly. NetSage AI needs to be served " +
      "by its backend, not opened as a local file.</p>" +
      "<p><strong>Run <code>start.sh</code> (Mac/Linux) or " +
      "<code>start.bat</code> (Windows)</strong> from the project folder, " +
      "then open <a href=\"http://localhost:8000\" style=\"color:#2dd4ee;\">" +
      "http://localhost:8000</a> in your browser - not this file.</p>" +
      "</div>";
  });
}

async function apiGet(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`GET ${path} failed: ${res.status}`);
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail || `POST ${path} failed: ${res.status}`);
  }
  return res.json();
}

const NetSageAPI = {
  listCases: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return apiGet(`/cases${qs ? "?" + qs : ""}`);
  },
  getCase: (caseId) => apiGet(`/cases/${caseId}`),
  runRuleCheck: (caseId) => apiPost(`/rules/check/${caseId}`),
  runDiagnosis: (caseId) => apiPost(`/diagnose/${caseId}`),
  runCustomDiagnosis: (payload) => apiPost(`/custom-diagnosis`, payload),
  submitReview: (payload) => apiPost(`/reviews`, payload),
  listReviews: () => apiGet(`/reviews`),
  getDashboard: () => apiGet(`/dashboard`),
  getResponsibleAI: () => apiGet(`/responsible-ai`),
};
