"use strict";

function escapeHtml(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function buildEndorsementsList(endorsements) {
  if (!endorsements || endorsements.length === 0) {
    return '<p class="no-endorsements">No endorsements listed.</p>';
  }
  const items = endorsements
    .map(
      (e) =>
        `<li>
          <span class="endorsement-name">${escapeHtml(e.name)}</span>
          ${e.affiliation ? `<br><span class="endorsement-affil">${escapeHtml(e.affiliation)}</span>` : ""}
        </li>`
    )
    .join("");
  return `<ul class="endorsements-list">${items}</ul>`;
}

function buildSourcesList(sources) {
  if (!sources || sources.length === 0) {
    return '<p class="no-sources">No sources retrieved.</p>';
  }
  const items = sources
    .map(
      (url) =>
        `<li><a class="source-link" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(url)}</a></li>`
    )
    .join("");
  return `<ul class="sources-list">${items}</ul>`;
}

function buildCandidateCard(c) {
  const confidence = c.confidence || "low";
  const confLabel =
    confidence === "high" ? "High confidence" : confidence === "medium" ? "Medium confidence" : "Low confidence";

  const caveatsHtml =
    confidence === "low" && c.caveats
      ? `<div class="caveats-notice" role="alert">${escapeHtml(c.caveats)}</div>`
      : "";

  const philosophy = c.judicial_philosophy || {};
  const philosophyHtml = `
    <div class="philosophy-grid">
      <div class="philosophy-item">
        <div class="philosophy-label">Progressive indicators</div>
        <div class="philosophy-text">${escapeHtml(philosophy.progressive || "Insufficient information")}</div>
      </div>
      <div class="philosophy-item">
        <div class="philosophy-label">Conservative indicators</div>
        <div class="philosophy-text">${escapeHtml(philosophy.conservative || "Insufficient information")}</div>
      </div>
      <div class="philosophy-item">
        <div class="philosophy-label">Neutral / nonpartisan</div>
        <div class="philosophy-text">${escapeHtml(philosophy.neutral || "Insufficient information")}</div>
      </div>
    </div>`;

  const tabs = [
    { id: "summary", label: "Summary" },
    { id: "philosophy", label: "Judicial Philosophy" },
    { id: "endorsements", label: "Endorsements" },
    { id: "sources", label: "Sources" },
  ];

  const tabButtonsHtml = tabs
    .map(
      (t, i) =>
        `<button class="tab-btn${i === 0 ? " active" : ""}"
           data-panel="${escapeHtml(t.id)}"
           role="tab"
           aria-selected="${i === 0 ? "true" : "false"}">${escapeHtml(t.label)}</button>`
    )
    .join("");

  const tabPanelsHtml = `
    <div class="tab-panel active" data-panel="summary" role="tabpanel">
      <p class="summary-text">${escapeHtml(c.summary)}</p>
    </div>
    <div class="tab-panel" data-panel="philosophy" role="tabpanel">
      ${philosophyHtml}
    </div>
    <div class="tab-panel" data-panel="endorsements" role="tabpanel">
      ${buildEndorsementsList(c.endorsements)}
    </div>
    <div class="tab-panel" data-panel="sources" role="tabpanel">
      ${buildSourcesList(c.sources_used)}
    </div>`;

  const card = document.createElement("article");
  card.className = "candidate-card";
  card.innerHTML = `
    <div class="card-header">
      <div>
        <h3>${escapeHtml(c.name)}</h3>
        ${c.current_role ? `<div class="current-role">${escapeHtml(c.current_role)}</div>` : ""}
      </div>
      <span class="confidence-badge confidence-${escapeHtml(confidence)}">${escapeHtml(confLabel)}</span>
    </div>
    ${caveatsHtml}
    <div class="tab-buttons" role="tablist">${tabButtonsHtml}</div>
    ${tabPanelsHtml}`;

  // Tab switching via event delegation
  const tabButtons = card.querySelector(".tab-buttons");
  tabButtons.addEventListener("click", (e) => {
    const btn = e.target.closest(".tab-btn");
    if (!btn) return;
    const panelId = btn.dataset.panel;

    tabButtons.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.toggle("active", b === btn);
      b.setAttribute("aria-selected", b === btn ? "true" : "false");
    });

    card.querySelectorAll(".tab-panel").forEach((p) => {
      p.classList.toggle("active", p.dataset.panel === panelId);
    });
  });

  return card;
}

function renderGuide(data) {
  const titleEl = document.getElementById("election-title");
  const countyEl = document.getElementById("county-label");
  const generatedEl = document.getElementById("generated-at");
  const guideContent = document.getElementById("guide-content");

  if (data.election) titleEl.textContent = data.election;
  if (data.county) countyEl.textContent = `${data.county} County — ${data.year || ""}`;

  if (data.generated_at) {
    try {
      const d = new Date(data.generated_at);
      generatedEl.textContent = d.toLocaleString(undefined, {
        dateStyle: "medium",
        timeStyle: "short",
      });
    } catch {
      generatedEl.textContent = data.generated_at;
    }
  }

  // Group candidates by office using Map (preserves insertion order)
  const byOffice = new Map();
  (data.candidates || []).forEach((c) => {
    const office = c.office || "Unknown Office";
    if (!byOffice.has(office)) byOffice.set(office, []);
    byOffice.get(office).push(c);
  });

  byOffice.forEach((candidates, office) => {
    const section = document.createElement("section");
    section.className = "race-section";

    const title = document.createElement("h2");
    title.className = "race-title";
    title.textContent = office;
    section.appendChild(title);

    candidates.forEach((c) => section.appendChild(buildCandidateCard(c)));
    guideContent.appendChild(section);
  });

  document.getElementById("loading-state").classList.add("hidden");
  guideContent.classList.remove("hidden");
}

document.addEventListener("DOMContentLoaded", () => {
  fetch("./data/candidates.json")
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => renderGuide(data))
    .catch((err) => {
      console.error("Failed to load candidate data:", err);
      document.getElementById("loading-state").classList.add("hidden");
      document.getElementById("error-state").classList.remove("hidden");
    });
});
