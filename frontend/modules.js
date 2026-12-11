import { apiFetch, downloadBlob, escapeHtml, formatDate, scoreBadgeClass, showToast } from "./api.js";

/* ---------------- MODULE 3: AI INTERVIEW ASSISTANT ---------------- */
export async function renderInterviewView(container, appState) {
  let sessions = [];
  let attempts = [];
  try {
    const [sRes, aRes] = await Promise.all([
      apiFetch("/api/interview/sessions"),
      apiFetch("/api/interview/attempts"),
    ]);
    sessions = sRes.items || [];
    attempts = aRes.items || [];
  } catch {}

  let activeSession = sessions[0] || null;
  let filterCat = "All";

  function paint() {
    const questions = activeSession ? activeSession.questions || [] : [];
    const filteredQuestions = filterCat === "All"
      ? questions
      : questions.filter((q) => q.category === filterCat);

    container.innerHTML = `
      <div class="stack-md">
        <div class="card stack-md">
          <div class="card-title">Generate Tailored Interview Preparation</div>
          <div class="grid-3">
            <div class="field">
              <label for="iv-role">Target Role</label>
              <select id="iv-role">
                ${appState.roles.map((r) => `<option value="${escapeHtml(r)}" ${r === (appState.user?.target_role || "") ? "selected" : ""}>${escapeHtml(r)}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label for="iv-level">Experience Level</label>
              <select id="iv-level">
                <option value="fresher" ${appState.user?.experience_level === "fresher" ? "selected" : ""}>Fresher / Entry-Level</option>
                <option value="experienced" ${appState.user?.experience_level === "experienced" ? "selected" : ""}>Experienced Professional</option>
              </select>
            </div>
            <div class="field" style="justify-content:flex-end;">
              <button id="iv-generate-btn" class="btn btn-primary" type="button">Generate Questions & Prep Plan</button>
            </div>
          </div>
          ${sessions.length > 1 ? `
            <div class="row-wrap">
              <span class="subtle">Previous Sessions:</span>
              ${sessions.slice(0, 5).map((s) => `
                <button class="btn btn-secondary btn-sm" data-iv-load="${escapeHtml(s.id)}" type="button">
                  ${escapeHtml(s.target_role)} (${escapeHtml(s.experience_level)}) • ${formatDate(s.created_at)}
                </button>
              `).join("")}
            </div>
          ` : ""}
        </div>

        ${activeSession ? `
          <div class="card stack-sm">
            <div class="row-between">
              <div class="card-title">Interview Preparation Plan (${escapeHtml(activeSession.target_role)})</div>
              <span class="badge badge-accent">${escapeHtml(activeSession.experience_level)}</span>
            </div>
            <div class="grid-3">
              ${(activeSession.prep_plan || []).map((step) => `
                <div style="padding:12px;border:1px solid var(--border);border-radius:var(--radius-sm);">
                  <div style="font-weight:600;font-size:0.88rem;margin-bottom:4px;">${escapeHtml(step.day)}</div>
                  <div class="subtle" style="margin-bottom:6px;">${escapeHtml(step.focus)}</div>
                  <ul style="margin:0;padding-left:16px;font-size:0.82rem;color:var(--text-muted);">
                    ${(step.tasks || []).map((t) => `<li>${escapeHtml(t)}</li>`).join("")}
                  </ul>
                </div>
              `).join("")}
            </div>
          </div>

          <div class="card stack-md">
            <div class="row-between">
              <div class="card-title">Practice Questions (${filteredQuestions.length})</div>
              <div class="row-wrap">
                ${["All", "Resume-Grounded", "Technical", "HR / Behavioral"].map((cat) => `
                  <button class="btn btn-sm ${filterCat === cat ? "btn-primary" : "btn-secondary"}" data-iv-cat="${escapeHtml(cat)}" type="button">${escapeHtml(cat)}</button>
                `).join("")}
              </div>
            </div>

            <div class="stack-md">
              ${filteredQuestions.map((q) => `
                <div style="padding:14px;border:1px solid var(--border);border-radius:var(--radius-sm);" class="stack-sm">
                  <div class="row-between">
                    <div class="row-wrap">
                      <span class="badge badge-accent">${escapeHtml(q.category)}</span>
                      <span class="badge">${escapeHtml(q.skill_focus)}</span>
                      <span class="badge">${escapeHtml(q.difficulty)}</span>
                    </div>
                  </div>
                  <div style="font-weight:600;font-size:0.95rem;">${escapeHtml(q.question)}</div>
                  <details style="font-size:0.84rem;color:var(--text-muted);">
                    <summary style="cursor:pointer;color:var(--accent);font-weight:500;">View Sample Answer Framework</summary>
                    <p style="margin-top:6px;">${escapeHtml(q.sample_answer_framework)}</p>
                    <div class="row-wrap" style="margin-top:6px;">
                      ${(q.key_points || []).map((kp) => `<span class="badge">${escapeHtml(kp)}</span>`).join("")}
                    </div>
                  </details>
                  <div class="field">
                    <label>Practice Your Answer</label>
                    <textarea id="ans-${escapeHtml(q.id)}" rows="3" placeholder="Type your response using STAR or Problem → Approach → Verification..."></textarea>
                  </div>
                  <div class="row-between">
                    <span class="subtle">Evaluated transparently on structure, trade-offs, and technical clarity.</span>
                    <button class="btn btn-primary btn-sm" data-eval-qid="${escapeHtml(q.id)}" type="button">Evaluate Answer</button>
                  </div>
                  <div id="eval-out-${escapeHtml(q.id)}"></div>
                </div>
              `).join("")}
            </div>
          </div>
        ` : `
          <div class="empty-state">
            <h3>No interview session generated yet</h3>
            <p>Click "Generate Questions & Prep Plan" above to create resume-grounded technical and HR questions.</p>
          </div>
        `}

        ${attempts.length ? `
          <div class="card stack-sm">
            <div class="card-title">Recent Practice Evaluations</div>
            <div class="table-wrap">
              <table>
                <thead><tr><th>Question</th><th>Score</th><th>Feedback</th><th>Date</th></tr></thead>
                <tbody>
                  ${attempts.slice(0, 8).map((a) => `
                    <tr>
                      <td>${escapeHtml(a.question_text.slice(0, 72))}...</td>
                      <td><span class="badge ${scoreBadgeClass(a.score)}">${a.score}/100</span></td>
                      <td class="subtle">${escapeHtml(a.evaluation?.constructive_feedback || "")}</td>
                      <td class="subtle">${formatDate(a.created_at)}</td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          </div>
        ` : ""}
      </div>
    `;

    document.getElementById("iv-generate-btn")?.addEventListener("click", async () => {
      const btn = document.getElementById("iv-generate-btn");
      btn.disabled = true;
      btn.textContent = "Generating...";
      try {
        const res = await apiFetch("/api/interview/generate", {
          method: "POST",
          body: JSON.stringify({
            analysis_id: appState.activeAnalysis ? appState.activeAnalysis.id : null,
            target_role: document.getElementById("iv-role").value,
            experience_level: document.getElementById("iv-level").value,
          }),
        });
        sessions.unshift(res);
        activeSession = res;
        filterCat = "All";
        showToast("Interview session & prep plan ready.", "success");
        paint();
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btn.disabled = false;
      }
    });

    container.querySelectorAll("[data-iv-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        filterCat = btn.dataset.ivCat;
        paint();
      });
    });

    container.querySelectorAll("[data-iv-load]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeSession = sessions.find((s) => s.id === btn.dataset.ivLoad) || activeSession;
        paint();
      });
    });

    container.querySelectorAll("[data-eval-qid]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const qid = btn.dataset.evalQid;
        const ans = document.getElementById(`ans-${qid}`)?.value || "";
        if (ans.trim().length < 15) {
          showToast("Write at least 15 characters before evaluating.", "error");
          return;
        }
        btn.disabled = true;
        btn.textContent = "Evaluating...";
        try {
          const res = await apiFetch("/api/interview/evaluate", {
            method: "POST",
            body: JSON.stringify({
              session_id: activeSession.id,
              question_id: qid,
              user_answer: ans,
            }),
          });
          attempts.unshift(res);
          const ev = res.evaluation;
          const out = document.getElementById(`eval-out-${qid}`);
          if (out) {
            out.innerHTML = `
              <div style="padding:10px 12px;border-radius:var(--radius-sm);background:var(--bg-muted);border:1px solid var(--border);" class="stack-sm">
                <div class="row-between">
                  <strong>Evaluation Result</strong>
                  <span class="badge ${scoreBadgeClass(ev.score)}">${ev.score}/100</span>
                </div>
                <div style="font-size:0.85rem;">${escapeHtml(ev.constructive_feedback)}</div>
                ${(ev.strengths || []).length ? `<div class="subtle"><strong>Strengths:</strong> ${escapeHtml(ev.strengths.join(" • "))}</div>` : ""}
                ${(ev.missing_elements || []).length ? `<div class="subtle" style="color:var(--warning);"><strong>Improve next:</strong> ${escapeHtml(ev.missing_elements.join(" • "))}</div>` : ""}
              </div>
            `;
          }
          showToast("Practice answer evaluated.", "success");
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
          btn.textContent = "Evaluate Answer";
        }
      });
    });
  }

  paint();
}

