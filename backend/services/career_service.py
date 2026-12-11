"""Skills Gap Analyzer and Career Recommendation Engine."""

from __future__ import annotations

from typing import Any, Dict, List, Set

from backend.services.taxonomy import LEARNING_RESOURCES, ROLE_PROFILES, SKILL_TO_CATEGORY


def analyze_skills_gap(
    detected_skills: List[str],
    target_role: str,
    completed_skills: Set[str],
    custom_required: List[str] | None = None,
    custom_preferred: List[str] | None = None,
) -> Dict[str, Any]:
    """Compare verified & completed skills against target requirements and build a realistic roadmap."""
    profile = ROLE_PROFILES.get(target_role, ROLE_PROFILES["Software Engineer"])
    required = list(custom_required) if custom_required is not None else list(profile["required"])
    preferred = list(custom_preferred) if custom_preferred is not None else list(profile["preferred"])

    verified_set = set(detected_skills) | set(completed_skills)

    matched_skills: List[Dict[str, str]] = []
    missing_technical: List[Dict[str, Any]] = []
    missing_soft: List[Dict[str, Any]] = []

    def _classify_missing(skill: str, priority: str) -> None:
        cat = SKILL_TO_CATEGORY.get(skill, "Other")
        resource = LEARNING_RESOURCES.get(
            skill,
            {
                "title": f"Official {skill} Documentation & Practice Exercises",
                "url": f"https://developer.mozilla.org/en-US/search?q={skill.replace(' ', '+')}",
                "provider": "Public Documentation",
            },
        )
        item = {
            "skill": skill,
            "category": cat,
            "priority": priority,
            "completed": skill in completed_skills,
            "resource": resource,
        }
        if cat == "Soft Skills":
            missing_soft.append(item)
        else:
            missing_technical.append(item)

    for skill in required:
        if skill in verified_set:
            matched_skills.append(
                {
                    "skill": skill,
                    "category": SKILL_TO_CATEGORY.get(skill, "Other"),
                    "source": "resume" if skill in detected_skills else "completed_tracker",
                }
            )
        else:
            _classify_missing(skill, "High (Required)")

    for skill in preferred:
        if skill in verified_set and not any(m["skill"] == skill for m in matched_skills):
            matched_skills.append(
                {
                    "skill": skill,
                    "category": SKILL_TO_CATEGORY.get(skill, "Other"),
                    "source": "resume" if skill in detected_skills else "completed_tracker",
                }
            )
        elif skill not in verified_set and skill not in required:
            _classify_missing(skill, "Medium (Preferred)")

    high_priority = [s["skill"] for s in missing_technical + missing_soft if "High" in s["priority"]]
    med_priority = [s["skill"] for s in missing_technical + missing_soft if "Medium" in s["priority"]]

    roadmap = [
        {
            "phase": "Phase 1 — Core Foundations (Weeks 1–3)",
            "focus_skills": high_priority[:3],
            "goal": "Close high-priority required skill gaps with official documentation and small focused exercises.",
        },
        {
            "phase": "Phase 2 — Applied Project Integration (Weeks 4–6)",
            "focus_skills": high_priority[3:] + med_priority[:2],
            "goal": "Build and test a real portfolio project combining your existing stack with newly learned skills.",
        },
        {
            "phase": "Phase 3 — Production Polish & Verification (Weeks 7–8)",
            "focus_skills": med_priority[2:5],
            "goal": "Add automated tests, documentation, and measurable benchmarks before updating your resume.",
        },
    ]

    total_target = len(set(required) | set(preferred))
    readiness_pct = round((len(matched_skills) / max(1, total_target)) * 100)

    return {
        "target_role": target_role,
        "readiness_percentage": min(100, readiness_pct),
        "matched_skills": matched_skills,
        "missing_technical": missing_technical,
        "missing_soft": missing_soft,
        "roadmap": roadmap,
        "recommended_projects": list(profile.get("projects", [])),
        "integrity_note": "Completed skills reflect items you manually marked as studied; never list unverified certifications on your resume.",
    }


def recommend_careers(
    detected_skills: List[str],
    structured: Dict[str, Any],
    raw_text: str,
) -> List[Dict[str, Any]]:
    """Recommend suitable roles grounded strictly in verified resume skills and background."""
    skill_set = set(detected_skills)
    has_exp = bool(structured.get("experience_items"))
    has_edu = bool(structured.get("education_items"))
    low_text = raw_text.lower()

    recommendations: List[Dict[str, Any]] = []
    for role_name, profile in ROLE_PROFILES.items():
        req = list(profile["required"])
        pref = list(profile["preferred"])
        matched_req = [s for s in req if s in skill_set]
        matched_pref = [s for s in pref if s in skill_set]
        missing_req = [s for s in req if s not in skill_set]

        req_ratio = len(matched_req) / max(1, len(req))
        pref_ratio = len(matched_pref) / max(1, len(pref))
        fit_score = round((req_ratio * 0.72 + pref_ratio * 0.28) * 100)

        reasons: List[str] = []
        if matched_req:
            reasons.append(f"Matches {len(matched_req)}/{len(req)} core skills: {', '.join(matched_req)}.")
        if matched_pref:
            reasons.append(f"Includes complementary tools: {', '.join(matched_pref[:4])}.")
        if not reasons:
            reasons.append("Entry exploration path; foundational skills need to be built first.")

        missing_qualifications: List[str] = []
        if missing_req:
            missing_qualifications.append(f"Core skills to develop: {', '.join(missing_req)}.")
        if not has_exp and profile["min_years"] >= 1:
            missing_qualifications.append("Add internship, freelance, or substantial engineering project experience.")
        if not has_edu and not any(e in low_text for e in profile["education"]):
            missing_qualifications.append("Clarify relevant academic degree or structured coursework.")

        guidance = (
            "Strong immediate alignment — tailor your summary and project bullets to highlight these exact skills."
            if fit_score >= 65
            else "Viable transition target — focus on 1–2 missing core skills and ship a verifiable project first."
            if fit_score >= 40
            else "Longer-term stretch role — build core fundamentals via the Skills Gap Roadmap before applying."
        )

        recommendations.append(
            {
                "role": role_name,
                "fit_score": fit_score,
                "summary": profile["summary"],
                "matched_skills": matched_req + matched_pref,
                "missing_skills": missing_req,
                "why_relevant": reasons,
                "missing_qualifications": missing_qualifications,
                "suggested_projects": profile["projects"],
                "career_guidance": guidance,
            }
        )

    recommendations.sort(key=lambda r: (-r["fit_score"], r["role"]))
    return recommendations
