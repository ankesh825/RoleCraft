import { apiFetch, downloadBlob, escapeHtml, formatDate, showToast } from "./api.js";

const DEFAULT_TEMPLATES = [
  { id: "minimal_ats", name: "Minimal ATS-Friendly", accent: "#111827", summary_heading: "PROFESSIONAL SUMMARY", section_order: ["summary", "skills", "experience", "projects", "education", "certifications"] },
  { id: "modern", name: "Modern Professional", accent: "#4F46E5", summary_heading: "PROFESSIONAL SUMMARY", section_order: ["summary", "experience", "projects", "education", "skills", "certifications"] },
  { id: "software_developer", name: "Software Developer", accent: "#2563EB", summary_heading: "ENGINEERING SUMMARY", section_order: ["summary", "skills", "experience", "projects", "education", "certifications"] },
  { id: "data_scientist", name: "Data Scientist", accent: "#0891B2", summary_heading: "DATA & ANALYTICS PROFILE", section_order: ["summary", "skills", "projects", "experience", "education", "certifications"] },
  { id: "academic", name: "Academic", accent: "#0F766E", summary_heading: "RESEARCH & ACADEMIC PROFILE", section_order: ["summary", "education", "projects", "experience", "skills", "certifications"] },
  { id: "fresher", name: "Fresher / Entry-Level", accent: "#4F46E5", summary_heading: "CAREER OBJECTIVE", section_order: ["summary", "education", "skills", "projects", "experience", "certifications"] },
  { id: "experienced", name: "Experienced Professional", accent: "#1E293B", summary_heading: "EXECUTIVE SUMMARY", section_order: ["summary", "experience", "skills", "projects", "education", "certifications"] },
  { id: "internship", name: "Internship Applicant", accent: "#7C3AED", summary_heading: "CAREER OBJECTIVE", section_order: ["summary", "education", "projects", "skills", "experience", "certifications"] },
  { id: "management", name: "Management & Business", accent: "#0F172A", summary_heading: "LEADERSHIP SUMMARY", section_order: ["summary", "experience", "education", "skills", "projects", "certifications"] },
];

function defaultResumeState() {
  return {
    id: null,
    title: "Software Engineer Resume",
    template: "modern",
    content: {
      personal: {
        full_name: "",
        headline: "",
        email: "",
        phone: "",
        location: "",
        linkedin: "",
        github: "",
      },
      summary: "",
      experience: [{ role: "", company: "", period: "", bullets: [""] }],
      education: [{ degree: "", institution: "", year: "", details: "" }],
      projects: [{ name: "", tech: "", description: "" }],
      skills: [],
      certifications: [],
      customization: {
        accent_color: "#4F46E5",
        font_scale: 1.0,
        summary_heading: "PROFESSIONAL SUMMARY",
        section_order: ["summary", "experience", "projects", "education", "skills", "certifications"],
      },
    },
  };
}

let builderState = defaultResumeState();
let savedDrafts = [];
let availableTemplates = DEFAULT_TEMPLATES;

function getTemplateMeta(tplId) {
  return availableTemplates.find((t) => t.id === tplId) || DEFAULT_TEMPLATES[1];
}