/* ---------------- MODULE 5: COVER LETTER GENERATOR ---------------- */
export async function renderCoverLetterView(container, appState) {
  let letters = [];
  let activeLetter = {
    id: null,
    job_title: appState.user?.target_role || "Software Engineer",
    company: "",
    tone: "professional",
    letter_format: "standard",
    content_text: "",
  };
  let search = "";

  async function refreshList() {
    try {
      const res = await apiFetch(`/api/cover-letters?search=${encodeURIComponent(search)}`);
      letters = res.items || [];
    } catch {
      letters = [];
    }
  }

  await refreshList();

  function paint() {
    container.innerHTML = `
      <div class="stack-md">
        <div class="grid-2">
          <div class="card stack-md">
            <div class="card-title">Generate Verified Cover Letter</div>
            <div class="grid-2">
              <div class="field"><label for="cl-role">Job Title</label><input id="cl-role" value="${escapeHtml(activeLetter.job_title)}" placeholder="e.g. Backend Engineer" /></div>
              <div class="field"><label for="cl-company">Company</label><input id="cl-company" value="${escapeHtml(activeLetter.company)}" placeholder="e.g. Stripe" /></div>
              <div class="field">
                <label for="cl-tone">Tone</label>
                <select id="cl-tone">
                  <option value="professional" ${activeLetter.tone === "professional" ? "selected" : ""}>Professional</option>
                  <option value="enthusiastic" ${activeLetter.tone === "enthusiastic" ? "selected" : ""}>Enthusiastic</option>
                  <option value="concise" ${activeLetter.tone === "concise" ? "selected" : ""}>Concise</option>
                  <option value="executive" ${activeLetter.tone === "executive" ? "selected" : ""}>Executive</option>
                </select>
              </div>
              <div class="field">
                <label for="cl-format">Format</label>
                <select id="cl-format">
                  <option value="standard" ${activeLetter.letter_format === "standard" ? "selected" : ""}>Standard Letter</option>
                  <option value="email_pitch" ${activeLetter.letter_format === "email_pitch" ? "selected" : ""}>Recruiter Email Pitch</option>
                  <option value="technical_highlight" ${activeLetter.letter_format === "technical_highlight" ? "selected" : ""}>Technical Highlight Bullets</option>
                </select>
              </div>
            </div>
            <div class="field">
              <label for="cl-jd">Job Description (Optional — prioritizes matching verified skills)</label>
              <textarea id="cl-jd" rows="4" placeholder="Paste target job description..."></textarea>
            </div>
            <div class="field">
              <label for="cl-notes">Personal Motivation Note (Optional)</label>
              <input id="cl-notes" placeholder="e.g. Particularly interested in your developer tooling work" />
            </div>
            <button id="cl-gen-btn" class="btn btn-primary" type="button">Generate Cover Letter</button>
          </div>

          <div class="card stack-md">
            <div class="row-between">
              <div class="card-title">Editable Cover Letter</div>
              <div class="row-wrap">
                <button id="cl-save-btn" class="btn btn-secondary btn-sm" type="button">Save Changes</button>
                <button id="cl-pdf-btn" class="btn btn-primary btn-sm" type="button">Export PDF</button>
              </div>
            </div>
            <textarea id="cl-editor" rows="16" placeholder="Generated cover letter appears here for manual editing...">${escapeHtml(activeLetter.content_text)}</textarea>
            <div class="subtle">Generated strictly from your verified resume data—never invents unverified qualifications.</div>
          </div>
        </div>

        <div class="card stack-sm">
          <div class="row-between">
            <div class="card-title">Saved Cover Letters</div>
            <input id="cl-search" value="${escapeHtml(search)}" placeholder="Search by company or role..." style="max-width:260px;" />
          </div>
          ${letters.length ? `
            <div class="table-wrap">
              <table>
                <thead><tr><th>Role</th><th>Company</th><th>Tone</th><th>Format</th><th>Updated</th><th>Actions</th></tr></thead>
                <tbody>
                  ${letters.map((l) => `
                    <tr>
                      <td><strong>${escapeHtml(l.job_title)}</strong></td>
                      <td>${escapeHtml(l.company)}</td>
                      <td><span class="badge">${escapeHtml(l.tone)}</span></td>
                      <td><span class="badge">${escapeHtml(l.letter_format)}</span></td>
                      <td class="subtle">${formatDate(l.updated_at)}</td>
                      <td>
                        <div class="row-wrap">
                          <button class="btn btn-secondary btn-sm" data-cl-load="${escapeHtml(l.id)}" type="button">Edit</button>
                          <button class="btn btn-danger btn-sm" data-cl-del="${escapeHtml(l.id)}" type="button">Delete</button>
                        </div>
                      </td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          ` : `<div class="subtle">No saved cover letters yet.</div>`}
        </div>
      </div>
    `;

    document.getElementById("cl-gen-btn")?.addEventListener("click", async () => {
      const company = document.getElementById("cl-company").value.trim();
      const role = document.getElementById("cl-role").value.trim();
      if (!company || !role) {
        showToast("Enter both Job Title and Company.", "error");
        return;
      }
      const btn = document.getElementById("cl-gen-btn");
      btn.disabled = true;
      try {
        const res = await apiFetch("/api/cover-letters/generate", {
          method: "POST",
          body: JSON.stringify({
            analysis_id: appState.activeAnalysis ? appState.activeAnalysis.id : null,
            job_title: role,
            company,
            job_description: document.getElementById("cl-jd").value,
            tone: document.getElementById("cl-tone").value,
            letter_format: document.getElementById("cl-format").value,
            experience_level: appState.user?.experience_level || "fresher",
            custom_notes: document.getElementById("cl-notes").value,
          }),
        });
        activeLetter = res;
        await refreshList();
        showToast("Cover letter generated and saved.", "success");
        paint();
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btn.disabled = false;
      }
    });

    document.getElementById("cl-save-btn")?.addEventListener("click", async () => {
      const content = document.getElementById("cl-editor").value.trim();
      if (content.length < 20) {
        showToast("Cover letter must be at least 20 characters.", "error");
        return;
      }
      try {
        const saved = await apiFetch("/api/cover-letters", {
          method: "POST",
          body: JSON.stringify({
            id: activeLetter.id,
            job_title: document.getElementById("cl-role").value.trim() || "Application",
            company: document.getElementById("cl-company").value.trim() || "Company",
            tone: document.getElementById("cl-tone").value,
            letter_format: document.getElementById("cl-format").value,
            content_text: content,
          }),
        });
        activeLetter = saved;
        await refreshList();
        showToast("Cover letter saved.", "success");
        paint();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("cl-pdf-btn")?.addEventListener("click", async () => {
      const content = document.getElementById("cl-editor").value.trim();
      if (content.length < 10) {
        showToast("Generate or write a cover letter first.", "error");
        return;
      }
      try {
        const company = document.getElementById("cl-company").value.trim() || "company";
        await downloadBlob("/api/cover-letters/export-pdf", `cover_letter_${company.replace(/[^a-z0-9_-]/gi, "_")}.pdf`, {
          method: "POST",
          body: JSON.stringify({
            job_title: document.getElementById("cl-role").value.trim() || "Role",
            company,
            content_text: content,
          }),
        });
        showToast("Cover letter PDF exported.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("cl-search")?.addEventListener("input", async (e) => {
      search = e.target.value;
      await refreshList();
      paint();
    });

    container.querySelectorAll("[data-cl-load]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const found = letters.find((l) => l.id === btn.dataset.clLoad);
        if (found) {
          activeLetter = found;
          paint();
        }
      });
    });

    container.querySelectorAll("[data-cl-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiFetch(`/api/cover-letters/${btn.dataset.clDel}`, { method: "DELETE" });
        if (activeLetter.id === btn.dataset.clDel) activeLetter.id = null;
        await refreshList();
        showToast("Cover letter deleted.", "success");
        paint();
      });
    });
  }

  paint();
}

/* ---------------- MODULE 6: JOB APPLICATION TRACKER ---------------- */
export async function renderApplicationsView(container) {
  let statusFilter = "";
  let search = "";
  let editingId = null;

  async function loadAndPaint(prefill = null) {
    const data = await apiFetch(
      `/api/applications?status_filter=${encodeURIComponent(statusFilter)}&search=${encodeURIComponent(search)}`
    );
    const items = data.items || [];
    const a = data.analytics || { total: 0, by_status: {}, response_rate_pct: 0, interview_rate_pct: 0 };
    const formVal = prefill || {
      company: "", role: "", location: "", job_url: "", salary_range: "",
      status: "applied", application_date: "", interview_date: "", follow_up_date: "", notes: "",
    };

    container.innerHTML = `
      <div class="stack-md">
        <div class="grid-4">
          <div class="kpi-card"><div class="kpi-label">Total Tracked</div><div class="kpi-value">${a.total}</div></div>
          <div class="kpi-card"><div class="kpi-label">Active Interviews</div><div class="kpi-value">${a.by_status.interview || 0}</div></div>
          <div class="kpi-card"><div class="kpi-label">Response Rate</div><div class="kpi-value">${a.response_rate_pct}%</div></div>
          <div class="kpi-card"><div class="kpi-label">Interview Rate</div><div class="kpi-value">${a.interview_rate_pct}%</div></div>
        </div>

        <div class="card stack-md">
          <div class="row-between">
            <div class="card-title">${editingId ? "Edit Job Application" : "Add Job Opportunity"}</div>
            ${editingId ? `<button id="app-cancel-edit" class="btn btn-ghost btn-sm" type="button">Cancel Edit</button>` : ""}
          </div>
          <div class="grid-3">
            <div class="field"><label for="ap-company">Company *</label><input id="ap-company" value="${escapeHtml(formVal.company)}" placeholder="Company name" /></div>
            <div class="field"><label for="ap-role">Role *</label><input id="ap-role" value="${escapeHtml(formVal.role)}" placeholder="Job role" /></div>
            <div class="field">
              <label for="ap-status">Status</label>
              <select id="ap-status">
                ${["saved", "applied", "screening", "interview", "offer", "rejected"].map((s) => `<option value="${s}" ${formVal.status === s ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </div>
            <div class="field"><label for="ap-appdate">Application Date</label><input id="ap-appdate" type="date" value="${escapeHtml(formVal.application_date)}" /></div>
            <div class="field"><label for="ap-intdate">Interview Date</label><input id="ap-intdate" type="date" value="${escapeHtml(formVal.interview_date)}" /></div>
            <div class="field"><label for="ap-fudate">Follow-up Reminder Date</label><input id="ap-fudate" type="date" value="${escapeHtml(formVal.follow_up_date)}" /></div>
            <div class="field"><label for="ap-loc">Location</label><input id="ap-loc" value="${escapeHtml(formVal.location)}" placeholder="Remote / City" /></div>
            <div class="field"><label for="ap-url">Posting URL</label><input id="ap-url" value="${escapeHtml(formVal.job_url)}" placeholder="https://..." /></div>
            <div class="field"><label for="ap-sal">Compensation (Optional)</label><input id="ap-sal" value="${escapeHtml(formVal.salary_range)}" placeholder="e.g. $110k–$130k" /></div>
          </div>
          <div class="field"><label for="ap-notes">Notes & Next Steps</label><textarea id="ap-notes" rows="2" placeholder="Recruiter contact, interview focus areas...">${escapeHtml(formVal.notes)}</textarea></div>
          <div style="text-align:right;">
            <button id="ap-save" class="btn btn-primary" type="button">${editingId ? "Update Application" : "Save Application"}</button>
          </div>
        </div>

        <div class="card stack-sm">
          <div class="row-between">
            <div class="card-title">Pipeline (${items.length})</div>
            <div class="row-wrap">
              <input id="ap-search" value="${escapeHtml(search)}" placeholder="Search company or role..." style="width:200px;" />
              <select id="ap-filter" style="width:150px;">
                <option value="">All Statuses</option>
                ${["saved", "applied", "screening", "interview", "offer", "rejected"].map((s) => `<option value="${s}" ${statusFilter === s ? "selected" : ""}>${s}</option>`).join("")}
              </select>
            </div>
          </div>

          ${items.length ? `
            <div class="table-wrap">
              <table>
                <thead><tr><th>Company</th><th>Role</th><th>Status</th><th>Applied</th><th>Interview</th><th>Follow-up</th><th>Actions</th></tr></thead>
                <tbody>
                  ${items.map((item) => `
                    <tr>
                      <td><strong>${escapeHtml(item.company)}</strong><div class="subtle">${escapeHtml(item.location)}</div></td>
                      <td>${escapeHtml(item.role)}</td>
                      <td><span class="badge ${item.status === "offer" ? "badge-success" : item.status === "rejected" ? "badge-danger" : "badge-accent"}">${escapeHtml(item.status)}</span></td>
                      <td class="subtle">${escapeHtml(item.application_date || "—")}</td>
                      <td class="subtle">${escapeHtml(item.interview_date || "—")}</td>
                      <td class="subtle">${escapeHtml(item.follow_up_date || "—")}</td>
                      <td>
                        <div class="row-wrap">
                          <button class="btn btn-secondary btn-sm" data-ap-edit="${escapeHtml(item.id)}" type="button">Edit</button>
                          <button class="btn btn-danger btn-sm" data-ap-del="${escapeHtml(item.id)}" type="button">Delete</button>
                        </div>
                      </td>
                    </tr>
                  `).join("")}
                </tbody>
              </table>
            </div>
          ` : `<div class="empty-state"><h3>No matching job applications</h3><p>Save job opportunities above to track dates, interview stages, and follow-up reminders.</p></div>`}
        </div>
      </div>
    `;

    document.getElementById("ap-save")?.addEventListener("click", async () => {
      const company = document.getElementById("ap-company").value.trim();
      const role = document.getElementById("ap-role").value.trim();
      if (!company || !role) {
        showToast("Company and Role are required.", "error");
        return;
      }
      try {
        await apiFetch("/api/applications", {
          method: "POST",
          body: JSON.stringify({
            id: editingId,
            company,
            role,
            status: document.getElementById("ap-status").value,
            application_date: document.getElementById("ap-appdate").value,
            interview_date: document.getElementById("ap-intdate").value,
            follow_up_date: document.getElementById("ap-fudate").value,
            location: document.getElementById("ap-loc").value,
            job_url: document.getElementById("ap-url").value,
            salary_range: document.getElementById("ap-sal").value,
            notes: document.getElementById("ap-notes").value,
          }),
        });
        editingId = null;
        showToast("Application saved.", "success");
        await loadAndPaint();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("app-cancel-edit")?.addEventListener("click", () => {
      editingId = null;
      loadAndPaint();
    });

    document.getElementById("ap-filter")?.addEventListener("change", (e) => {
      statusFilter = e.target.value;
      loadAndPaint();
    });
    document.getElementById("ap-search")?.addEventListener("change", (e) => {
      search = e.target.value;
      loadAndPaint();
    });

    container.querySelectorAll("[data-ap-edit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const found = items.find((i) => i.id === btn.dataset.apEdit);
        if (found) {
          editingId = found.id;
          loadAndPaint(found);
        }
      });
    });

    container.querySelectorAll("[data-ap-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiFetch(`/api/applications/${btn.dataset.apDel}`, { method: "DELETE" });
        showToast("Application deleted.", "success");
        await loadAndPaint();
      });
    });
  }

  await loadAndPaint();
}

