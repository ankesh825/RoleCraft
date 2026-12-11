"""LinkedIn and GitHub public profile analyzer with strict privacy & anti-fabrication rules."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from backend.services.nlp_service import extract_skills

TRANSPARENCY_NOTICE = (
    "Privacy & Truthfulness Guarantee: Only publicly accessible GitHub profile/repository metadata "
    "and profile text you explicitly pasted were analyzed. No private repositories, private LinkedIn "
    "data, or unverified contributions were accessed or invented."
)


def _extract_github_username(github_url: str) -> Optional[str]:
    raw = (github_url or "").strip()
    if not raw:
        return None
    if not raw.startswith(("http://", "https://")) and "/" not in raw:
        candidate = raw.lstrip("@")
        return candidate if re.match(r"^[a-zA-Z0-9-]{1,39}$", candidate) else None
    parsed = urlparse(raw if raw.startswith("http") else f"https://{raw}")
    if "github.com" not in parsed.netloc.lower():
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if not parts:
        return None
    username = parts[0]
    return username if re.match(r"^[a-zA-Z0-9-]{1,39}$", username) else None


def _fetch_public_github(username: str) -> Dict[str, Any]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "RoleCraft-AI-Platform"}
    try:
        with httpx.Client(timeout=5.0, headers=headers) as client:
            user_resp = client.get(f"https://api.github.com/users/{username}")
            if user_resp.status_code == 404:
                return {"status": "not_found", "error": f"Public GitHub user '{username}' was not found."}
            if user_resp.status_code == 403:
                return {"status": "rate_limited", "error": "GitHub public API rate limit reached; try again later."}
            user_resp.raise_for_status()
            profile = user_resp.json()

            repos_resp = client.get(
                f"https://api.github.com/users/{username}/repos",
                params={"sort": "updated", "per_page": 10, "type": "owner"},
            )
            repos = repos_resp.json() if repos_resp.status_code == 200 else []
            return {"status": "fetched", "profile": profile, "repos": repos}
    except Exception as exc:
        return {"status": "unavailable", "error": f"Could not reach public GitHub API ({type(exc).__name__})."}


def analyze_profiles(
    github_url: str = "",
    linkedin_url: str = "",
    linkedin_headline: str = "",
    linkedin_about: str = "",
    linkedin_experience: str = "",
    resume_skills: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Inspect accessible public GitHub info + user-provided LinkedIn content."""
    resume_skill_set = set(resume_skills or [])

    # --- GitHub Analysis ---
    github_section: Dict[str, Any] = {
        "provided_url": github_url.strip(),
        "fetch_status": "not_provided",
        "username": None,
        "public_summary": None,
        "top_repositories": [],
        "detected_languages": [],
        "strengths": [],
        "improvements": [],
    }

    gh_user = _extract_github_username(github_url)
    if github_url.strip() and not gh_user:
        github_section["fetch_status"] = "invalid_url"
        github_section["improvements"].append("Provide a valid public GitHub profile URL (e.g. https://github.com/username).")
    elif gh_user:
        github_section["username"] = gh_user
        fetched = _fetch_public_github(gh_user)
        github_section["fetch_status"] = fetched["status"]
        if fetched["status"] == "fetched":
            p = fetched["profile"]
            repos = fetched["repos"]
            langs = sorted({r.get("language") for r in repos if r.get("language")})
            repos_with_desc = sum(1 for r in repos if (r.get("description") or "").strip())
            repos_with_homepage = sum(1 for r in repos if (r.get("homepage") or "").strip())

            github_section["public_summary"] = {
                "name": p.get("name") or gh_user,
                "bio": p.get("bio") or "",
                "public_repos": p.get("public_repos", 0),
                "followers": p.get("followers", 0),
                "blog": p.get("blog") or "",
                "location": p.get("location") or "",
            }
            github_section["detected_languages"] = langs
            github_section["top_repositories"] = [
                {
                    "name": r.get("name"),
                    "description": r.get("description") or "No description provided",
                    "language": r.get("language") or "Unspecified",
                    "stars": r.get("stargazers_count", 0),
                    "url": r.get("html_url"),
                }
                for r in repos[:6]
            ]

            if (p.get("bio") or "").strip():
                github_section["strengths"].append("Public GitHub bio is populated.")
            else:
                github_section["improvements"].append("Add a concise 1-line bio on your GitHub profile summarizing your engineering focus.")

            if repos:
                if repos_with_desc < len(repos):
                    github_section["improvements"].append(
                        f"{len(repos) - repos_with_desc} of {len(repos)} recent public repositories lack a description—add 1-sentence summaries and topics."
                    )
                else:
                    github_section["strengths"].append("All inspected public repositories include descriptions.")
                if repos_with_homepage == 0:
                    github_section["improvements"].append("Add live demo links or documentation URLs in repository metadata where available.")
            else:
                github_section["improvements"].append("No public owned repositories found; publish and document 2–3 original projects with clear READMEs.")

            unlisted_on_resume = [l for l in langs if l not in resume_skill_set]
            if unlisted_on_resume:
                github_section["improvements"].append(
                    f"Public repositories show languages ({', '.join(unlisted_on_resume)}) not highlighted in your latest resume—add them only if you are interview-ready in them."
                )
        else:
            github_section["error"] = fetched.get("error", "GitHub lookup unavailable.")
            github_section["improvements"].append(
                "Ensure your GitHub profile has a clear bio, pinned repositories with architecture READMEs, and setup instructions."
            )

    # --- LinkedIn Analysis (strictly user-provided text + URL validation) ---
    combined_li = "\n".join(p for p in [linkedin_headline, linkedin_about, linkedin_experience] if p.strip())
    li_skills = extract_skills(combined_li)["all_skills"] if combined_li else []
    li_strengths: List[str] = []
    li_improvements: List[str] = []

    if linkedin_url.strip():
        if "linkedin.com/in/" in linkedin_url.lower():
            li_strengths.append("LinkedIn profile URL format is valid and clean for resume headers.")
        else:
            li_improvements.append("Use a custom LinkedIn /in/username URL rather than a generic search or long numeric link.")

    if linkedin_headline.strip():
        hl_len = len(linkedin_headline.strip())
        if hl_len >= 25:
            li_strengths.append("Headline has strong descriptive length.")
        else:
            li_improvements.append("Expand your LinkedIn headline beyond a single title to include your target role and core verified skills (e.g. 'Software Engineer | Python, FastAPI, SQL').")
    else:
        li_improvements.append("Paste your LinkedIn headline to evaluate role & keyword clarity.")

    if linkedin_about.strip():
        about_words = len(linkedin_about.split())
        if about_words >= 45:
            li_strengths.append(f"About section provides solid context ({about_words} words).")
        else:
            li_improvements.append("Expand your LinkedIn About section to 2–3 short paragraphs covering focus area, verified stack, and types of problems you solve.")
    else:
        li_improvements.append("Add or paste your LinkedIn About section for structural feedback.")

    if linkedin_experience.strip() and not re.search(r"\d", linkedin_experience):
        li_improvements.append("Include accurate measurable outcomes in your LinkedIn experience bullets where verifiable.")

    if resume_skill_set and combined_li:
        missing_from_li = [s for s in sorted(resume_skill_set) if s not in set(li_skills)]
        if missing_from_li:
            li_improvements.append(
                f"Skills present on your resume but not mentioned in pasted LinkedIn text: {', '.join(missing_from_li[:6])}."
            )

    return {
        "github": github_section,
        "linkedin": {
            "provided_url": linkedin_url.strip(),
            "detected_skills": li_skills,
            "strengths": li_strengths,
            "improvements": li_improvements,
        },
        "transparency_notice": TRANSPARENCY_NOTICE,
    }