export function renderResumePreviewHtml(state) {
  const c = state.content;
  const p = c.personal || {};
  const tplMeta = getTemplateMeta(state.template);
  const custom = c.customization || {};
  const accent = custom.accent_color || tplMeta.accent || "#4F46E5";
  const fontScale = Number(custom.font_scale || 1.0);
  const summaryHeading = custom.summary_heading || tplMeta.summary_heading || "PROFESSIONAL SUMMARY";
  const order = (custom.section_order && custom.section_order.length)
    ? custom.section_order
    : tplMeta.section_order;

  const contactParts = [p.email, p.phone, p.location, p.linkedin, p.github].filter((v) => v && v.trim());

  const expHtml = (c.experience || [])
    .filter((e) => e.role || e.company || (e.bullets || []).some((b) => b.trim()))
    .map((e) => `
      <div class="rs-item">
        <div class="rs-item-head">
          <span>${escapeHtml([e.role, e.company].filter(Boolean).join(" — "))}</span>
          <span class="rs-item-period">${escapeHtml(e.period || "")}</span>
        </div>
        ${(e.bullets || []).some((b) => b.trim()) ? `
          <ul class="rs-bullets">
            ${(e.bullets || []).filter((b) => b.trim()).map((b) => `<li>${escapeHtml(b)}</li>`).join("")}
          </ul>
        ` : ""}
      </div>
    `).join("");

  const projHtml = (c.projects || [])
    .filter((pr) => pr.name || pr.description)
    .map((pr) => `
      <div class="rs-item">
        <div class="rs-item-head">
          <span>${escapeHtml(pr.name || "Project")}</span>
          <span class="rs-item-period">${escapeHtml(pr.tech || "")}</span>
        </div>
        ${pr.description ? `<div>${escapeHtml(pr.description)}</div>` : ""}
      </div>
    `).join("");

  const eduHtml = (c.education || [])
    .filter((ed) => ed.degree || ed.institution)
    .map((ed) => `
      <div class="rs-item">
        <div class="rs-item-head">
          <span>${escapeHtml([ed.degree, ed.institution].filter(Boolean).join(" — "))}</span>
          <span class="rs-item-period">${escapeHtml(ed.year || "")}</span>
        </div>
        ${ed.details ? `<div>${escapeHtml(ed.details)}</div>` : ""}
      </div>
    `).join("");

  const skillsClean = (c.skills || []).map((s) => s.trim()).filter(Boolean);
  const certsClean = (c.certifications || []).map((s) => s.trim()).filter(Boolean);

  const sectionBlocks = {
    summary: c.summary ? `<div class="rs-sec"><div class="rs-sec-title">${escapeHtml(summaryHeading)}</div><div>${escapeHtml(c.summary)}</div></div>` : "",
    experience: expHtml ? `<div class="rs-sec"><div class="rs-sec-title">Experience</div>${expHtml}</div>` : "",
    projects: projHtml ? `<div class="rs-sec"><div class="rs-sec-title">Projects</div>${projHtml}</div>` : "",
    education: eduHtml ? `<div class="rs-sec"><div class="rs-sec-title">Education</div>${eduHtml}</div>` : "",
    skills: skillsClean.length ? `<div class="rs-sec"><div class="rs-sec-title">Technical Skills</div><div>${escapeHtml(skillsClean.join(", "))}</div></div>` : "",
    certifications: certsClean.length ? `<div class="rs-sec"><div class="rs-sec-title">Certifications & Achievements</div><ul class="rs-bullets">${certsClean.map((cert) => `<li>${escapeHtml(cert)}</li>`).join("")}</ul></div>` : "",
  };

  return `
    <div class="resume-sheet tpl-${escapeHtml(state.template)}" style="--rs-accent:${escapeHtml(accent)};--rs-scale:${fontScale};">
      <div class="rs-name">${escapeHtml(p.full_name || "Your Full Name")}</div>
      ${p.headline ? `<div class="rs-headline">${escapeHtml(p.headline)}</div>` : ""}
      <div class="rs-contact">${escapeHtml(contactParts.join("  |  ") || "email@domain.com  |  +1 555-0100  |  City, Country")}</div>
      ${order.map((key) => sectionBlocks[key] || "").join("")}
    </div>
  `;
}