/* ---------------- MODULE 7: LINKEDIN & GITHUB REVIEW ---------------- */
export async function renderProfileReviewView(container, appState) {
  let reviews = [];
  try {
    const res = await apiFetch("/api/profile-review");
    reviews = res.items || [];
  } catch {}

  let latestReview = reviews[0] || null;

  function paint() {
    const rv = latestReview ? latestReview.review : null;
    container.innerHTML = `
      <div class="stack-md">
        <div class="notice-banner">
          Only publicly accessible GitHub profile/repository metadata and LinkedIn text you paste here are analyzed. We never access private repositories or private LinkedIn data.
        </div>
        <div class="card stack-md">
          <div class="card-title">Analyze GitHub & LinkedIn Presentation</div>
          <div class="grid-2">
            <div class="field"><label for="pr-gh">Public GitHub Profile URL or Username</label><input id="pr-gh" placeholder="https://github.com/username" /></div>
            <div class="field"><label for="pr-li-url">LinkedIn Profile URL</label><input id="pr-li-url" placeholder="https://linkedin.com/in/username" /></div>
          </div>
          <div class="field"><label for="pr-li-head">LinkedIn Headline (Paste)</label><input id="pr-li-head" placeholder="e.g. Software Engineer | Python, FastAPI, PostgreSQL" /></div>
          <div class="grid-2">
            <div class="field"><label for="pr-li-about">LinkedIn About Section (Paste)</label><textarea id="pr-li-about" rows="3" placeholder="Paste your LinkedIn About text..."></textarea></div>
            <div class="field"><label for="pr-li-exp">LinkedIn Experience Highlights (Paste)</label><textarea id="pr-li-exp" rows="3" placeholder="Paste key experience descriptions..."></textarea></div>
          </div>
          <div style="text-align:right;">
            <button id="pr-run-btn" class="btn btn-primary" type="button">Analyze Profiles</button>
          </div>
        </div>

        ${rv ? `
          <div class="grid-2">
            <div class="card stack-sm">
              <div class="row-between">
                <div class="card-title">GitHub Public Review</div>
                <span class="badge">${escapeHtml(rv.github.fetch_status)}</span>
              </div>
              ${rv.github.public_summary ? `
                <div class="subtle">
                  <strong>${escapeHtml(rv.github.public_summary.name)}</strong> • Public Repos: ${rv.github.public_summary.public_repos} • Followers: ${rv.github.public_summary.followers}
                </div>
                <div class="row-wrap">
                  ${(rv.github.detected_languages || []).map((l) => `<span class="badge badge-accent">${escapeHtml(l)}</span>`).join("")}
                </div>
              ` : ""}
              ${rv.github.error ? `<div class="subtle" style="color:var(--warning);">${escapeHtml(rv.github.error)}</div>` : ""}
              ${(rv.github.strengths || []).length ? `<div class="subtle"><strong>Strengths:</strong> ${escapeHtml(rv.github.strengths.join(" • "))}</div>` : ""}
              <div>
                <div class="subtle" style="margin-bottom:4px;">Suggested Presentation Improvements</div>
                <ul style="margin:0;padding-left:18px;font-size:0.84rem;">
                  ${(rv.github.improvements || []).map((i) => `<li>${escapeHtml(i)}</li>`).join("") || `<li>Public GitHub presentation looks solid.</li>`}
                </ul>
              </div>
            </div>

            <div class="card stack-sm">
              <div class="card-title">LinkedIn Profile Review</div>
              <div class="row-wrap">
                ${(rv.linkedin.detected_skills || []).map((s) => `<span class="badge badge-success">${escapeHtml(s)}</span>`).join("") || `<span class="subtle">Paste LinkedIn text to check skill alignment.</span>`}
              </div>
              ${(rv.linkedin.strengths || []).length ? `<div class="subtle"><strong>Strengths:</strong> ${escapeHtml(rv.linkedin.strengths.join(" • "))}</div>` : ""}
              <div>
                <div class="subtle" style="margin-bottom:4px;">Suggested Improvements</div>
                <ul style="margin:0;padding-left:18px;font-size:0.84rem;">
                  ${(rv.linkedin.improvements || []).map((i) => `<li>${escapeHtml(i)}</li>`).join("") || `<li>LinkedIn profile details look aligned.</li>`}
                </ul>
              </div>
            </div>
          </div>
        ` : ""}
      </div>
    `;

    document.getElementById("pr-run-btn")?.addEventListener("click", async () => {
      const btn = document.getElementById("pr-run-btn");
      btn.disabled = true;
      btn.textContent = "Analyzing...";
      try {
        const res = await apiFetch("/api/profile-review", {
          method: "POST",
          body: JSON.stringify({
            github_url: document.getElementById("pr-gh").value,
            linkedin_url: document.getElementById("pr-li-url").value,
            linkedin_headline: document.getElementById("pr-li-head").value,
            linkedin_about: document.getElementById("pr-li-about").value,
            linkedin_experience: document.getElementById("pr-li-exp").value,
            analysis_id: appState.activeAnalysis ? appState.activeAnalysis.id : null,
          }),
        });
        latestReview = res;
        showToast("Profile review completed.", "success");
        paint();
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        btn.disabled = false;
      }
    });
  }

  paint();
}

