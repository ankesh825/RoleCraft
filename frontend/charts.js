import { escapeHtml } from "./api.js";

export function renderScoreRing(label, score) {
  const safeScore = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 38;
  const circ = 2 * Math.PI * radius;
  const offset = circ - (safeScore / 100) * circ;
  const color = safeScore >= 75 ? "var(--success)" : safeScore >= 55 ? "var(--warning)" : "var(--danger)";

  return `
    <div class="card" style="display:flex;align-items:center;gap:16px;">
      <svg width="96" height="96" viewBox="0 0 96 96" aria-label="${escapeHtml(label)} ${safeScore} out of 100">
        <circle cx="48" cy="48" r="${radius}" fill="none" stroke="var(--bg-muted)" stroke-width="8"></circle>
        <circle cx="48" cy="48" r="${radius}" fill="none" stroke="${color}" stroke-width="8"
          stroke-linecap="round" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
          transform="rotate(-90 48 48)"></circle>
        <text x="48" y="53" text-anchor="middle" fill="var(--text)" font-size="18" font-weight="700">${safeScore}</text>
      </svg>
      <div>
        <div class="kpi-label">${escapeHtml(label)}</div>
        <div style="font-size:0.86rem;color:var(--text-muted);margin-top:4px;">Out of 100</div>
      </div>
    </div>
  `;
}

export function renderTrendChart(history) {
  if (!history || history.length === 0) {
    return `<div class="subtle">Analyze at least one resume to plot your score trend.</div>`;
  }

  const width = 540;
  const height = 180;
  const padX = 36;
  const padY = 22;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const pts = history.map((item, idx) => {
    const x = history.length === 1 ? padX + innerW / 2 : padX + (idx / (history.length - 1)) * innerW;
    const yAts = padY + innerH - (Math.max(0, Math.min(100, item.ats_score)) / 100) * innerH;
    const yQual = padY + innerH - (Math.max(0, Math.min(100, item.quality_score)) / 100) * innerH;
    return { x, yAts, yQual, item };
  });

  const atsPath = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.yAts.toFixed(1)}`).join(" ");
  const qualPath = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.yQual.toFixed(1)}`).join(" ");

  const gridLines = [0, 25, 50, 75, 100].map((v) => {
    const y = padY + innerH - (v / 100) * innerH;
    return `
      <line x1="${padX}" y1="${y}" x2="${width - padX}" y2="${y}" stroke="var(--border)" stroke-dasharray="3,3" />
      <text x="6" y="${y + 4}" fill="var(--text-subtle)" font-size="10">${v}</text>
    `;
  }).join("");

  const dots = pts.map((p) => `
    <circle cx="${p.x}" cy="${p.yAts}" r="4" fill="var(--accent)">
      <title>${escapeHtml(p.item.filename)} ATS: ${p.item.ats_score}</title>
    </circle>
    <circle cx="${p.x}" cy="${p.yQual}" r="3.5" fill="var(--success)">
      <title>${escapeHtml(p.item.filename)} Quality: ${p.item.quality_score}</title>
    </circle>
  `).join("");

  return `
    <svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;display:block;" role="img" aria-label="ATS and quality score trend chart">
      ${gridLines}
      ${pts.length > 1 ? `<path d="${atsPath}" fill="none" stroke="var(--accent)" stroke-width="2.5" />` : ""}
      ${pts.length > 1 ? `<path d="${qualPath}" fill="none" stroke="var(--success)" stroke-width="2" stroke-dasharray="4,3" />` : ""}
      ${dots}
    </svg>
    <div class="row-wrap" style="margin-top:8px;font-size:0.78rem;color:var(--text-muted);">
      <span><span style="display:inline-block;width:10px;height:3px;background:var(--accent);vertical-align:middle;margin-right:5px;"></span>ATS Match Score</span>
      <span><span style="display:inline-block;width:10px;height:3px;background:var(--success);vertical-align:middle;margin-right:5px;"></span>Resume Quality Score</span>
    </div>
  `;
}

export function renderCategoryBars(distribution) {
  const entries = Object.entries(distribution || {});
  if (entries.length === 0) {
    return `<div class="subtle">No skill categories detected yet.</div>`;
  }
  const maxVal = Math.max(...entries.map(([, v]) => v), 1);
  return `
    <div class="stack-sm">
      ${entries.map(([cat, count]) => {
        const pct = Math.round((count / maxVal) * 100);
        return `
          <div>
            <div class="row-between" style="font-size:0.82rem;margin-bottom:4px;">
              <span>${escapeHtml(cat)}</span>
              <span class="mono muted">${count}</span>
            </div>
            <div class="progress-track">
              <div class="progress-fill" style="width:${pct}%"></div>
            </div>
          </div>
        `;
      }).join("")}
    </div>
  `;
}
