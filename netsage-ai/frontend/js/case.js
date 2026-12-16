/**
 * NetSage AI - handles both index.html (case list) and case.html (case detail).
 * Detects which page it's on by checking for expected DOM elements.
 */

function getQueryParam(name) {
  return new URLSearchParams(window.location.search).get(name);
}

// ---------- index.html: case list ----------
async function initCaseList() {
  const listEl = document.getElementById("case-list");
  const categoryFilter = document.getElementById("category-filter");
  const severityFilter = document.getElementById("severity-filter");

  async function render() {
    listEl.textContent = "Loading…";
    try {
      const params = {};
      if (categoryFilter.value) params.category = categoryFilter.value;
      if (severityFilter.value) params.severity = severityFilter.value;
      const cases = await NetSageAPI.listCases(params);

      if (cases.length === 0) {
        listEl.innerHTML = `
          <div class="card">
            <div class="empty-state">
              <div class="empty-icon">📭</div>
              <p><strong>No cases in the database yet.</strong></p>
              <p>Run <code>python seed_database.py</code> from the project root
                 (or use <code>start.sh</code> / <code>start.bat</code>, which
                 does this automatically), then refresh this page.</p>
            </div>
          </div>`;
        return;
      }

      // Populate category filter options once
      if (categoryFilter.options.length <= 1) {
        const categories = [...new Set(cases.map((c) => c.category))].sort();
        for (const c of categories) {
          const opt = document.createElement("option");
          opt.value = c; opt.textContent = c;
          categoryFilter.appendChild(opt);
        }
      }

      listEl.innerHTML = cases
        .map(
          (c) => `
        <a href="case.html?case_id=${c.case_id}" class="case-card sev-${c.severity.toLowerCase()}">
          <div class="case-title">${c.case_id} — ${c.title}</div>
          <div>
            <span class="badge">${c.category}</span>
            <span class="badge sev-${c.severity.toLowerCase()}">${c.severity}</span>
            <span class="badge">${c.osi_layer}</span>
          </div>
        </a>`
        )
        .join("");
    } catch (err) {
      listEl.innerHTML = `
        <div class="card">
          <div class="empty-state">
            <div class="empty-icon">⚠️</div>
            <p><strong>Couldn't load cases.</strong></p>
            <p>${err.message}</p>
            <p>Make sure the backend server is running and you're viewing this
               page at <code>http://localhost:8000</code>.</p>
          </div>
        </div>`;
    }
  }

  categoryFilter.addEventListener("change", render);
  severityFilter.addEventListener("change", render);
  render();
}

// ---------- case.html: case detail + pipeline ----------
let currentCase = null;
let currentDiagnosisId = null;

async function initCaseDetail() {
  const caseId = getQueryParam("case_id");
  if (!caseId) {
    document.getElementById("case-detail").textContent = "No case_id given in URL.";
    return;
  }

  try {
    currentCase = await NetSageAPI.getCase(caseId);
  } catch (err) {
    document.getElementById("case-detail").textContent = `Error: ${err.message}`;
    return;
  }

  document.getElementById("case-detail").innerHTML =
    `<h2 class="page-title">${currentCase.case_id} — ${currentCase.title}</h2>
     <div style="margin-bottom:20px;">
       <span class="badge">${currentCase.category}</span>
       <span class="badge sev-${currentCase.severity.toLowerCase()}">${currentCase.severity}</span>
       <span class="badge">${currentCase.osi_layer}</span>
     </div>`;
  document.getElementById("symptom").textContent = currentCase.symptom;
  document.getElementById("topology").textContent = currentCase.topology;
  document.getElementById("show-output").textContent = currentCase.show_output;

  document.getElementById("run-rules-btn").addEventListener("click", async () => {
    const el = document.getElementById("rule-results");
    el.textContent = "Running…";
    const result = await NetSageAPI.runRuleCheck(caseId);
    el.innerHTML = result.results
      .map(
        (r) => `<div><span class="badge ${r.status.toLowerCase()}">${r.status}</span>
          <strong>${r.rule}</strong> — ${r.message} <em>(${r.evidence})</em></div>`
      )
      .join("");
  });

  document.getElementById("run-ai-btn").addEventListener("click", async () => {
    const el = document.getElementById("ai-diagnosis");
    el.textContent = "Running…";
    const diagnosis = await NetSageAPI.runDiagnosis(caseId);
    currentDiagnosisId = diagnosis.id;
    const ai = JSON.parse(diagnosis.ai_response);
    const confColor = ai.confidence >= 70 ? "var(--ok)" : ai.confidence >= 40 ? "var(--warn)" : "var(--fail)";
    el.innerHTML = `
      <p><strong>Root cause:</strong> ${ai.root_cause}</p>
      <div style="margin:10px 0;">
        <strong>Confidence: ${ai.confidence}%</strong>
        <div class="bar-track" style="max-width:300px;margin-top:4px;">
          <div class="bar-fill" style="width:${ai.confidence}%;background:${confColor};"></div>
        </div>
      </div>
      <p><strong>OSI layer:</strong> ${ai.osi_layer}</p>
      <p><strong>Evidence:</strong> ${ai.evidence.join("; ") || "none"}</p>
      <p><strong>Next command:</strong> <code>${ai.next_command}</code></p>
      <p><strong>Fix steps:</strong> ${ai.fix_steps.join("; ")}</p>
      <p><strong>Verification:</strong> ${ai.verification_steps.join("; ")}</p>
      <p style="color:var(--muted);font-size:13px;">Provider: ${diagnosis.ai_provider}</p>`;
    document.getElementById("review-section").hidden = false;
  });

  document.getElementById("accept-btn").addEventListener("click", () => submitReview("accepted"));
  document.getElementById("edit-btn").addEventListener("click", () => {
    const corrected = prompt("Enter corrected diagnosis (JSON):");
    if (corrected) submitReview("edited", corrected);
  });
  document.getElementById("reject-btn").addEventListener("click", () => {
    const reason = prompt("Reason for rejection:");
    if (reason) submitReview("rejected", null, reason);
  });
}

async function submitReview(decision, correctedResponse = null, reason = null) {
  if (!currentDiagnosisId) return;
  const el = document.getElementById("review-result");
  try {
    const review = await NetSageAPI.submitReview({
      diagnosis_id: currentDiagnosisId,
      decision,
      corrected_response: correctedResponse,
      reason: reason || (decision === "accepted" ? "Diagnosis matches evidence." : null),
    });
    el.innerHTML = `<span class="badge ${review.decision}">${review.decision.toUpperCase()}</span> logged at ${review.created_at}`;
  } catch (err) {
    el.textContent = `Error: ${err.message}`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if (document.getElementById("case-list")) initCaseList();
  if (document.getElementById("case-detail")) initCaseDetail();
});