/* ---------------- MODULE 8: PORTFOLIO GENERATOR ---------------- */
export async function renderPortfolioView(container, appState) {
  let savedPortfolios = [];
  let state = {
    id: null,
    title: "Developer Portfolio",
    layout: "clean_developer",
    content: {
      name: appState.user?.full_name || "Your Name",
      headline: appState.user?.target_role || "Software Engineer",
      about: "",
      email: appState.user?.email || "",
      linkedin: "",
      github: "",
      skills_by_category: {},
      projects: [],
      education: [],
    },
  };
  let previewMode = "desktop";

  try {
    const res = await apiFetch("/api/portfolio");
    savedPortfolios = res.items || [];
    if (savedPortfolios.length) {
      state = JSON.parse(JSON.stringify(savedPortfolios[0]));
    } else {
      const seed = await apiFetch("/api/portfolio/from-resume", { method: "POST" });
      state.content = seed;
    }
  } catch {}

  function buildPreviewSrcdoc() {
    const c = state.content;
    const pal = state.layout === "minimal_editorial"
      ? { bg: "#ffffff", card: "#f8fafc", text: "#0f172a", muted: "#475569", accent: "#0f172a" }
      : state.layout === "dark_showcase"
        ? { bg: "#09090b", card: "#18181b", text: "#fafafa", muted: "#a1a1aa", accent: "#10b981" }
        : { bg: "#0b1020", card: "#131b2e", text: "#f1f5f9", muted: "#94a3b8", accent: "#6366f1" };

    const projs = (c.projects || []).map((p) => `
      <div style="background:${pal.card};border:1px solid rgba(148,163,184,0.2);border-radius:8px;padding:14px;">
        <strong>${escapeHtml(p.name)}</strong>
        ${p.tech ? `<div style="color:${pal.accent};font-size:12px;margin:3px 0;">${escapeHtml(p.tech)}</div>` : ""}
        <p style="margin:4px 0 0;color:${pal.muted};font-size:13px;">${escapeHtml(p.description)}</p>
      </div>
    `).join("");

    const skills = Object.entries(c.skills_by_category || {}).map(([cat, list]) => `
      <div style="background:${pal.card};border:1px solid rgba(148,163,184,0.2);border-radius:8px;padding:12px;">
        <div style="font-weight:600;font-size:13px;margin-bottom:6px;">${escapeHtml(cat)}</div>
        <div style="display:flex;flex-wrap:wrap;gap:6px;">
          ${(list || []).map((s) => `<span style="font-size:12px;padding:2px 8px;border-radius:999px;background:rgba(99,102,241,0.16);">${escapeHtml(s)}</span>`).join("")}
        </div>
      </div>
    `).join("");

    return `<!doctype html><html><body style="margin:0;font-family:Inter,sans-serif;background:${pal.bg};color:${pal.text};padding:28px 20px;line-height:1.5;">
      <div style="max-width:860px;margin:0 auto;">
        <h1 style="margin:0 0 4px;">${escapeHtml(c.name)}</h1>
        <div style="color:${pal.accent};font-weight:600;margin-bottom:10px;">${escapeHtml(c.headline)}</div>
        <p style="color:${pal.muted};margin:0 0 18px;">${escapeHtml(c.about)}</p>
        <div style="font-size:13px;margin-bottom:22px;color:${pal.accent};">${escapeHtml([c.email, c.github, c.linkedin].filter(Boolean).join("  |  "))}</div>
        <h3 style="text-transform:uppercase;font-size:12px;color:${pal.muted};letter-spacing:0.06em;">Projects</h3>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-bottom:22px;">${projs || "<p>No projects added yet.</p>"}</div>
        <h3 style="text-transform:uppercase;font-size:12px;color:${pal.muted};letter-spacing:0.06em;">Skills</h3>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-bottom:22px;">${skills || "<p>No skills added yet.</p>"}</div>
        <h3 style="text-transform:uppercase;font-size:12px;color:${pal.muted};letter-spacing:0.06em;">Education</h3>
        <ul style="color:${pal.muted};padding-left:18px;">${(c.education || []).map((e) => `<li>${escapeHtml(e)}</li>`).join("") || "<li>No education added yet.</li>"}</ul>
      </div>
    </body></html>`;
  }

  function refreshIframe() {
    const iframe = document.getElementById("pf-iframe");
    if (iframe) {
      iframe.srcdoc = buildPreviewSrcdoc();
      iframe.className = `portfolio-preview-frame ${previewMode === "mobile" ? "mobile" : ""}`;
    }
  }

  function paint() {
    const c = state.content;
    container.innerHTML = `
      <div class="stack-md">
        <div class="card row-between">
          <div class="row-wrap">
            <div class="field" style="min-width:190px;"><label>Portfolio Title</label><input id="pf-title" value="${escapeHtml(state.title)}" /></div>
            <div class="field" style="min-width:190px;">
              <label>Layout Theme</label>
              <select id="pf-layout">
                <option value="clean_developer" ${state.layout === "clean_developer" ? "selected" : ""}>Clean Developer</option>
                <option value="minimal_editorial" ${state.layout === "minimal_editorial" ? "selected" : ""}>Minimal Editorial</option>
                <option value="dark_showcase" ${state.layout === "dark_showcase" ? "selected" : ""}>Dark Showcase</option>
              </select>
            </div>
          </div>
          <div class="row-wrap">
            <button id="pf-seed-btn" class="btn btn-secondary btn-sm" type="button">Sync From Latest Resume</button>
            <button id="pf-mode-desktop" class="btn btn-sm ${previewMode === "desktop" ? "btn-primary" : "btn-secondary"}" type="button">Desktop</button>
            <button id="pf-mode-mobile" class="btn btn-sm ${previewMode === "mobile" ? "btn-primary" : "btn-secondary"}" type="button">Mobile</button>
            <button id="pf-save-btn" class="btn btn-primary btn-sm" type="button">Save Portfolio</button>
            <button id="pf-export-btn" class="btn btn-secondary btn-sm" type="button">Export HTML</button>
          </div>
        </div>

        <div class="grid-2">
          <div class="card stack-sm">
            <div class="card-title">Edit Portfolio Content</div>
            <div class="grid-2">
              <div class="field"><label>Name</label><input id="pf-name" value="${escapeHtml(c.name)}" /></div>
              <div class="field"><label>Headline</label><input id="pf-head" value="${escapeHtml(c.headline)}" /></div>
              <div class="field"><label>Email</label><input id="pf-email" value="${escapeHtml(c.email)}" /></div>
              <div class="field"><label>GitHub</label><input id="pf-gh" value="${escapeHtml(c.github)}" /></div>
            </div>
            <div class="field"><label>LinkedIn</label><input id="pf-li" value="${escapeHtml(c.linkedin)}" /></div>
            <div class="field"><label>About</label><textarea id="pf-about" rows="3">${escapeHtml(c.about)}</textarea></div>
            <div class="row-between">
              <div class="card-title">Projects</div>
              <button id="pf-add-proj" class="btn btn-secondary btn-sm" type="button">+ Add Project</button>
            </div>
            ${(c.projects || []).map((pr, idx) => `
              <div style="padding:10px;border:1px solid var(--border);border-radius:var(--radius-sm);" class="stack-sm">
                <div class="grid-2">
                  <input data-pf-proj="${idx}:name" value="${escapeHtml(pr.name)}" placeholder="Project Name" />
                  <input data-pf-proj="${idx}:tech" value="${escapeHtml(pr.tech)}" placeholder="Tech Stack" />
                </div>
                <textarea data-pf-proj="${idx}:description" rows="2" placeholder="Description">${escapeHtml(pr.description)}</textarea>
              </div>
            `).join("")}
            <div class="field">
              <label>Education (one per line)</label>
              <textarea id="pf-edu" rows="2">${escapeHtml((c.education || []).join("\n"))}</textarea>
            </div>
          </div>

          <div class="card stack-sm">
            <div class="card-title">Live Responsive Preview</div>
            <iframe id="pf-iframe" class="portfolio-preview-frame ${previewMode === "mobile" ? "mobile" : ""}" title="Portfolio live preview" sandbox="allow-same-origin"></iframe>
          </div>
        </div>
      </div>
    `;

    refreshIframe();

    document.getElementById("pf-title")?.addEventListener("input", (e) => { state.title = e.target.value; });
    document.getElementById("pf-layout")?.addEventListener("change", (e) => { state.layout = e.target.value; refreshIframe(); });
    document.getElementById("pf-name")?.addEventListener("input", (e) => { state.content.name = e.target.value; refreshIframe(); });
    document.getElementById("pf-head")?.addEventListener("input", (e) => { state.content.headline = e.target.value; refreshIframe(); });
    document.getElementById("pf-email")?.addEventListener("input", (e) => { state.content.email = e.target.value; refreshIframe(); });
    document.getElementById("pf-gh")?.addEventListener("input", (e) => { state.content.github = e.target.value; refreshIframe(); });
    document.getElementById("pf-li")?.addEventListener("input", (e) => { state.content.linkedin = e.target.value; refreshIframe(); });
    document.getElementById("pf-about")?.addEventListener("input", (e) => { state.content.about = e.target.value; refreshIframe(); });
    document.getElementById("pf-edu")?.addEventListener("input", (e) => {
      state.content.education = e.target.value.split("\n").map((s) => s.trim()).filter(Boolean);
      refreshIframe();
    });
    container.querySelectorAll("[data-pf-proj]").forEach((el) => {
      el.addEventListener("input", (e) => {
        const [idx, key] = e.target.dataset.pfProj.split(":");
        state.content.projects[Number(idx)][key] = e.target.value;
        refreshIframe();
      });
    });
    document.getElementById("pf-add-proj")?.addEventListener("click", () => {
      state.content.projects.push({ name: "", tech: "", description: "", link: "" });
      paint();
    });
    document.getElementById("pf-mode-desktop")?.addEventListener("click", () => { previewMode = "desktop"; paint(); });
    document.getElementById("pf-mode-mobile")?.addEventListener("click", () => { previewMode = "mobile"; paint(); });
    document.getElementById("pf-seed-btn")?.addEventListener("click", async () => {
      state.content = await apiFetch("/api/portfolio/from-resume", { method: "POST" });
      showToast("Synced verified resume content into portfolio.", "success");
      paint();
    });
    document.getElementById("pf-save-btn")?.addEventListener("click", async () => {
      const saved = await apiFetch("/api/portfolio", {
        method: "POST",
        body: JSON.stringify(state),
      });
      state.id = saved.id;
      showToast("Portfolio saved.", "success");
    });
    document.getElementById("pf-export-btn")?.addEventListener("click", async () => {
      await downloadBlob("/api/portfolio/export-html", `${(state.title || "portfolio").replace(/[^a-z0-9_-]/gi, "_")}.html`, {
        method: "POST",
        body: JSON.stringify({ title: state.title, layout: state.layout, content: state.content }),
      });
      showToast("Portfolio HTML exported.", "success");
    });
  }

  paint();
}