export async function renderBuilderView(container, getLatestAnalysis) {
  try {
    const [draftsRes, tplRes] = await Promise.all([
      apiFetch("/api/builder"),
      apiFetch("/api/builder/templates").catch(() => ({ templates: DEFAULT_TEMPLATES })),
    ]);
    savedDrafts = draftsRes.items || [];
    if (tplRes.templates && tplRes.templates.length) {
      availableTemplates = tplRes.templates;
    }
  } catch {
    savedDrafts = [];
  }

  function refreshPreview() {
    const previewEl = document.getElementById("builder-preview-mount");
    if (previewEl) {
      previewEl.innerHTML = renderResumePreviewHtml(builderState);
    }
  }

  function paint() {
    const c = builderState.content;
    const p = c.personal;
    const custom = c.customization || (c.customization = { ...defaultResumeState().content.customization });
    const tplMeta = getTemplateMeta(builderState.template);

    container.innerHTML = `
      <div class="stack-md">
        <div class="card builder-controls no-print">
          <div class="row-between">
            <div class="row-wrap">
              <div class="field" style="min-width:190px;">
                <label for="b-title">Draft Title</label>
                <input id="b-title" value="${escapeHtml(builderState.title)}" placeholder="e.g. Backend Engineer CV" />
              </div>
              <div class="field" style="min-width:210px;">
                <label for="b-template">Template (9 Professional Styles)</label>
                <select id="b-template">
                  ${availableTemplates.map((t) => `<option value="${escapeHtml(t.id)}" ${builderState.template === t.id ? "selected" : ""}>${escapeHtml(t.name)}</option>`).join("")}
                </select>
              </div>
              <div class="field" style="min-width:140px;">
                <label for="b-heading">Intro Heading</label>
                <select id="b-heading">
                  <option value="PROFESSIONAL SUMMARY" ${custom.summary_heading === "PROFESSIONAL SUMMARY" ? "selected" : ""}>Professional Summary</option>
                  <option value="CAREER OBJECTIVE" ${custom.summary_heading === "CAREER OBJECTIVE" ? "selected" : ""}>Career Objective (Fresher)</option>
                  <option value="ENGINEERING SUMMARY" ${custom.summary_heading === "ENGINEERING SUMMARY" ? "selected" : ""}>Engineering Summary</option>
                  <option value="EXECUTIVE SUMMARY" ${custom.summary_heading === "EXECUTIVE SUMMARY" ? "selected" : ""}>Executive Summary</option>
                </select>
              </div>
              <div class="field" style="width:76px;">
                <label for="b-accent">Accent</label>
                <input id="b-accent" type="color" value="${escapeHtml(custom.accent_color || tplMeta.accent)}" style="height:37px;padding:2px;" />
              </div>
              <div class="field" style="width:120px;">
                <label for="b-scale">Text Size (${Number(custom.font_scale || 1).toFixed(2)}x)</label>
                <input id="b-scale" type="range" min="0.85" max="1.15" step="0.05" value="${Number(custom.font_scale || 1)}" />
              </div>
            </div>
            <div class="row-wrap">
              <button id="b-import-latest" class="btn btn-secondary btn-sm" type="button">Import Latest Resume</button>
              <button id="b-new" class="btn btn-ghost btn-sm" type="button">New Blank</button>
              <button id="b-save" class="btn btn-primary btn-sm" type="button">Save Draft</button>
              <button id="b-export-pdf" class="btn btn-secondary btn-sm" type="button">Export PDF</button>
              <button id="b-print" class="btn btn-secondary btn-sm" type="button">Print</button>
            </div>
          </div>
          <div class="subtle" style="margin-top:8px;">Template description: ${escapeHtml(tplMeta.description || "")}</div>

          ${savedDrafts.length ? `
            <div class="row-wrap" style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border);">
              <span class="subtle">Saved Drafts:</span>
              ${savedDrafts.map((d) => `
                <span class="badge">
                  <button class="btn-ghost" data-load-draft="${escapeHtml(d.id)}" style="background:none;border:none;color:inherit;cursor:pointer;padding:0;font:inherit;" type="button">
                    ${escapeHtml(d.title)} (${escapeHtml(d.template)}) • ${formatDate(d.updated_at)}
                  </button>
                  <button class="btn-ghost" data-del-draft="${escapeHtml(d.id)}" style="background:none;border:none;color:var(--danger);cursor:pointer;padding:0 0 0 4px;" type="button" title="Delete draft">&times;</button>
                </span>
              `).join("")}
            </div>
          ` : ""}
        </div>

        <div class="builder-split">
          <div class="stack-md builder-controls no-print">
            <div class="card stack-sm">
              <div class="card-title">Personal Information</div>
              <div class="grid-2">
                <div class="field"><label>Full Name</label><input data-personal="full_name" value="${escapeHtml(p.full_name)}" /></div>
                <div class="field"><label>Headline</label><input data-personal="headline" value="${escapeHtml(p.headline)}" placeholder="e.g. Full Stack Software Engineer" /></div>
                <div class="field"><label>Email</label><input data-personal="email" value="${escapeHtml(p.email)}" /></div>
                <div class="field"><label>Phone</label><input data-personal="phone" value="${escapeHtml(p.phone)}" /></div>
                <div class="field"><label>Location</label><input data-personal="location" value="${escapeHtml(p.location)}" /></div>
                <div class="field"><label>LinkedIn</label><input data-personal="linkedin" value="${escapeHtml(p.linkedin)}" /></div>
              </div>
              <div class="field"><label>GitHub / Portfolio</label><input data-personal="github" value="${escapeHtml(p.github)}" /></div>
            </div>

            <div class="card stack-sm">
              <div class="row-between">
                <div class="card-title">Summary / Career Objective</div>
                <button id="b-ai-summary" class="btn btn-secondary btn-sm" type="button">Refine with AI Studio</button>
              </div>
              <textarea id="b-summary" rows="3" placeholder="Concise 2-3 sentence summary or fresher career objective grounded in verified experience...">${escapeHtml(c.summary)}</textarea>
            </div>

            <div class="card stack-sm">
              <div class="card-header" style="margin-bottom:0;">
                <div class="card-title">Experience</div>
                <button id="b-add-exp" class="btn btn-secondary btn-sm" type="button">+ Add Role</button>
              </div>
              ${c.experience.map((exp, idx) => `
                <div class="stack-sm" style="padding:12px;border:1px solid var(--border);border-radius:var(--radius-sm);">
                  <div class="row-between">
                    <span class="subtle">Role #${idx + 1}</span>
                    <button class="btn btn-ghost btn-sm" data-rm-exp="${idx}" type="button">Remove</button>
                  </div>
                  <div class="grid-2">
                    <input data-exp="${idx}:role" value="${escapeHtml(exp.role)}" placeholder="Job Title" />
                    <input data-exp="${idx}:company" value="${escapeHtml(exp.company)}" placeholder="Company / Organization" />
                  </div>
                  <input data-exp="${idx}:period" value="${escapeHtml(exp.period)}" placeholder="May 2024 – Present" />
                  <div class="field">
                    <label>Bullet Points (one per line)</label>
                    <textarea data-exp-bullets="${idx}" rows="3" placeholder="Built REST endpoints using Python and SQL...">${escapeHtml((exp.bullets || []).join("\n"))}</textarea>
                  </div>
                </div>
              `).join("")}
            </div>

            <div class="card stack-sm">
              <div class="card-header" style="margin-bottom:0;">
                <div class="card-title">Projects</div>
                <button id="b-add-proj" class="btn btn-secondary btn-sm" type="button">+ Add Project</button>
              </div>
              ${c.projects.map((proj, idx) => `
                <div class="stack-sm" style="padding:12px;border:1px solid var(--border);border-radius:var(--radius-sm);">
                  <div class="row-between">
                    <span class="subtle">Project #${idx + 1}</span>
                    <button class="btn btn-ghost btn-sm" data-rm-proj="${idx}" type="button">Remove</button>
                  </div>
                  <div class="grid-2">
                    <input data-proj="${idx}:name" value="${escapeHtml(proj.name)}" placeholder="Project Name" />
                    <input data-proj="${idx}:tech" value="${escapeHtml(proj.tech)}" placeholder="Tech Stack" />
                  </div>
                  <textarea data-proj="${idx}:description" rows="2" placeholder="What you built and verified outcome...">${escapeHtml(proj.description)}</textarea>
                </div>
              `).join("")}
            </div>

            <div class="card stack-sm">
              <div class="card-header" style="margin-bottom:0;">
                <div class="card-title">Education</div>
                <button id="b-add-edu" class="btn btn-secondary btn-sm" type="button">+ Add Education</button>
              </div>
              ${c.education.map((ed, idx) => `
                <div class="stack-sm" style="padding:12px;border:1px solid var(--border);border-radius:var(--radius-sm);">
                  <div class="row-between">
                    <span class="subtle">Education #${idx + 1}</span>
                    <button class="btn btn-ghost btn-sm" data-rm-edu="${idx}" type="button">Remove</button>
                  </div>
                  <div class="grid-2">
                    <input data-edu="${idx}:degree" value="${escapeHtml(ed.degree)}" placeholder="Degree / Program" />
                    <input data-edu="${idx}:institution" value="${escapeHtml(ed.institution)}" placeholder="University / School" />
                  </div>
                  <div class="grid-2">
                    <input data-edu="${idx}:year" value="${escapeHtml(ed.year)}" placeholder="2022 – 2026" />
                    <input data-edu="${idx}:details" value="${escapeHtml(ed.details)}" placeholder="GPA / Coursework (optional)" />
                  </div>
                </div>
              `).join("")}
            </div>

            <div class="card stack-sm">
              <div class="field">
                <label for="b-skills">Technical & Soft Skills (comma-separated)</label>
                <input id="b-skills" value="${escapeHtml((c.skills || []).join(", "))}" placeholder="Python, FastAPI, SQL, Docker, Git" />
              </div>
              <div class="field">
                <label for="b-certs">Certifications & Achievements (one per line)</label>
                <textarea id="b-certs" rows="2" placeholder="Only include verified certifications or awards">${escapeHtml((c.certifications || []).join("\n"))}</textarea>
              </div>
            </div>
          </div>

          <div>
            <div id="builder-preview-mount">${renderResumePreviewHtml(builderState)}</div>
          </div>
        </div>
      </div>
    `;

    bindEvents();
  }

  function bindEvents() {
    document.getElementById("b-title")?.addEventListener("input", (e) => {
      builderState.title = e.target.value;
    });
    document.getElementById("b-template")?.addEventListener("change", (e) => {
      builderState.template = e.target.value;
      const meta = getTemplateMeta(builderState.template);
      builderState.content.customization = {
        ...builderState.content.customization,
        accent_color: meta.accent,
        summary_heading: meta.summary_heading,
        section_order: meta.section_order,
      };
      paint();
    });
    document.getElementById("b-heading")?.addEventListener("change", (e) => {
      builderState.content.customization.summary_heading = e.target.value;
      refreshPreview();
    });
    document.getElementById("b-accent")?.addEventListener("input", (e) => {
      builderState.content.customization.accent_color = e.target.value;
      refreshPreview();
    });
    document.getElementById("b-scale")?.addEventListener("input", (e) => {
      builderState.content.customization.font_scale = Number(e.target.value);
      refreshPreview();
    });
    document.getElementById("b-summary")?.addEventListener("input", (e) => {
      builderState.content.summary = e.target.value;
      refreshPreview();
    });
    document.getElementById("b-ai-summary")?.addEventListener("click", async () => {
      const mode = builderState.content.customization.summary_heading === "CAREER OBJECTIVE" ? "objective" : "summary";
      const seed = builderState.content.summary.trim() || `Candidate targeting ${builderState.content.personal.headline || "Software Engineer"} roles with skills in ${(builderState.content.skills || []).slice(0, 5).join(", ") || "software development"}.`;
      try {
        const res = await apiFetch("/api/studio/improve", {
          method: "POST",
          body: JSON.stringify({
            mode,
            text: seed,
            target_role: builderState.content.personal.headline || "Software Engineer",
            context: (builderState.content.skills || []).slice(0, 6).join(", "),
          }),
        });
        builderState.content.summary = res.improved;
        document.getElementById("b-summary").value = res.improved;
        refreshPreview();
        showToast(`Refined ${mode} using ${res.provider_used}.`, "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("b-skills")?.addEventListener("input", (e) => {
      builderState.content.skills = e.target.value.split(",").map((s) => s.trim()).filter(Boolean);
      refreshPreview();
    });
    document.getElementById("b-certs")?.addEventListener("input", (e) => {
      builderState.content.certifications = e.target.value.split("\n").map((s) => s.trim()).filter(Boolean);
      refreshPreview();
    });

    container.querySelectorAll("[data-personal]").forEach((el) => {
      el.addEventListener("input", (e) => {
        builderState.content.personal[e.target.dataset.personal] = e.target.value;
        refreshPreview();
      });
    });

    container.querySelectorAll("[data-exp]").forEach((el) => {
      el.addEventListener("input", (e) => {
        const [idx, key] = e.target.dataset.exp.split(":");
        builderState.content.experience[Number(idx)][key] = e.target.value;
        refreshPreview();
      });
    });

    container.querySelectorAll("[data-exp-bullets]").forEach((el) => {
      el.addEventListener("input", (e) => {
        const idx = Number(e.target.dataset.expBullets);
        builderState.content.experience[idx].bullets = e.target.value.split("\n");
        refreshPreview();
      });
    });

    container.querySelectorAll("[data-proj]").forEach((el) => {
      el.addEventListener("input", (e) => {
        const [idx, key] = e.target.dataset.proj.split(":");
        builderState.content.projects[Number(idx)][key] = e.target.value;
        refreshPreview();
      });
    });

    container.querySelectorAll("[data-edu]").forEach((el) => {
      el.addEventListener("input", (e) => {
        const [idx, key] = e.target.dataset.edu.split(":");
        builderState.content.education[Number(idx)][key] = e.target.value;
        refreshPreview();
      });
    });

    document.getElementById("b-add-exp")?.addEventListener("click", () => {
      builderState.content.experience.push({ role: "", company: "", period: "", bullets: [""] });
      paint();
    });
    document.getElementById("b-add-proj")?.addEventListener("click", () => {
      builderState.content.projects.push({ name: "", tech: "", description: "" });
      paint();
    });
    document.getElementById("b-add-edu")?.addEventListener("click", () => {
      builderState.content.education.push({ degree: "", institution: "", year: "", details: "" });
      paint();
    });

    container.querySelectorAll("[data-rm-exp]").forEach((el) => {
      el.addEventListener("click", () => {
        builderState.content.experience.splice(Number(el.dataset.rmExp), 1);
        paint();
      });
    });
    container.querySelectorAll("[data-rm-proj]").forEach((el) => {
      el.addEventListener("click", () => {
        builderState.content.projects.splice(Number(el.dataset.rmProj), 1);
        paint();
      });
    });
    container.querySelectorAll("[data-rm-edu]").forEach((el) => {
      el.addEventListener("click", () => {
        builderState.content.education.splice(Number(el.dataset.rmEdu), 1);
        paint();
      });
    });

    document.getElementById("b-new")?.addEventListener("click", () => {
      builderState = defaultResumeState();
      paint();
    });

    document.getElementById("b-import-latest")?.addEventListener("click", () => {
      const latest = getLatestAnalysis();
      if (!latest) {
        showToast("Analyze a resume first to import verified fields.", "error");
        return;
      }
      const st = latest.structured || {};
      const ct = st.contact || {};
      builderState.title = `${latest.target_role} Resume`;
      builderState.content.personal.full_name = st.candidate_name || builderState.content.personal.full_name;
      builderState.content.personal.headline = latest.target_role || builderState.content.personal.headline;
      builderState.content.personal.email = (ct.emails || [])[0] || "";
      builderState.content.personal.phone = (ct.phones || [])[0] || "";
      builderState.content.personal.linkedin = (ct.linkedin || [])[0] || "";
      builderState.content.personal.github = (ct.github || [])[0] || "";
      builderState.content.summary = (st.sections && st.sections.summary) || "";
      builderState.content.skills = (st.skills && st.skills.all_skills) || [];
      if ((st.bullets || []).length) {
        builderState.content.experience = [
          {
            role: latest.target_role,
            company: "Imported from Resume",
            period: "",
            bullets: st.bullets.slice(0, 6),
          },
        ];
      }
      if ((st.project_items || []).length) {
        builderState.content.projects = st.project_items.slice(0, 4).map((pLine, i) => ({
          name: `Project ${i + 1}`,
          tech: "",
          description: pLine,
        }));
      }
      if ((st.education_items || []).length) {
        builderState.content.education = [
          { degree: st.education_items[0] || "", institution: st.education_items[1] || "", year: "", details: "" },
        ];
      }
      paint();
      showToast("Imported verified contact, summary, projects, and skills.", "success");
    });

    document.getElementById("b-save")?.addEventListener("click", async () => {
      try {
        const saved = await apiFetch("/api/builder", {
          method: "POST",
          body: JSON.stringify(builderState),
        });
        builderState.id = saved.id;
        showToast("Resume draft saved.", "success");
        await renderBuilderView(container, getLatestAnalysis);
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("b-export-pdf")?.addEventListener("click", async () => {
      try {
        const filename = `${(builderState.title || "resume").replace(/[^a-z0-9_-]/gi, "_")}.pdf`;
        await downloadBlob("/api/builder/export-pdf", filename, {
          method: "POST",
          body: JSON.stringify({
            title: builderState.title,
            template: builderState.template,
            content: builderState.content,
          }),
        });
        showToast("PDF exported.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("b-print")?.addEventListener("click", () => {
      window.print();
    });

    container.querySelectorAll("[data-load-draft]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const found = savedDrafts.find((d) => d.id === btn.dataset.loadDraft);
        if (found) {
          builderState = JSON.parse(JSON.stringify(found));
          if (!builderState.content.customization) {
            const meta = getTemplateMeta(builderState.template);
            builderState.content.customization = {
              accent_color: meta.accent,
              font_scale: 1.0,
              summary_heading: meta.summary_heading,
              section_order: meta.section_order,
            };
          }
          paint();
          showToast(`Loaded "${found.title}".`, "info");
        }
      });
    });

    container.querySelectorAll("[data-del-draft]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/builder/${btn.dataset.delDraft}`, { method: "DELETE" });
          if (builderState.id === btn.dataset.delDraft) builderState.id = null;
          showToast("Draft deleted.", "success");
          await renderBuilderView(container, getLatestAnalysis);
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  paint();
}
