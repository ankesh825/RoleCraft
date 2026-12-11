import {
  apiFetch,
  downloadBlob,
  escapeHtml,
  formatDate,
  getSavedTheme,
  getToken,
  scoreBadgeClass,
  setTheme,
  setToken,
  showToast,
} from "./api.js";
import { renderBuilderView } from "./builder.js";
import { renderCategoryBars, renderScoreRing, renderTrendChart } from "./charts.js";
import {
  renderApplicationsView,
  renderCoverLetterView,
  renderDownloadsView,
  renderInterviewView,
  renderPortfolioView,
  renderProfileReviewView,
  renderUserProfileView,
} from "./modules.js";

const appState = {
  user: null,
  aiStatus: null,
  roles: ["Software Engineer"],
  analyses: [],
  activeAnalysis: null,
  dashboard: null,
  currentView: "dashboard",
};

const VIEW_META = {
  dashboard: {
    title: "Career Intelligence Dashboard",
    subtitle: "Real-time overview of your analyzed resumes, ATS breakdowns, and next actions",
  },
  analyzer: {
    title: "AI Resume Analyzer",
    subtitle: "Drag-and-drop PDF, DOCX, or TXT resumes for structured parsing and transparent scoring",
  },
  jd: {
    title: "Job Description Intelligence",
    subtitle: "Extract required vs. preferred skills from pasted or uploaded JDs and measure alignment",
  },
  studio: {
    title: "AI Resume Improvement Studio",
    subtitle: "Truthful bullet rewriting, summary refinement, and before/after comparisons",
  },
  builder: {
    title: "AI Resume Builder",
    subtitle: "9 customizable templates with live A4 preview, PDF export, and print formatting",
  },
  "cover-letters": {
    title: "Cover Letter Generator",
    subtitle: "Generate job-specific cover letters from verified resume facts and export to PDF",
  },
  portfolio: {
    title: "Portfolio Generator",
    subtitle: "Build a responsive personal portfolio from your verified resume and export HTML",
  },
  interview: {
    title: "AI Interview Assistant",
    subtitle: "Practice resume-grounded technical & HR questions with evaluated feedback and prep plans",
  },
  applications: {
    title: "Job Application Tracker",
    subtitle: "Manage saved roles, status pipelines, interview dates, and follow-up reminders",
  },
  "profile-review": {
    title: "LinkedIn & GitHub Review",
    subtitle: "Audit public GitHub repositories and pasted LinkedIn profiles for presentation improvements",
  },
  "skills-gap": {
    title: "Skills Gap & Career Roadmap",
    subtitle: "Identify technical & soft skill gaps, recommended projects, and curated learning paths",
  },
  career: {
    title: "Career Recommendation Engine",
    subtitle: "Discover roles aligned with your verified skills, missing qualifications, and project ideas",
  },
  downloads: {
    title: "Download Center",
    subtitle: "Access and export all your ATS reports, built resume PDFs, cover letters, and portfolios",
  },
  profile: {
    title: "Profile & Security",
    subtitle: "Manage account preferences, default career level, and password security",
  },
};

function applyThemeUI(theme) {
  const active = setTheme(theme);
  const label = active === "dark" ? "Light Mode" : "Dark Mode";
  const appToggle = document.getElementById("app-theme-toggle");
  const landToggle = document.getElementById("landing-theme-toggle");
  if (appToggle) appToggle.textContent = label;
  if (landToggle) landToggle.textContent = label;
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "dark";
  applyThemeUI(current === "dark" ? "light" : "dark");
}

function renderSkeleton(container) {
  container.innerHTML = `
    <div class="stack-md">
      <div class="grid-4">
        <div class="skeleton" style="height:96px;"></div>
        <div class="skeleton" style="height:96px;"></div>
        <div class="skeleton" style="height:96px;"></div>
        <div class="skeleton" style="height:96px;"></div>
      </div>
      <div class="skeleton" style="height:260px;"></div>
    </div>
  `;
}

function switchView(viewName) {
  appState.currentView = viewName;
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  document.querySelectorAll(".view-section").forEach((sec) => {
    const active = sec.id === `view-${viewName}`;
    sec.classList.toggle("hidden", !active);
    sec.classList.toggle("active", active);
  });
  const meta = VIEW_META[viewName] || VIEW_META.dashboard;
  document.getElementById("page-title").textContent = meta.title;
  document.getElementById("page-subtitle").textContent = meta.subtitle;
  document.getElementById("sidebar")?.classList.remove("open");

  loadActiveView(viewName);
}

async function loadActiveView(viewName) {
  const el = document.getElementById(`view-${viewName}`);
  if (!el) return;

  if (viewName === "dashboard") {
    await renderDashboard(el);
  } else if (viewName === "analyzer") {
    await renderAnalyzer(el);
  } else if (viewName === "jd") {
    await renderJDView(el);
  } else if (viewName === "studio") {
    renderStudioView(el);
  } else if (viewName === "builder") {
    await renderBuilderView(el, () => appState.activeAnalysis || (appState.dashboard && appState.dashboard.latest_analysis));
  } else if (viewName === "cover-letters") {
    await renderCoverLetterView(el, appState);
  } else if (viewName === "portfolio") {
    await renderPortfolioView(el, appState);
  } else if (viewName === "interview") {
    await renderInterviewView(el, appState);
  } else if (viewName === "applications") {
    await renderApplicationsView(el);
  } else if (viewName === "profile-review") {
    await renderProfileReviewView(el, appState);
  } else if (viewName === "skills-gap") {
    await renderSkillsGapView(el);
  } else if (viewName === "career") {
    await renderCareerView(el);
  } else if (viewName === "downloads") {
    await renderDownloadsView(el);
  } else if (viewName === "profile") {
    renderUserProfileView(el, appState, (updatedUser) => {
      appState.user = updatedUser;
      showAppView();
    });
  }
}

