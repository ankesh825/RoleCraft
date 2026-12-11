"""Portfolio Generator from verified resume information with responsive layouts and standalone HTML export."""

from __future__ import annotations

import html
from typing import Any, Dict, List


def portfolio_from_resume(structured_resume: Dict[str, Any], target_role: str = "Software Engineer") -> Dict[str, Any]:
    """Build an editable portfolio payload strictly from verified resume content."""
    contact = structured_resume.get("contact", {})
    skills_by_cat = structured_resume.get("skills", {}).get("by_category", {})
    projects_raw = structured_resume.get("project_items", [])
    education_raw = structured_resume.get("education_items", [])

    projects: List[Dict[str, str]] = []
    for idx, line in enumerate(projects_raw[:6], start=1):
        if " - " in line or " – " in line:
            sep = " – " if " – " in line else " - "
            title, desc = line.split(sep, 1)
        else:
            title, desc = f"Project {idx}", line
        projects.append({"name": title.strip()[:90], "tech": "", "description": desc.strip(), "link": ""})

    return {
        "name": structured_resume.get("candidate_name") or "Your Name",
        "headline": target_role,
        "about": structured_resume.get("sections", {}).get("summary") or f"Focused on {target_role} projects and verified engineering fundamentals.",
        "email": (contact.get("emails") or [""])[0],
        "linkedin": (contact.get("linkedin") or [""])[0],
        "github": (contact.get("github") or [""])[0],
        "skills_by_category": skills_by_cat,
        "projects": projects,
        "education": education_raw[:5],
    }


def render_portfolio_html(content: Dict[str, Any], layout: str = "clean_developer") -> str:
    """Render a standalone, responsive, accessible HTML5 portfolio page."""
    esc = html.escape
    name = esc(content.get("name", "Portfolio"))
    headline = esc(content.get("headline", ""))
    about = esc(content.get("about", ""))
    email = esc(content.get("email", ""))
    linkedin = esc(content.get("linkedin", ""))
    github = esc(content.get("github", ""))
    skills_by_cat: Dict[str, List[str]] = content.get("skills_by_category", {})
    projects: List[Dict[str, str]] = content.get("projects", [])
    education: List[str] = content.get("education", [])

    palette = {
        "clean_developer": {"bg": "#0b1020", "card": "#131b2e", "text": "#f1f5f9", "muted": "#94a3b8", "accent": "#6366f1"},
        "minimal_editorial": {"bg": "#ffffff", "card": "#f8fafc", "text": "#0f172a", "muted": "#475569", "accent": "#0f172a"},
        "dark_showcase": {"bg": "#09090b", "card": "#18181b", "text": "#fafafa", "muted": "#a1a1aa", "accent": "#10b981"},
    }.get(layout, {"bg": "#0b1020", "card": "#131b2e", "text": "#f1f5f9", "muted": "#94a3b8", "accent": "#6366f1"})

    projects_html = "".join(
        f"""
        <article class="card">
          <h3>{esc(p.get('name', 'Project'))}</h3>
          {f'<div class="tech">{esc(p.get("tech", ""))}</div>' if p.get("tech") else ''}
          <p>{esc(p.get('description', ''))}</p>
          {f'<a href="{esc(p.get("link", ""))}" target="_blank" rel="noopener noreferrer">View Project &rarr;</a>' if p.get("link") else ''}
        </article>
        """
        for p in projects
    ) or '<p class="muted">Add verified projects to showcase your work.</p>'

    skills_html = "".join(
        f"""
        <div class="card">
          <h4>{esc(cat)}</h4>
          <div class="tags">{"".join(f'<span class="tag">{esc(s)}</span>' for s in items)}</div>
        </div>
        """
        for cat, items in skills_by_cat.items() if items
    ) or '<p class="muted">No categorized skills added yet.</p>'

    edu_html = "".join(f"<li>{esc(e)}</li>" for e in education) or "<li class='muted'>Add your education background.</li>"

    contact_links = []
    if email:
        contact_links.append(f'<a href="mailto:{email}">{email}</a>')
    if github:
        href = github if github.startswith("http") else f"https://{github}"
        contact_links.append(f'<a href="{href}" target="_blank" rel="noopener noreferrer">GitHub</a>')
    if linkedin:
        href = linkedin if linkedin.startswith("http") else f"https://{linkedin}"
        contact_links.append(f'<a href="{href}" target="_blank" rel="noopener noreferrer">LinkedIn</a>')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — Portfolio</title>
  <style>
    :root {{ --bg:{palette['bg']}; --card:{palette['card']}; --text:{palette['text']}; --muted:{palette['muted']}; --accent:{palette['accent']}; }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background:var(--bg); color:var(--text); line-height:1.6; }}
    .wrap {{ max-width: 960px; margin: 0 auto; padding: 48px 20px; }}
    header {{ padding-bottom: 28px; border-bottom: 1px solid rgba(148,163,184,0.2); margin-bottom: 32px; }}
    h1 {{ margin: 0 0 6px; font-size: clamp(1.8rem, 4vw, 2.6rem); letter-spacing: -0.02em; }}
    .headline {{ color: var(--accent); font-weight: 600; font-size: 1.05rem; margin-bottom: 12px; }}
    .muted {{ color: var(--muted); }}
    section {{ margin-bottom: 36px; }}
    h2 {{ font-size: 1.1rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin: 0 0 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 16px; }}
    .card {{ background: var(--card); border: 1px solid rgba(148,163,184,0.18); border-radius: 10px; padding: 18px; }}
    .card h3, .card h4 {{ margin: 0 0 6px; }}
    .tech {{ font-size: 0.82rem; color: var(--accent); margin-bottom: 8px; }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .tag {{ font-size: 0.8rem; padding: 3px 9px; border-radius: 999px; background: rgba(99,102,241,0.14); color: var(--text); }}
    a {{ color: var(--accent); text-decoration: none; font-weight: 500; }}
    a:hover {{ text-decoration: underline; }}
    .links {{ display: flex; flex-wrap: wrap; gap: 16px; margin-top: 12px; }}
    ul {{ padding-left: 18px; margin: 0; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>{name}</h1>
      <div class="headline">{headline}</div>
      <p class="muted">{about}</p>
      <div class="links">{" ".join(contact_links)}</div>
    </header>
    <section>
      <h2>Projects</h2>
      <div class="grid">{projects_html}</div>
    </section>
    <section>
      <h2>Skills</h2>
      <div class="grid">{skills_html}</div>
    </section>
    <section>
      <h2>Education</h2>
      <div class="card"><ul>{edu_html}</ul></div>
    </section>
    <footer class="muted" style="font-size:0.82rem;border-top:1px solid rgba(148,163,184,0.2);padding-top:18px;">
      Generated from verified resume data &bull; {name}
    </footer>
  </div>
</body>
</html>"""