/* ---------------- MODULE 10: DOWNLOAD CENTER & PROFILE ---------------- */
export async function renderDownloadsView(container) {
  const data = await apiFetch("/api/career/downloads");
  container.innerHTML = `
    <div class="stack-md">
      <div class="card stack-sm">
        <div class="card-title">Resume Analysis Reports (${data.analyses.length})</div>
        ${data.analyses.length ? data.analyses.map((a) => `
          <div class="row-between" style="padding:8px 0;border-bottom:1px solid var(--border);">
            <div><strong>${escapeHtml(a.name)}</strong><div class="subtle">${escapeHtml(a.subtitle)}</div></div>
            <div class="row-wrap">
              <button class="btn btn-secondary btn-sm" data-dl-rep-pdf="${escapeHtml(a.id)}" data-fn="${escapeHtml(a.name)}" type="button">PDF</button>
              <button class="btn btn-secondary btn-sm" data-dl-rep-txt="${escapeHtml(a.id)}" data-fn="${escapeHtml(a.name)}" type="button">TXT</button>
            </div>
          </div>
        `).join("") : `<div class="subtle">No analysis reports available yet.</div>`}
      </div>

      <div class="grid-3">
        <div class="card stack-sm">
          <div class="card-title">Built Resume PDFs (${data.built_resumes.length})</div>
          ${data.built_resumes.map((r) => `
            <div class="row-between">
              <span>${escapeHtml(r.title)} <span class="subtle">(${escapeHtml(r.template)})</span></span>
              <button class="btn btn-secondary btn-sm" data-dl-built="${escapeHtml(r.id)}" type="button">PDF</button>
            </div>
          `).join("") || `<div class="subtle">No saved resume drafts.</div>`}
        </div>

        <div class="card stack-sm">
          <div class="card-title">Cover Letter PDFs (${data.cover_letters.length})</div>
          ${data.cover_letters.map((c) => `
            <div class="row-between">
              <span>${escapeHtml(c.company)} — ${escapeHtml(c.job_title)}</span>
              <button class="btn btn-secondary btn-sm" data-dl-cl="${escapeHtml(c.id)}" type="button">PDF</button>
            </div>
          `).join("") || `<div class="subtle">No saved cover letters.</div>`}
        </div>

        <div class="card stack-sm">
          <div class="card-title">Portfolio HTML (${data.portfolios.length})</div>
          ${data.portfolios.map((p) => `
            <div class="row-between">
              <span>${escapeHtml(p.title)}</span>
              <button class="btn btn-secondary btn-sm" data-dl-pf="${escapeHtml(p.id)}" type="button">HTML</button>
            </div>
          `).join("") || `<div class="subtle">No saved portfolios.</div>`}
        </div>
      </div>
    </div>
  `;

  container.querySelectorAll("[data-dl-rep-pdf]").forEach((btn) => {
    btn.addEventListener("click", () => downloadBlob(`/api/resumes/${btn.dataset.dlRepPdf}/export?format=pdf`, `${btn.dataset.fn}_analysis.pdf`));
  });
  container.querySelectorAll("[data-dl-rep-txt]").forEach((btn) => {
    btn.addEventListener("click", () => downloadBlob(`/api/resumes/${btn.dataset.dlRepTxt}/export?format=txt`, `${btn.dataset.fn}_analysis.txt`));
  });
  container.querySelectorAll("[data-dl-built]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const item = data.built_resumes.find((r) => r.id === btn.dataset.dlBuilt);
      if (item) await downloadBlob("/api/builder/export-pdf", `${item.title}.pdf`, { method: "POST", body: JSON.stringify({ title: item.title, template: item.template, content: item.content }) });
    });
  });
  container.querySelectorAll("[data-dl-cl]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const item = data.cover_letters.find((c) => c.id === btn.dataset.dlCl);
      if (item) await downloadBlob("/api/cover-letters/export-pdf", `cover_letter_${item.company}.pdf`, { method: "POST", body: JSON.stringify({ job_title: item.job_title, company: item.company, content_text: item.content_text }) });
    });
  });
  container.querySelectorAll("[data-dl-pf]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const item = data.portfolios.find((p) => p.id === btn.dataset.dlPf);
      if (item) await downloadBlob("/api/portfolio/export-html", `${item.title}.html`, { method: "POST", body: JSON.stringify({ title: item.title, layout: item.layout, content: item.content }) });
    });
  });
}

