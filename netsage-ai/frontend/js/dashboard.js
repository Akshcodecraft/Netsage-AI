function renderBarChart(container, data, options = {}) {
  const entries = Object.entries(data);
  if (entries.length === 0) {
    container.innerHTML = `<div class="empty-state">No data yet.</div>`;
    return;
  }
  const max = Math.max(...entries.map(([, v]) => v), 1);
  const barClass = options.severityColors ? null : "cat";

  container.innerHTML = entries
    .sort((a, b) => b[1] - a[1])
    .map(([label, value]) => {
      const pct = Math.round((value / max) * 100);
      const cls = options.severityColors ? `sev-${label.toLowerCase()}` : barClass;
      return `
        <div class="bar-row">
          <div class="bar-label">${label}</div>
          <div class="bar-track">
            <div class="bar-fill ${cls}" style="width:${pct}%">
              <span>${value}</span>
            </div>
          </div>
        </div>`;
    })
    .join("");
}

async function initDashboard() {
  const statGrid = document.getElementById("stat-grid");
  try {
    const metrics = await NetSageAPI.getDashboard();

    if (metrics.total_cases === 0) {
      statGrid.innerHTML = `
        <div class="card" style="grid-column: 1 / -1;">
          <div class="empty-state">
            <div class="empty-icon">📭</div>
            <p><strong>No cases in the database yet.</strong></p>
            <p>Run <code>python seed_database.py</code> from the project root
               (or just use <code>start.sh</code> / <code>start.bat</code>,
               which does this automatically), then refresh this page.</p>
          </div>
        </div>`;
      document.getElementById("issue-distribution").innerHTML = `<div class="empty-state">No data yet.</div>`;
      document.getElementById("severity-distribution").innerHTML = `<div class="empty-state">No data yet.</div>`;
    } else {
      statGrid.innerHTML = `
        <div class="stat-card"><div class="stat-value">${metrics.total_cases}</div><div class="stat-label">Total Cases</div></div>
        <div class="stat-card"><div class="stat-value">${metrics.reviewed_cases}</div><div class="stat-label">Reviewed</div></div>
        <div class="stat-card"><div class="stat-value">${metrics.accepted}</div><div class="stat-label">Accepted</div></div>
        <div class="stat-card"><div class="stat-value">${metrics.edited}</div><div class="stat-label">Edited</div></div>
        <div class="stat-card"><div class="stat-value">${metrics.rejected}</div><div class="stat-label">Rejected</div></div>
        <div class="stat-card highlight"><div class="stat-value">${metrics.agreement_rate}%</div><div class="stat-label">AI-Human Agreement</div></div>`;

      renderBarChart(document.getElementById("issue-distribution"), metrics.issue_distribution);
      renderBarChart(document.getElementById("severity-distribution"), metrics.severity_distribution, { severityColors: true });
    }
  } catch (err) {
    statGrid.innerHTML = `<div class="card" style="grid-column: 1 / -1;">
      <div class="empty-state">
        <div class="empty-icon">⚠️</div>
        <p><strong>Couldn't load dashboard data.</strong></p>
        <p>${err.message}</p>
        <p>Make sure the backend server is running and you're viewing this
           page at <code>http://localhost:8000</code>.</p>
      </div></div>`;
  }

  try {
    const { entries, note } = await NetSageAPI.getResponsibleAI();
    const el = document.getElementById("responsible-ai-log");
    if (!entries || entries.length === 0) {
      el.innerHTML = `<div class="empty-state">${note || "No entries yet."}</div>`;
      return;
    }
    el.innerHTML = entries
      .map(
        (e) => `<div class="card" style="margin-bottom:10px;">
          <strong>${e.case_id || ""}</strong><br/>
          <span style="color:var(--muted)">AI said:</span> ${e.ai_diagnosis || ""}<br/>
          <span style="color:var(--muted)">Human correction:</span> ${e.human_correction || ""}<br/>
          <span style="color:var(--muted)">Reason:</span> ${e.reason || ""}</div>`
      )
      .join("");
  } catch (err) {
    document.getElementById("responsible-ai-log").innerHTML = `<div class="empty-state">Error: ${err.message}</div>`;
  }
}

document.addEventListener("DOMContentLoaded", initDashboard);
