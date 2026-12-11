"""Explainable ATS scoring and Job Description Intelligence."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.services.nlp_service import extract_skills
from backend.services.taxonomy import ROLE_PROFILES, SKILL_TO_CATEGORY

METHODOLOGY_DISCLAIMER = (
    "This score measures transparent structural, readability, and keyword alignment against "
    "the selected role or job description. It is not an employer's proprietary ATS decision "
    "and does not predict hiring probability."
)

YEARS_RE = re.compile(r"(\d+)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", re.IGNORECASE)
EDU_KEYWORDS = {
    "phd": ["phd", "doctorate"],
    "master": ["master", "m.s", "m.tech", "msc", "mba"],
    "bachelor": ["bachelor", "b.s", "b.tech", "b.e", "bsc", "undergraduate", "degree"],
}


def parse_job_description(jd_text: str, job_title: str = "") -> Dict[str, Any]:
    """Extract required vs. preferred skills, years of experience, and education requirements from a JD."""
    lines = [ln.strip() for ln in jd_text.splitlines() if ln.strip()]
    preferred_markers = ("preferred", "nice to have", "bonus", "plus", "optional", "desirable")
    required_markers = ("required", "requirements", "must have", "qualifications", "minimum", "responsibilities")

    required_chunks: List[str] = []
    preferred_chunks: List[str] = []
    mode = "required"

    for line in lines:
        low = line.lower()
        if any(m in low for m in preferred_markers):
            mode = "preferred"
        elif any(m in low for m in required_markers):
            mode = "required"

        if mode == "preferred":
            preferred_chunks.append(line)
        else:
            required_chunks.append(line)

    all_jd_skills = extract_skills(jd_text)["all_skills"]
    req_skills = extract_skills("\n".join(required_chunks))["all_skills"]
    pref_skills = [
        s for s in extract_skills("\n".join(preferred_chunks))["all_skills"]
        if s not in req_skills
    ]

    if not req_skills and all_jd_skills:
        req_skills = all_jd_skills

    years_matches = [int(y) for y in YEARS_RE.findall(jd_text)]
    min_years = min(years_matches) if years_matches else None

    low_jd = jd_text.lower()
    education_reqs: List[str] = []
    for level, terms in EDU_KEYWORDS.items():
        if any(t in low_jd for t in terms):
            education_reqs.append(level)

    # Extract notable domain terms beyond taxonomy via lightweight noun-ish phrases
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]{2,24}\b", jd_text)
    stopwords = {
        "the", "and", "for", "with", "that", "this", "will", "you", "are", "our",
        "from", "have", "has", "your", "team", "work", "experience", "skills",
        "ability", "strong", "using", "build", "role", "job", "requirements",
        "preferred", "required", "years", "knowledge", "understanding",
    }
    freq: Dict[str, int] = {}
    for tok in tokens:
        low = tok.lower()
        if low in stopwords or len(low) < 3:
            continue
        freq[tok] = freq.get(tok, 0) + 1
    top_keywords = [k for k, _ in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:15]]

    return {
        "job_title": job_title.strip() or (lines[0][:80] if lines else "Target Role"),
        "required_skills": req_skills,
        "preferred_skills": pref_skills,
        "all_skills": all_jd_skills,
        "min_years_experience": min_years,
        "education_requirements": education_reqs,
        "top_keywords": top_keywords,
    }


def _compute_tfidf_similarity(text_a: str, text_b: str) -> Optional[float]:
    if not text_a.strip() or not text_b.strip():
        return None
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=1500)
        mat = vec.fit_transform([text_a, text_b])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        return round(max(0.0, min(1.0, sim)) * 100.0, 1)
    except Exception:
        return None


def compute_ats_analysis(
    raw_text: str,
    structured: Dict[str, Any],
    skills_data: Dict[str, Any],
    readability: Dict[str, Any],
    target_role: str,
    jd_parsed: Optional[Dict[str, Any]] = None,
    jd_raw_text: str = "",
) -> Dict[str, Any]:
    """Compute an explainable 6-component ATS score breakdown and independent resume quality score."""
    resume_skills: Set[str] = set(skills_data["all_skills"])

    if jd_parsed:
        required = list(jd_parsed.get("required_skills", []))
        preferred = list(jd_parsed.get("preferred_skills", []))
        edu_reqs = list(jd_parsed.get("education_requirements", []))
        context_label = jd_parsed.get("job_title") or target_role
    else:
        profile = ROLE_PROFILES.get(target_role, ROLE_PROFILES["Software Engineer"])
        required = list(profile["required"])
        preferred = list(profile["preferred"])
        edu_reqs = list(profile["education"])
        context_label = target_role

    matched_required = [s for s in required if s in resume_skills]
    missing_required = [s for s in required if s not in resume_skills]
    matched_preferred = [s for s in preferred if s in resume_skills]
    missing_preferred = [s for s in preferred if s not in resume_skills]

    # 1. Required Skills Match (35%)
    if required:
        req_score = round((len(matched_required) / len(required)) * 100)
        req_evidence = f"Matched {len(matched_required)} of {len(required)} required skills for {context_label}."
    else:
        req_score = 75 if resume_skills else 30
        req_evidence = "No explicit required skills detected; baseline scored from extracted taxonomy skills."

    # 2. Preferred Skills Alignment (10%)
    if preferred:
        pref_score = round((len(matched_preferred) / len(preferred)) * 100)
        pref_evidence = f"Matched {len(matched_preferred)} of {len(preferred)} preferred/bonus skills."
    else:
        pref_score = min(100, len(resume_skills) * 10)
        pref_evidence = f"Detected {len(resume_skills)} verified taxonomy skills across categories."

    # 3. Experience Relevance & Impact (20%)
    exp_items = structured.get("experience_items", [])
    proj_items = structured.get("project_items", [])
    exp_points = 0
    if exp_items:
        exp_points += 45
    elif proj_items:
        exp_points += 25
    exp_points += min(30, round(readability.get("action_verb_ratio", 0.0) * 40))
    exp_points += min(25, round(readability.get("quantified_ratio", 0.0) * 50))
    exp_score = min(100, exp_points)
    exp_evidence = (
        f"Experience lines: {len(exp_items)}, Project lines: {len(proj_items)}, "
        f"Action-verb bullets: {readability.get('action_verb_bullets', 0)}/{readability.get('bullet_count', 0)}, "
        f"Quantified bullets: {readability.get('quantified_bullets', 0)}/{readability.get('bullet_count', 0)}."
    )

    # 4. Education Alignment (10%)
    edu_items = structured.get("education_items", [])
    edu_text = " ".join(edu_items).lower()
    if edu_items:
        if edu_reqs and any(term in edu_text or term in raw_text.lower() for term in edu_reqs):
            edu_score = 100
            edu_evidence = "Education section present and aligns with target qualification keywords."
        else:
            edu_score = 80
            edu_evidence = "Education section detected."
    else:
        edu_score = 30
        edu_evidence = "No dedicated Education section detected."

    # 5. Section Completeness (15%)
    contact = structured.get("contact", {})
    present_checks = {
        "Email": bool(contact.get("emails")),
        "Phone": bool(contact.get("phones")),
        "Summary": bool(structured["sections"].get("summary")),
        "Skills": bool(skills_data["all_skills"]),
        "Experience": bool(exp_items),
        "Education": bool(edu_items),
        "Projects/Certs": bool(proj_items or structured.get("certification_items")),
    }
    section_score = round((sum(1 for v in present_checks.values() if v) / len(present_checks)) * 100)
    missing_parts = [k for k, v in present_checks.items() if not v]
    section_evidence = (
        "All core sections present."
        if not missing_parts
        else f"Missing or undetected: {', '.join(missing_parts)}."
    )

    # 6. Formatting & Readability Compatibility (10%)
    word_count = readability.get("word_count", 0)
    fmt_points = 100
    if word_count < 180:
        fmt_points -= 35
    elif word_count > 1200:
        fmt_points -= 15
    if readability.get("bullet_count", 0) == 0:
        fmt_points -= 20
    issue_penalty = min(25, len(readability.get("issues", [])) * 6)
    fmt_points -= issue_penalty
    fmt_score = max(0, min(100, fmt_points))
    fmt_evidence = (
        f"{word_count} words, {readability.get('bullet_count', 0)} bullet points, "
        f"Flesch reading ease {readability.get('flesch_reading_ease', 0)}, "
        f"{len(readability.get('issues', []))} style/spelling notices."
    )

    components = [
        {
            "name": "Required Skills Match",
            "weight": 0.35,
            "score": req_score,
            "weighted_contribution": round(req_score * 0.35, 1),
            "formula": "(matched_required / total_required) * 100",
            "evidence": req_evidence,
        },
        {
            "name": "Preferred Skills Alignment",
            "weight": 0.10,
            "score": pref_score,
            "weighted_contribution": round(pref_score * 0.10, 1),
            "formula": "(matched_preferred / total_preferred) * 100",
            "evidence": pref_evidence,
        },
        {
            "name": "Experience & Impact",
            "weight": 0.20,
            "score": exp_score,
            "weighted_contribution": round(exp_score * 0.20, 1),
            "formula": "Experience presence (45) + action verbs (30) + quantified metrics (25)",
            "evidence": exp_evidence,
        },
        {
            "name": "Education Alignment",
            "weight": 0.10,
            "score": edu_score,
            "weighted_contribution": round(edu_score * 0.10, 1),
            "formula": "Education section presence & qualification keyword match",
            "evidence": edu_evidence,
        },
        {
            "name": "Section Completeness",
            "weight": 0.15,
            "score": section_score,
            "weighted_contribution": round(section_score * 0.15, 1),
            "formula": "(present_core_sections / 7) * 100",
            "evidence": section_evidence,
        },
        {
            "name": "Formatting & Readability",
            "weight": 0.10,
            "score": fmt_score,
            "weighted_contribution": round(fmt_score * 0.10, 1),
            "formula": "100 - length/bullet/grammar penalties",
            "evidence": fmt_evidence,
        },
    ]

    ats_score = round(sum(c["weighted_contribution"] for c in components))
    quality_score = round(
        (section_score * 0.35) + (exp_score * 0.35) + (fmt_score * 0.30)
    )
    semantic_similarity = _compute_tfidf_similarity(raw_text, jd_raw_text) if jd_raw_text else None

    recommendations: List[str] = []
    if missing_required:
        recommendations.append(
            f"Address missing required skills (only add ones you genuinely know or build projects with): {', '.join(missing_required[:6])}."
        )
    if missing_preferred:
        recommendations.append(
            f"Consider developing or highlighting preferred skills if applicable: {', '.join(missing_preferred[:5])}."
        )
    if readability.get("quantified_ratio", 0.0) < 0.25:
        recommendations.append(
            "Strengthen experience/project bullets with accurate measurable outcomes (latency, users, accuracy, or throughput)."
        )
    if readability.get("weak_phrases_found"):
        recommendations.append(
            "Replace passive phrases (" + ", ".join(readability["weak_phrases_found"][:3]) + ") using the AI Improvement Studio."
        )
    if missing_parts:
        recommendations.append(
            f"Add or clearly label missing sections: {', '.join(missing_parts)}."
        )

    missing_by_category = {
        "technical": [s for s in (missing_required + missing_preferred) if SKILL_TO_CATEGORY.get(s) != "Soft Skills"],
        "soft": [s for s in (missing_required + missing_preferred) if SKILL_TO_CATEGORY.get(s) == "Soft Skills"],
    }

    return {
        "ats_score": max(0, min(100, ats_score)),
        "quality_score": max(0, min(100, quality_score)),
        "semantic_similarity": semantic_similarity,
        "target_context": context_label,
        "matched_required_skills": matched_required,
        "missing_required_skills": missing_required,
        "matched_preferred_skills": matched_preferred,
        "missing_preferred_skills": missing_preferred,
        "missing_by_category": missing_by_category,
        "components": components,
        "recommendations": recommendations,
        "methodology_disclaimer": METHODOLOGY_DISCLAIMER,
    }