export function renderUserProfileView(container, appState, onUserUpdated) {
  const u = appState.user;
  container.innerHTML = `
    <div class="grid-2">
      <div class="card stack-md">
        <div class="card-title">Profile & Career Preferences</div>
        <div class="field"><label>Email Address</label><input value="${escapeHtml(u.email)}" disabled /></div>
        <div class="field"><label for="prof-name">Full Name</label><input id="prof-name" value="${escapeHtml(u.full_name)}" /></div>
        <div class="field">
          <label for="prof-role">Default Target Role</label>
          <select id="prof-role">
            ${appState.roles.map((r) => `<option value="${escapeHtml(r)}" ${r === u.target_role ? "selected" : ""}>${escapeHtml(r)}</option>`).join("")}
          </select>
        </div>
        <div class="field">
          <label for="prof-exp">Experience Level</label>
          <select id="prof-exp">
            <option value="fresher" ${u.experience_level === "fresher" ? "selected" : ""}>Fresher / Student / Entry-Level</option>
            <option value="experienced" ${u.experience_level === "experienced" ? "selected" : ""}>Experienced Professional</option>
          </select>
        </div>
        <button id="prof-save" class="btn btn-primary" type="button">Save Profile</button>
      </div>

      <div class="card stack-md">
        <div class="card-title">Security & Password</div>
        <div class="field"><label for="pw-cur">Current Password</label><input id="pw-cur" type="password" /></div>
        <div class="field"><label for="pw-new">New Password (min 8 characters)</label><input id="pw-new" type="password" minlength="8" /></div>
        <button id="pw-save" class="btn btn-secondary" type="button">Update Password</button>
      </div>
    </div>
  `;

  document.getElementById("prof-save")?.addEventListener("click", async () => {
    try {
      const res = await apiFetch("/api/auth/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: document.getElementById("prof-name").value,
          target_role: document.getElementById("prof-role").value,
          experience_level: document.getElementById("prof-exp").value,
        }),
      });
      onUserUpdated(res.user);
      showToast("Profile updated.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("pw-save")?.addEventListener("click", async () => {
    try {
      await apiFetch("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: document.getElementById("pw-cur").value,
          new_password: document.getElementById("pw-new").value,
        }),
      });
      document.getElementById("pw-cur").value = "";
      document.getElementById("pw-new").value = "";
      showToast("Password changed successfully.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}