/* ---------------- DASHBOARD ---------------- */
async function renderDashboard(container) {
  renderSkeleton(container);
  try {
    const data = await apiFetch("/api/career/dashboard");
    appState.dashboard = data;
    appState.analyses = data.recent_analyses || [];
    if (!appState.activeAnalysis && data.latest_analysis) {
      appState.activeAnalysis = data.latest_analysis;
    }

    const k = data.kpis;
    container.innerHTML = `
      <div class="stack-md">
        <div class="grid-4">
          <div class="kpi-card">
            <div class="kpi-label">Resumes Analyzed</div>
            <div class="kpi-value">${k.total_resumes_analyzed}</div>
            <div class="kpi-meta">${k.jd_matches_count} JD matches • ${k.saved_drafts_count} drafts</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Latest ATS Score</div>
            <div class="kpi-value">${k.latest_ats_score !== null ? `${k.latest_ats_score}/100` : "—"}</div>
            <div class="kpi-meta">${k.improvement_delta !== null ? `Change vs. first: ${k.improvement_delta >= 0 ? "+" : ""}${k.improvement_delta} pts` : "Upload resume to measure"}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Resume Quality Score</div>
            <div class="kpi-value">${k.latest_quality_score !== null ? `${k.latest_quality_score}/100` : "—"}</div>
            <div class="kpi-meta">Structure, clarity & impact</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Skills Detected / Missing</div>
            <div class="kpi-value">${k.detected_skills_count} <span class="muted" style="font-size:1rem;">/ ${k.missing_skills_count}</span></div>
            <div class="kpi-meta">${k.completed_skills_count} skills marked completed</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="card-header">
              <div class="card-title">Score Progression</div>
              <span class="subtle">Last ${data.score_history.length} analyses</span>
            </div>
            ${renderTrendChart(data.score_history)}
          </div>
          <div class="card">
            <div class="card-header">
              <div class="card-title">Detected Skills by Category</div>
              <span class="subtle">Latest resume</span>
            </div>
            ${renderCategoryBars(data.skill_category_distribution)}
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="card-header">
              <div class="card-title">Skills Snapshot (Latest)</div>
              <button id="dash-go-gap" class="btn btn-ghost btn-sm" type="button">Open Gap Analyzer</button>
            </div>
            ${data.detected_skills.length ? `
              <div class="stack-sm">
                <div>
                  <div class="subtle" style="margin-bottom:6px;">Detected Skills</div>
                  <div class="row-wrap">${data.detected_skills.map((s) => `<span class="badge badge-success">${escapeHtml(s)}</span>`).join("")}</div>
                </div>
                <div>
                  <div class="subtle" style="margin-bottom:6px;">Missing Required Skills</div>
                  <div class="row-wrap">
                    ${data.missing_skills.length
                      ? data.missing_skills.map((s) => `<span class="badge badge-warning">${escapeHtml(s)}</span>`).join("")
                      : `<span class="badge badge-accent">No missing required skills for target role</span>`}
                  </div>
                </div>
              </div>
            ` : `<div class="subtle">Upload a resume to inspect detected and missing skills.</div>`}
          </div>

          <div class="card">
            <div class="card-header">
              <div class="card-title">Recommended Next Actions</div>
            </div>
            <ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:8px;font-size:0.875rem;color:var(--text-muted);">
              ${data.next_actions.map((a) => `<li>${escapeHtml(a)}</li>`).join("")}
            </ul>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div class="card-title">Recent Resume Analyses & Version History</div>
            <div class="row-wrap">
              <input id="dash-search-resumes" placeholder="Search filename or role..." style="width:200px;" />
              <button id="dash-upload-cta" class="btn btn-primary btn-sm" type="button">Analyze New Resume</button>
            </div>
          </div>
          ${data.recent_analyses.length ? `
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Document</th>
                    <th>Version</th>
                    <th>Target Role</th>
                    <th>ATS Score</th>
                    <th>Quality</th>
                    <th>Date</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody id="dash-analyses-tbody">
                  ${data.recent_analyses.map((item) => `
                    <tr>
                      <td><strong>${escapeHtml(item.filename)}</strong></td>
                      <td><span class="badge">${escapeHtml(item.version_label || "v1")}</span></td>
                      <td>${escapeHtml(item.target_role)}</td>
                      <td><span class="badge ${scoreBadgeClass(item.ats_score)}">${item.ats_score}/100</span></td>
                      <td>${item.quality_score}/100</td>
                      <td class="subtle">${formatDate(item.created_at)}</td>
                      <td>
                        <div class="row-wrap">
                          <button class="btn btn-secondary btn-sm" data-view-analysis="${escapeHtml(item.id)}" type="button">Inspect</button>
                          <button class="btn btn-danger btn-sm" data-del-analysis="${escapeHtml(item.id)}" type="button">Delete</button>
                        </div>
                      </td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          ` : `
            <div class="empty-state">
              <h3>No resumes analyzed yet</h3>
              <p>Upload a PDF or DOCX resume to receive an explainable ATS breakdown, grammar diagnostics, and career roadmap.</p>
              <button id="empty-upload-btn" class="btn btn-primary" type="button">Upload Your First Resume</button>
            </div>
          `}
        </div>

        ${data.recent_jd_matches.length ? `
          <div class="card">
            <div class="card-header">
              <div class="card-title">Recent Job Description Matches</div>
              <button id="dash-go-jd" class="btn btn-ghost btn-sm" type="button">Compare New JD</button>
            </div>
            <div class="table-wrap">
              <table>
                <thead>
                  <tr><th>Job Title</th><th>Company</th><th>Alignment Score</th><th>Date</th></tr>
                </thead>
                <tbody>
                  ${data.recent_jd_matches.map((m) => `
                    <tr>
                      <td><strong>${escapeHtml(m.job_title)}</strong></td>
                      <td>${escapeHtml(m.company)}</td>
                      <td><span class="badge ${scoreBadgeClass(m.match_score)}">${m.match_score}/100</span></td>
                      <td class="subtle">${formatDate(m.created_at)}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>
        ` : ""}
      </div>
    `;

    document.getElementById("dash-upload-cta")?.addEventListener("click", () => switchView("analyzer"));
    document.getElementById("empty-upload-btn")?.addEventListener("click", () => switchView("analyzer"));
    document.getElementById("dash-go-gap")?.addEventListener("click", () => switchView("skills-gap"));
    document.getElementById("dash-go-jd")?.addEventListener("click", () => switchView("jd"));
    document.getElementById("dash-search-resumes")?.addEventListener("input", async (e) => {
      const q = e.target.value;
      const res = await apiFetch(`/api/resumes?search=${encodeURIComponent(q)}`);
      const tbody = document.getElementById("dash-analyses-tbody");
      if (!tbody) return;
      tbody.innerHTML = (res.items || []).map((item) => `
        <tr>
          <td><strong>${escapeHtml(item.filename)}</strong></td>
          <td><span class="badge">${escapeHtml(item.version_label || "v1")}</span></td>
          <td>${escapeHtml(item.target_role)}</td>
          <td><span class="badge ${scoreBadgeClass(item.ats_score)}">${item.ats_score}/100</span></td>
          <td>${item.quality_score}/100</td>
          <td class="subtle">${formatDate(item.created_at)}</td>
          <td>
            <div class="row-wrap">
              <button class="btn btn-secondary btn-sm" data-view-analysis="${escapeHtml(item.id)}" type="button">Inspect</button>
              <button class="btn btn-danger btn-sm" data-del-analysis="${escapeHtml(item.id)}" type="button">Delete</button>
            </div>
          </td>
        </tr>
      `).join("");
      tbody.querySelectorAll("[data-view-analysis]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          appState.activeAnalysis = await apiFetch(`/api/resumes/${btn.dataset.viewAnalysis}`);
          switchView("analyzer");
        });
      });
      tbody.querySelectorAll("[data-del-analysis]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          await apiFetch(`/api/resumes/${btn.dataset.delAnalysis}`, { method: "DELETE" });
          await renderDashboard(container);
        });
      });
    });

    container.querySelectorAll("[data-view-analysis]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          appState.activeAnalysis = await apiFetch(`/api/resumes/${btn.dataset.viewAnalysis}`);
          switchView("analyzer");
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    container.querySelectorAll("[data-del-analysis]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/resumes/${btn.dataset.delAnalysis}`, { method: "DELETE" });
          if (appState.activeAnalysis && appState.activeAnalysis.id === btn.dataset.delAnalysis) {
            appState.activeAnalysis = null;
          }
          showToast("Resume analysis deleted.", "success");
          await renderDashboard(container);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="card"><p class="muted">Failed to load dashboard: ${escapeHtml(err.message)}</p></div>`;
  }
}

/* ---------------- RESUME ANALYZER ---------------- */
function renderAnalysisDetails(analysis) {
  if (!analysis) {
    return `
      <div class="empty-state">
        <h3>Ready to analyze your resume</h3>
        <p>Drop a PDF, DOCX, or TXT file above to extract structured sections, skills, grammar checks, and a transparent ATS score breakdown.</p>
      </div>
    `;
  }

  const sc = analysis.scores;
  const st = analysis.structured;
  const rd = st.readability || {};
  const sk = st.skills || { technical_skills: [], soft_skills: [] };
  const contact = st.contact || {};

  return `
    <div class="stack-md">
      <div class="card row-between">
        <div>
          <div class="card-title">${escapeHtml(analysis.filename)}</div>
          <div class="subtle">Target Role: ${escapeHtml(analysis.target_role)} • ${rd.word_count || 0} words • ${st.page_count || 1} page(s)</div>
        </div>
        <div class="row-wrap">
          <button id="export-pdf-btn" class="btn btn-primary btn-sm" type="button">Export PDF Report</button>
          <button id="export-txt-btn" class="btn btn-secondary btn-sm" type="button">Export TXT</button>
          <button id="delete-current-btn" class="btn btn-danger btn-sm" type="button">Delete</button>
        </div>
      </div>

      <div class="grid-3">
        ${renderScoreRing("ATS Compatibility", sc.ats_score)}
        ${renderScoreRing("Resume Quality", sc.quality_score)}
        <div class="card stack-sm">
          <div class="kpi-label">Readability & Impact</div>
          <div class="row-between"><span class="subtle">Flesch Reading Ease</span><span class="mono">${rd.flesch_reading_ease ?? 0}</span></div>
          <div class="row-between"><span class="subtle">Bullets Detected</span><span class="mono">${rd.bullet_count ?? 0}</span></div>
          <div class="row-between"><span class="subtle">Action-Verb Bullets</span><span class="mono">${rd.action_verb_bullets ?? 0}/${rd.bullet_count ?? 0}</span></div>
          <div class="row-between"><span class="subtle">Quantified Bullets</span><span class="mono">${rd.quantified_bullets ?? 0}/${rd.bullet_count ?? 0}</span></div>
        </div>
      </div>

      <div class="notice-banner">
        <strong>Scoring Transparency:</strong> ${escapeHtml(sc.methodology_disclaimer)}
      </div>

      <div class="card">
        <div class="card-header">
          <div class="card-title">Transparent 6-Component Score Breakdown</div>
          <span class="subtle">Sum of weighted contributions = ${sc.ats_score}/100</span>
        </div>
        <div class="stack-sm">
          ${(sc.components || []).map((c) => `
            <div style="padding:10px 12px;border:1px solid var(--border);border-radius:var(--radius-sm);">
              <div class="row-between" style="margin-bottom:6px;">
                <strong>${escapeHtml(c.name)} <span class="subtle">(${Math.round(c.weight * 100)}% weight)</span></strong>
                <span class="badge ${scoreBadgeClass(c.score)}">${c.score}/100 (+${c.weighted_contribution})</span>
              </div>
              <div class="progress-track" style="margin-bottom:6px;">
                <div class="progress-fill" style="width:${c.score}%"></div>
              </div>
              <div class="subtle">${escapeHtml(c.evidence)} <span class="mono">[${escapeHtml(c.formula)}]</span></div>
            </div>
          `).join("")}
        </div>
      </div>

      <div class="grid-2">
        <div class="card stack-sm">
          <div class="card-title">Extracted Structure & Contact Info</div>
          <div class="subtle">Candidate: <strong style="color:var(--text);">${escapeHtml(st.candidate_name || "Not detected")}</strong></div>
          <div class="subtle">Emails: ${escapeHtml((contact.emails || []).join(", ") || "None detected")}</div>
          <div class="subtle">Phones: ${escapeHtml((contact.phones || []).join(", ") || "None detected")}</div>
          <div class="subtle">Links: ${escapeHtml([...(contact.linkedin || []), ...(contact.github || [])].join(", ") || "None detected")}</div>
          <div style="margin-top:6px;">
            <div class="subtle" style="margin-bottom:4px;">Detected Sections</div>
            <div class="row-wrap">${(st.detected_sections || []).map((s) => `<span class="badge badge-success">${escapeHtml(s)}</span>`).join("") || `<span class="subtle">None</span>`}</div>
          </div>
          <div>
            <div class="subtle" style="margin-bottom:4px;">Missing Standard Sections</div>
            <div class="row-wrap">${(st.missing_sections || []).map((s) => `<span class="badge badge-warning">${escapeHtml(s)}</span>`).join("") || `<span class="badge badge-accent">Complete</span>`}</div>
          </div>
        </div>

        <div class="card stack-sm">
          <div class="card-title">Skills Detection</div>
          <div>
            <div class="subtle" style="margin-bottom:4px;">Technical Skills (${(sk.technical_skills || []).length})</div>
            <div class="row-wrap">${(sk.technical_skills || []).map((s) => `<span class="badge badge-accent">${escapeHtml(s)}</span>`).join("") || `<span class="subtle">None detected</span>`}</div>
          </div>
          <div>
            <div class="subtle" style="margin-bottom:4px;">Soft Skills (${(sk.soft_skills || []).length})</div>
            <div class="row-wrap">${(sk.soft_skills || []).map((s) => `<span class="badge">${escapeHtml(s)}</span>`).join("") || `<span class="subtle">None detected</span>`}</div>
          </div>
          <div>
            <div class="subtle" style="margin-bottom:4px;">Missing Required Skills for ${escapeHtml(analysis.target_role)}</div>
            <div class="row-wrap">${(sc.missing_required_skills || []).map((s) => `<span class="badge badge-danger">${escapeHtml(s)}</span>`).join("") || `<span class="badge badge-success">All core skills present</span>`}</div>
          </div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card stack-sm">
          <div class="card-title">Section-by-Section Feedback</div>
          ${(st.section_feedback || []).map((fb) => `
            <div style="padding:10px;border:1px solid var(--border);border-radius:var(--radius-sm);">
              <div class="row-between" style="margin-bottom:4px;">
                <strong>${escapeHtml(fb.section)}</strong>
                <span class="badge ${fb.status === "good" ? "badge-success" : fb.status === "critical" ? "badge-danger" : "badge-warning"}">${escapeHtml(fb.status)}</span>
              </div>
              <div style="font-size:0.84rem;">${escapeHtml(fb.summary)}</div>
              <div class="subtle" style="margin-top:3px;">${escapeHtml(fb.recommendation)}</div>
            </div>
          `).join("")}
        </div>

        <div class="card stack-sm">
          <div class="card-title">Grammar, Spelling & Actionable Recommendations</div>
          ${(rd.issues || []).length ? (rd.issues || []).map((iss) => `
            <div style="padding:9px;border:1px solid var(--border);border-radius:var(--radius-sm);">
              <div class="row-between">
                <span class="badge badge-warning">${escapeHtml(iss.type)}</span>
                <span class="mono subtle">${escapeHtml(iss.found)}</span>
              </div>
              <div style="font-size:0.84rem;margin-top:4px;">${escapeHtml(iss.suggestion)}</div>
            </div>
          `).join("") : `<div class="badge badge-success">No common spelling or grammar flags detected.</div>`}

          <div style="margin-top:8px;">
            <div class="subtle" style="margin-bottom:6px;">Priority Recommendations</div>
            <ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;font-size:0.85rem;">
              ${(sc.recommendations || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("") || `<li>Strong structural alignment with your selected role.</li>`}
            </ul>
          </div>
        </div>
      </div>
    </div>
  `;
}

async function renderAnalyzer(container) {
  let selectedFile = null;
  let allResumes = [];
  try {
    const r = await apiFetch("/api/resumes");
    allResumes = r.items || [];
  } catch {}

  container.innerHTML = `
    <div class="stack-md">
      <div class="card stack-md">
        <div id="dropzone" class="dropzone" tabindex="0" role="button" aria-label="Upload resume file">
          <div class="dropzone-title">Drag and drop your resume here, or click to browse</div>
          <div id="dropzone-filename" class="subtle">Supported formats: PDF, DOCX, TXT (max 5 MB)</div>
          <input id="resume-file-input" type="file" accept=".pdf,.docx,.txt" class="hidden" />
        </div>

        <div class="row-between">
          <div class="row-wrap" style="flex:1;">
            <div class="field" style="min-width:220px;flex:1;max-width:300px;">
              <label for="analyzer-role">Target Job Role</label>
              <select id="analyzer-role">
                ${appState.roles.map((r) => `<option value="${escapeHtml(r)}" ${r === (appState.user?.target_role || "") ? "selected" : ""}>${escapeHtml(r)}</option>`).join("")}
              </select>
            </div>
            <div class="field" style="width:150px;">
              <label for="analyzer-ver">Version Label</label>
              <input id="analyzer-ver" placeholder="e.g. v2-tailored" />
            </div>
          </div>
          <button id="run-analysis-btn" class="btn btn-primary" type="button">Analyze Resume</button>
        </div>
      </div>

      ${allResumes.length >= 2 ? `
        <div class="card stack-sm">
          <div class="row-between">
            <div class="card-title">Before-and-After Version Comparison</div>
            <button id="compare-run-btn" class="btn btn-secondary btn-sm" type="button">Compare Versions</button>
          </div>
          <div class="grid-2">
            <div class="field">
              <label for="cmp-base">Before Version</label>
              <select id="cmp-base">
                ${allResumes.map((r, i) => `<option value="${escapeHtml(r.id)}" ${i === 1 ? "selected" : ""}>${escapeHtml(r.version_label || "v1")} — ${escapeHtml(r.filename)} (${r.ats_score}/100)</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label for="cmp-target">After Version</label>
              <select id="cmp-target">
                ${allResumes.map((r, i) => `<option value="${escapeHtml(r.id)}" ${i === 0 ? "selected" : ""}>${escapeHtml(r.version_label || "v1")} — ${escapeHtml(r.filename)} (${r.ats_score}/100)</option>`).join("")}
              </select>
            </div>
          </div>
          <div id="cmp-output"></div>
        </div>
      ` : ""}

      <div id="analyzer-results-mount">
        ${renderAnalysisDetails(appState.activeAnalysis)}
      </div>
    </div>
  `;

  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("resume-file-input");
  const fileLabel = document.getElementById("dropzone-filename");
  const runBtn = document.getElementById("run-analysis-btn");

  function setChosenFile(file) {
    if (!file) return;
    const ext = file.name.split(".").pop().toLowerCase();
    if (!["pdf", "docx", "txt"].includes(ext)) {
      showToast("Unsupported file type. Please upload PDF, DOCX, or TXT.", "error");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      showToast("File exceeds the 5 MB upload limit.", "error");
      return;
    }
    selectedFile = file;
    fileLabel.textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  }

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });
  fileInput.addEventListener("change", (e) => setChosenFile(e.target.files[0]));
  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length) setChosenFile(e.dataTransfer.files[0]);
  });

  function bindResultActions() {
    const cur = appState.activeAnalysis;
    if (!cur) return;
    document.getElementById("export-pdf-btn")?.addEventListener("click", async () => {
      try {
        await downloadBlob(`/api/resumes/${cur.id}/export?format=pdf`, `${cur.filename}_analysis.pdf`);
        showToast("PDF report downloaded.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
    document.getElementById("export-txt-btn")?.addEventListener("click", async () => {
      try {
        await downloadBlob(`/api/resumes/${cur.id}/export?format=txt`, `${cur.filename}_analysis.txt`);
        showToast("TXT report downloaded.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
    document.getElementById("delete-current-btn")?.addEventListener("click", async () => {
      try {
        await apiFetch(`/api/resumes/${cur.id}`, { method: "DELETE" });
        appState.activeAnalysis = null;
        document.getElementById("analyzer-results-mount").innerHTML = renderAnalysisDetails(null);
        showToast("Analysis deleted.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  bindResultActions();

  document.getElementById("compare-run-btn")?.addEventListener("click", async () => {
    const baseId = document.getElementById("cmp-base").value;
    const targetId = document.getElementById("cmp-target").value;
    try {
      const cmp = await apiFetch(`/api/resumes/compare?base_id=${encodeURIComponent(baseId)}&target_id=${encodeURIComponent(targetId)}`);
      document.getElementById("cmp-output").innerHTML = `
        <div style="padding:12px;border:1px solid var(--border);border-radius:var(--radius-sm);margin-top:8px;" class="stack-sm">
          <div class="row-between">
            <span>ATS Change: <strong class="mono">${cmp.ats_delta >= 0 ? "+" : ""}${cmp.ats_delta} pts</strong> (${cmp.before.ats_score} → ${cmp.after.ats_score})</span>
            <span>Quality Change: <strong class="mono">${cmp.quality_delta >= 0 ? "+" : ""}${cmp.quality_delta} pts</strong></span>
          </div>
          <div class="subtle">Added Skills: ${escapeHtml((cmp.added_skills || []).join(", ") || "None")} • Removed: ${escapeHtml((cmp.removed_skills || []).join(", ") || "None")}</div>
        </div>
      `;
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  runBtn.addEventListener("click", async () => {
    if (!selectedFile) {
      showToast("Please select or drop a resume file first.", "error");
      return;
    }
    const form = new FormData();
    form.append("file", selectedFile);
    form.append("target_role", document.getElementById("analyzer-role").value);
    const vLabel = document.getElementById("analyzer-ver")?.value.trim();
    if (vLabel) form.append("version_label", vLabel);

    runBtn.disabled = true;
    runBtn.textContent = "Analyzing...";
    try {
      const result = await apiFetch("/api/resumes/analyze", { method: "POST", body: form });
      appState.activeAnalysis = result;
      document.getElementById("analyzer-results-mount").innerHTML = renderAnalysisDetails(result);
      bindResultActions();
      showToast("Resume analyzed successfully.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      runBtn.disabled = false;
      runBtn.textContent = "Analyze Resume";
    }
  });
}

/* ---------------- JOB DESCRIPTION INTELLIGENCE ---------------- */
async function renderJDView(container) {
  let resumes = [];
  let history = [];
  try {
    const [rRes, hRes] = await Promise.all([apiFetch("/api/resumes"), apiFetch("/api/jd/history")]);
    resumes = rRes.items || [];
    history = hRes.items || [];
  } catch {}

  container.innerHTML = `
    <div class="stack-md">
      <div class="card stack-md">
        <div class="card-title">Compare Resume Against a Job Description</div>
        <div class="grid-3">
          <div class="field">
            <label for="jd-title">Job Title</label>
            <input id="jd-title" placeholder="e.g. Senior Backend Engineer" />
          </div>
          <div class="field">
            <label for="jd-company">Company (Optional)</label>
            <input id="jd-company" placeholder="e.g. Stripe" />
          </div>
          <div class="field">
            <label for="jd-resume-select">Compare Using Resume</label>
            <select id="jd-resume-select">
              ${resumes.length
                ? resumes.map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.filename)} (${r.ats_score}/100)</option>`).join("")
                : `<option value="">No uploaded resume yet</option>`}
            </select>
          </div>
        </div>
        <div class="field">
          <label for="jd-text">Paste Job Description</label>
          <textarea id="jd-text" rows="6" placeholder="Paste full job posting requirements, responsibilities, and preferred qualifications..."></textarea>
        </div>
        <div class="row-between">
          <div class="field" style="max-width:320px;">
            <label for="jd-file">Or Upload JD Document (PDF/DOCX/TXT)</label>
            <input id="jd-file" type="file" accept=".pdf,.docx,.txt" />
          </div>
          <button id="jd-run-btn" class="btn btn-primary" type="button">Analyze JD Match</button>
        </div>
      </div>

      <div id="jd-result-mount"></div>

      ${history.length ? `
        <div class="card">
          <div class="card-header"><div class="card-title">JD Match History</div></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Job Title</th><th>Company</th><th>Alignment</th><th>Required Matched</th><th>Date</th></tr></thead>
              <tbody>
                ${history.map((m) => `
                  <tr>
                    <td><strong>${escapeHtml(m.job_title)}</strong></td>
                    <td>${escapeHtml(m.company)}</td>
                    <td><span class="badge ${scoreBadgeClass(m.match_score)}">${m.match_score}/100</span></td>
                    <td>${(m.match_result.matched_required_skills || []).length} / ${(m.extracted_jd.required_skills || []).length}</td>
                    <td class="subtle">${formatDate(m.created_at)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : ""}
    </div>
  `;

  document.getElementById("jd-run-btn")?.addEventListener("click", async () => {
    const btn = document.getElementById("jd-run-btn");
    const form = new FormData();
    form.append("job_title", document.getElementById("jd-title").value);
    form.append("company", document.getElementById("jd-company").value);
    form.append("jd_text", document.getElementById("jd-text").value);
    const aid = document.getElementById("jd-resume-select").value;
    if (aid) form.append("analysis_id", aid);
    const jdFile = document.getElementById("jd-file").files[0];
    if (jdFile) form.append("jd_file", jdFile);

    btn.disabled = true;
    btn.textContent = "Matching...";
    try {
      const res = await apiFetch("/api/jd/analyze", { method: "POST", body: form });
      const jd = res.extracted_jd;
      const mr = res.match_result;
      document.getElementById("jd-result-mount").innerHTML = `
        <div class="card stack-md">
          <div class="row-between">
            <div>
              <div class="card-title">${escapeHtml(res.job_title)} — ${escapeHtml(res.company)}</div>
              <div class="subtle">
                ${jd.min_years_experience !== null ? `Min Experience: ${jd.min_years_experience}+ yrs • ` : ""}
                ${mr.semantic_similarity !== null ? `TF-IDF Content Similarity: ${mr.semantic_similarity}%` : ""}
              </div>
            </div>
            <span class="badge ${scoreBadgeClass(mr.ats_score)}" style="font-size:0.9rem;padding:5px 12px;">ATS Alignment: ${mr.ats_score}/100</span>
          </div>
          <div class="grid-2">
            <div>
              <div class="subtle" style="margin-bottom:6px;">Required Skills Identified (${jd.required_skills.length})</div>
              <div class="row-wrap">
                ${jd.required_skills.map((s) => {
                  const has = mr.matched_required_skills.includes(s);
                  return `<span class="badge ${has ? "badge-success" : "badge-danger"}">${has ? "✓" : "✕"} ${escapeHtml(s)}</span>`;
                }).join("") || `<span class="subtle">None extracted</span>`}
              </div>
            </div>
            <div>
              <div class="subtle" style="margin-bottom:6px;">Preferred Skills Identified (${jd.preferred_skills.length})</div>
              <div class="row-wrap">
                ${jd.preferred_skills.map((s) => {
                  const has = mr.matched_preferred_skills.includes(s);
                  return `<span class="badge ${has ? "badge-success" : "badge-warning"}">${has ? "✓" : "•"} ${escapeHtml(s)}</span>`;
                }).join("") || `<span class="subtle">None specified</span>`}
              </div>
            </div>
          </div>
          <div>
            <div class="subtle" style="margin-bottom:6px;">Personalized Recommendations</div>
            <ul style="margin:0;padding-left:18px;font-size:0.86rem;display:flex;flex-direction:column;gap:5px;">
              ${(mr.recommendations || []).map((r) => `<li>${escapeHtml(r)}</li>`).join("")}
            </ul>
          </div>
          <div class="notice-banner">${escapeHtml(mr.methodology_disclaimer)}</div>
        </div>
      `;
      showToast("JD comparison completed.", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Analyze JD Match";
    }
  });
}

/* ---------------- IMPROVEMENT STUDIO ---------------- */
function renderStudioView(container) {
  const aiNote = appState.aiStatus ? appState.aiStatus.note : "Local truthful NLP rewriting engine active.";
  container.innerHTML = `
    <div class="stack-md">
      <div class="notice-banner">${escapeHtml(aiNote)}</div>
      <div class="card stack-md">
        <div class="grid-3">
          <div class="field">
            <label for="st-mode">Content Type</label>
            <select id="st-mode">
              <option value="bullet">Experience Bullet Point</option>
              <option value="summary">Professional Summary (Experienced)</option>
              <option value="objective">Career Objective (Fresher / Internship)</option>
              <option value="project">Project Description</option>
            </select>
          </div>
          <div class="field">
            <label for="st-role">Target Role</label>
            <select id="st-role">
              ${appState.roles.map((r) => `<option value="${escapeHtml(r)}">${escapeHtml(r)}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label for="st-context">Verified Tech Context (Optional)</label>
            <input id="st-context" placeholder="e.g. Python, FastAPI, PostgreSQL" />
          </div>
        </div>
        <div class="field">
          <label for="st-input">Original Resume Text</label>
          <textarea id="st-input" rows="4" placeholder="e.g. Responsible for building backend APIs and worked on database queries for the user portal"></textarea>
        </div>
        <div class="row-between">
          <span class="subtle">Truthfulness guarantee: never invents employers, skills, or fake metrics.</span>
          <button id="st-run" class="btn btn-primary" type="button">Improve Text</button>
        </div>
      </div>

      <div id="st-output-mount"></div>
    </div>
  `;

  document.getElementById("st-run")?.addEventListener("click", async () => {
    const btn = document.getElementById("st-run");
    const text = document.getElementById("st-input").value.trim();
    if (text.length < 5) {
      showToast("Enter at least 5 characters to improve.", "error");
      return;
    }
    btn.disabled = true;
    btn.textContent = "Refining...";
    try {
      const res = await apiFetch("/api/studio/improve", {
        method: "POST",
        body: JSON.stringify({
          mode: document.getElementById("st-mode").value,
          target_role: document.getElementById("st-role").value,
          context: document.getElementById("st-context").value,
          text,
        }),
      });
      document.getElementById("st-output-mount").innerHTML = `
        <div class="stack-md">
          <div class="grid-2">
            <div class="card stack-sm">
              <div class="card-title">Before (Original)</div>
              <p style="font-size:0.9rem;color:var(--text-muted);">${escapeHtml(res.original)}</p>
            </div>
            <div class="card stack-sm" style="border-color:var(--accent);">
              <div class="row-between">
                <div class="card-title">After (Improved)</div>
                <span class="badge badge-accent">Provider: ${escapeHtml(res.provider_used)}</span>
              </div>
              <p id="st-improved-text" style="font-size:0.92rem;">${escapeHtml(res.improved)}</p>
              <div>
                <button id="st-copy-btn" class="btn btn-secondary btn-sm" type="button">Copy Improved Text</button>
              </div>
            </div>
          </div>

          <div class="grid-2">
            <div class="card stack-sm">
              <div class="card-title">What Changed & Why</div>
              <ul style="margin:0;padding-left:18px;font-size:0.85rem;color:var(--text-muted);">
                ${(res.changes || []).map((c) => `<li>${escapeHtml(c)}</li>`).join("")}
              </ul>
              ${(res.missing_info_prompts || []).length ? `
                <div class="subtle" style="margin-top:6px;">Missing Info Prompts:</div>
                <ul style="margin:0;padding-left:18px;font-size:0.83rem;color:var(--warning);">
                  ${res.missing_info_prompts.map((m) => `<li>${escapeHtml(m)}</li>`).join("")}
                </ul>
              ` : ""}
            </div>
            <div class="card stack-sm">
              <div class="card-title">Suggested Action Verbs</div>
              <div class="row-wrap">
                ${(res.action_verbs_suggested || []).map((v) => `<span class="badge">${escapeHtml(v)}</span>`).join("")}
              </div>
              <div class="subtle">${escapeHtml(res.truthfulness_note)}</div>
            </div>
          </div>
        </div>
      `;
      document.getElementById("st-copy-btn")?.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(res.improved);
          showToast("Copied improved text.", "success");
        } catch {
          showToast("Select and copy the improved text manually.", "info");
        }
      });
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Improve Text";
    }
  });
}

/* ---------------- SKILLS GAP ANALYZER ---------------- */
async function renderSkillsGapView(container) {
  let selectedRole = (appState.activeAnalysis && appState.activeAnalysis.target_role) || appState.roles[0];

  async function loadGap(role) {
    const mount = document.getElementById("gap-mount") || container;
    renderSkeleton(mount);
    try {
      const data = await apiFetch("/api/career/skills-gap", {
        method: "POST",
        body: JSON.stringify({ target_role: role }),
      });

      const renderMissingCard = (item) => `
        <div style="padding:10px 12px;border:1px solid var(--border);border-radius:var(--radius-sm);display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
          <div>
            <strong>${escapeHtml(item.skill)}</strong>
            <span class="badge ${item.priority.includes("High") ? "badge-danger" : "badge-warning"}" style="margin-left:6px;">${escapeHtml(item.priority)}</span>
            <div class="subtle" style="margin-top:3px;">
              <a href="${escapeHtml(item.resource.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);">
                ${escapeHtml(item.resource.title)} (${escapeHtml(item.resource.provider)})
              </a>
            </div>
          </div>
          <button class="btn btn-secondary btn-sm" data-mark-skill="${escapeHtml(item.skill)}" type="button">Mark Studied</button>
        </div>
      `;

      mount.innerHTML = `
        <div class="stack-md">
          <div class="card row-between">
            <div>
              <div class="card-title">Role Readiness: ${escapeHtml(data.target_role)}</div>
              <div class="subtle">${escapeHtml(data.integrity_note)}</div>
            </div>
            <span class="badge ${scoreBadgeClass(data.readiness_percentage)}" style="font-size:0.95rem;padding:6px 14px;">${data.readiness_percentage}% Ready</span>
          </div>

          <div class="grid-2">
            <div class="card stack-sm">
              <div class="card-title">Technical Skill Gaps (${data.missing_technical.length})</div>
              ${data.missing_technical.length ? data.missing_technical.map(renderMissingCard).join("") : `<div class="badge badge-success">All target technical skills covered!</div>`}
            </div>
            <div class="card stack-sm">
              <div class="card-title">Soft & Architecture Gaps (${data.missing_soft.length})</div>
              ${data.missing_soft.length ? data.missing_soft.map(renderMissingCard).join("") : `<div class="badge badge-success">All target soft skills covered!</div>`}
            </div>
          </div>

          <div class="card stack-sm">
            <div class="card-title">Verified & Completed Skills (${data.matched_skills.length})</div>
            <div class="row-wrap">
              ${data.matched_skills.map((m) => `
                <span class="badge badge-success">
                  ${escapeHtml(m.skill)} (${m.source === "resume" ? "Resume" : "Studied"})
                  ${m.source !== "resume" ? `<button data-unmark-skill="${escapeHtml(m.skill)}" style="background:none;border:none;color:inherit;cursor:pointer;padding:0 0 0 4px;" type="button" title="Reset">&times;</button>` : ""}
                </span>
              `).join("") || `<span class="subtle">No matching skills verified yet.</span>`}
            </div>
          </div>

          <div class="card stack-sm">
            <div class="card-title">Personalized Learning Roadmap</div>
            <div class="grid-3">
              ${data.roadmap.map((step) => `
                <div style="padding:12px;border:1px solid var(--border);border-radius:var(--radius-sm);">
                  <div style="font-weight:600;font-size:0.88rem;margin-bottom:6px;">${escapeHtml(step.phase)}</div>
                  <div class="row-wrap" style="margin-bottom:8px;">
                    ${(step.focus_skills || []).map((s) => `<span class="badge badge-accent">${escapeHtml(s)}</span>`).join("") || `<span class="subtle">Review & polish</span>`}
                  </div>
                  <div class="subtle">${escapeHtml(step.goal)}</div>
                </div>
              `).join("")}
            </div>
          </div>

          ${(data.recommended_projects || []).length ? `
            <div class="card stack-sm">
              <div class="card-title">Recommended Portfolio Projects for ${escapeHtml(data.target_role)}</div>
              <ul style="margin:0;padding-left:18px;font-size:0.86rem;color:var(--text-muted);display:flex;flex-direction:column;gap:6px;">
                ${data.recommended_projects.map((p) => `<li>${escapeHtml(p)}</li>`).join("")}
              </ul>
            </div>
          ` : ""}
        </div>
      `;

      mount.querySelectorAll("[data-mark-skill]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await apiFetch("/api/career/skill-progress", {
              method: "POST",
              body: JSON.stringify({ skill_name: btn.dataset.markSkill, status: "completed" }),
            });
            showToast(`Marked "${btn.dataset.markSkill}" as studied.`, "success");
            await loadGap(selectedRole);
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });

      mount.querySelectorAll("[data-unmark-skill]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          try {
            await apiFetch("/api/career/skill-progress", {
              method: "POST",
              body: JSON.stringify({ skill_name: btn.dataset.unmarkSkill, status: "pending" }),
            });
            await loadGap(selectedRole);
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
    } catch (err) {
      mount.innerHTML = `<div class="card"><p class="muted">${escapeHtml(err.message)}</p></div>`;
    }
  }

  container.innerHTML = `
    <div class="stack-md">
      <div class="card row-between">
        <div class="field" style="min-width:260px;">
          <label for="gap-role-select">Target Career Role</label>
          <select id="gap-role-select">
            ${appState.roles.map((r) => `<option value="${escapeHtml(r)}" ${r === selectedRole ? "selected" : ""}>${escapeHtml(r)}</option>`).join("")}
          </select>
        </div>
        <button id="gap-refresh" class="btn btn-primary btn-sm" type="button">Analyze Gaps</button>
      </div>
      <div id="gap-mount"></div>
    </div>
  `;

  document.getElementById("gap-role-select")?.addEventListener("change", (e) => {
    selectedRole = e.target.value;
    loadGap(selectedRole);
  });
  document.getElementById("gap-refresh")?.addEventListener("click", () => loadGap(selectedRole));
  await loadGap(selectedRole);
}

/* ---------------- CAREER RECOMMENDATION ENGINE ---------------- */
async function renderCareerView(container) {
  renderSkeleton(container);
  try {
    const data = await apiFetch("/api/career/recommendations");
    if (!data.has_resume) {
      container.innerHTML = `
        <div class="empty-state">
          <h3>Upload a resume to unlock Career Recommendations</h3>
          <p>Recommendations are computed strictly from your verified skills, experience, and education.</p>
          <button id="career-upload-btn" class="btn btn-primary" type="button">Go to Resume Analyzer</button>
        </div>
      `;
      document.getElementById("career-upload-btn")?.addEventListener("click", () => switchView("analyzer"));
      return;
    }

    container.innerHTML = `
      <div class="stack-md">
        <div class="notice-banner">Showing role fit ranked from verified resume: <strong>${escapeHtml(data.filename)}</strong></div>
        <div class="grid-2">
          ${data.recommendations.map((rec) => `
            <div class="card stack-sm">
              <div class="row-between">
                <div>
                  <div class="card-title">${escapeHtml(rec.role)}</div>
                  <div class="subtle">${escapeHtml(rec.summary)}</div>
                </div>
                <span class="badge ${scoreBadgeClass(rec.fit_score)}" style="font-size:0.88rem;">${rec.fit_score}% Match</span>
              </div>
              <div>
                <div class="subtle" style="margin-bottom:4px;">Why Relevant</div>
                <ul style="margin:0;padding-left:18px;font-size:0.83rem;">
                  ${rec.why_relevant.map((w) => `<li>${escapeHtml(w)}</li>`).join("")}
                </ul>
              </div>
              ${rec.missing_qualifications.length ? `
                <div>
                  <div class="subtle" style="margin-bottom:4px;">Missing Qualifications</div>
                  <ul style="margin:0;padding-left:18px;font-size:0.83rem;color:var(--warning);">
                    ${rec.missing_qualifications.map((mq) => `<li>${escapeHtml(mq)}</li>`).join("")}
                  </ul>
                </div>
              ` : ""}
              <div>
                <div class="subtle" style="margin-bottom:4px;">Recommended Portfolio Projects</div>
                <ul style="margin:0;padding-left:18px;font-size:0.82rem;color:var(--text-muted);">
                  ${rec.suggested_projects.map((p) => `<li>${escapeHtml(p)}</li>`).join("")}
                </ul>
              </div>
              <div class="subtle" style="border-top:1px solid var(--border);padding-top:8px;">${escapeHtml(rec.career_guidance)}</div>
            </div>
          `).join("")}
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card"><p class="muted">${escapeHtml(err.message)}</p></div>`;
  }
}

/* ---------------- AUTH & BOOTSTRAP ---------------- */
function showAuthView() {
  document.getElementById("auth-view").classList.remove("hidden");
  document.getElementById("app-view").classList.add("hidden");
}

function showAppView() {
  document.getElementById("auth-view").classList.add("hidden");
  document.getElementById("app-view").classList.remove("hidden");
  document.getElementById("user-name-label").textContent = appState.user.full_name;
  document.getElementById("user-email-label").textContent = appState.user.email;
  const aiMode = appState.aiStatus ? `${appState.aiStatus.active_mode.toUpperCase()} (${appState.aiStatus.model})` : "Local NLP";
  document.getElementById("ai-provider-mode").textContent = aiMode;
}

async function refreshNotifications() {
  try {
    const res = await apiFetch("/api/career/notifications");
    const items = res.items || [];
    const countEl = document.getElementById("notif-count");
    const pop = document.getElementById("notif-popover");
    if (countEl) countEl.textContent = String(items.length);
    if (pop) {
      pop.innerHTML = `
        <div class="card-header" style="margin-bottom:8px;">
          <div class="card-title">Notifications (${items.length})</div>
        </div>
        <div class="stack-sm">
          ${items.map((n) => `
            <div style="padding:8px;border:1px solid var(--border);border-radius:var(--radius-sm);">
              <div style="font-size:0.83rem;font-weight:600;">${escapeHtml(n.title)}</div>
              <div class="subtle">${escapeHtml(n.detail)}</div>
            </div>
          `).join("") || `<div class="subtle">All caught up!</div>`}
        </div>
      `;
    }
  } catch {}
}

async function enterWorkspace() {
  try {
    const [meRes, rolesRes] = await Promise.all([
      apiFetch("/api/auth/me"),
      apiFetch("/api/career/roles"),
    ]);
    appState.user = meRes.user;
    appState.aiStatus = meRes.ai_status;
    if (rolesRes.roles && rolesRes.roles.length) appState.roles = rolesRes.roles;
    showAppView();
    refreshNotifications();
    switchView("dashboard");
  } catch {
    setToken("");
    showAuthView();
  }
}

function initEvents() {
  applyThemeUI(getSavedTheme());

  document.getElementById("landing-theme-toggle")?.addEventListener("click", toggleTheme);
  document.getElementById("app-theme-toggle")?.addEventListener("click", toggleTheme);

  const tabLogin = document.getElementById("tab-login");
  const tabReg = document.getElementById("tab-register");
  const loginForm = document.getElementById("login-form");
  const regForm = document.getElementById("register-form");

  tabLogin.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabReg.classList.remove("active");
    loginForm.classList.remove("hidden");
    regForm.classList.add("hidden");
  });
  tabReg.addEventListener("click", () => {
    tabReg.classList.add("active");
    tabLogin.classList.remove("active");
    regForm.classList.remove("hidden");
    loginForm.classList.add("hidden");
  });

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("login-submit");
    btn.disabled = true;
    try {
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: document.getElementById("login-email").value,
          password: document.getElementById("login-password").value,
        }),
      });
      setToken(res.access_token);
      showToast("Signed in successfully.", "success");
      await enterWorkspace();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });

  regForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("register-submit");
    btn.disabled = true;
    try {
      const res = await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: document.getElementById("reg-name").value,
          email: document.getElementById("reg-email").value,
          password: document.getElementById("reg-password").value,
        }),
      });
      setToken(res.access_token);
      showToast("Account created and signed in.", "success");
      await enterWorkspace();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });

  document.getElementById("logout-btn")?.addEventListener("click", () => {
    setToken("");
    appState.user = null;
    appState.activeAnalysis = null;
    showAuthView();
    showToast("Signed out.", "info");
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  document.getElementById("quick-upload-btn")?.addEventListener("click", () => switchView("analyzer"));
  document.getElementById("notif-toggle")?.addEventListener("click", async () => {
    const pop = document.getElementById("notif-popover");
    const btn = document.getElementById("notif-toggle");
    if (!pop || !btn) return;
    await refreshNotifications();
    const hidden = pop.classList.toggle("hidden");
    btn.setAttribute("aria-expanded", String(!hidden));
  });
  document.getElementById("sidebar-open")?.addEventListener("click", () => {
    document.getElementById("sidebar")?.classList.add("open");
  });
  document.getElementById("sidebar-close")?.addEventListener("click", () => {
    document.getElementById("sidebar")?.classList.remove("open");
  });

  if (getToken()) {
    enterWorkspace();
  } else {
    showAuthView();
  }
}

document.addEventListener("DOMContentLoaded", initEvents);
