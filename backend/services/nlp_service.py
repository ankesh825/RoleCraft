"""NLP analysis: skill extraction, categorization, grammar/spelling, readability, and section feedback."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Set

from backend.services.taxonomy import (
    ALL_SKILLS,
    SKILL_SYNONYMS,
    SKILL_TO_CATEGORY,
    STRONG_ACTION_VERBS,
    WEAK_PHRASES,
)

COMMON_TYPOS: Dict[str, str] = {
    "recieved": "received",
    "managment": "management",
    "experiance": "experience",
    "responsable": "responsible",
    "developement": "development",
    "langauge": "language",
    "seperate": "separate",
    "occured": "occurred",
    "achievment": "achievement",
    "sucessful": "successful",
    "profecient": "proficient",
    "performace": "performance",
    "colaboration": "collaboration",
    "technolgies": "technologies",
    "enviroment": "environment",
    "implimented": "implemented",
    "optmized": "optimized",
    "databse": "database",
    "algoritm": "algorithm",
    "refrence": "reference",
}

QUANTIFIED_RE = re.compile(r"(\d+(?:\.\d+)?\s*%|\$\s*\d+|\b\d+[xX]\b|\b\d{2,}\+?\s*(?:users|clients|requests|ms|hrs|hours|days|projects|teams|endpoints|records))")
REPEATED_WORD_RE = re.compile(r"\b([a-zA-Z]+)\s+\1\b", re.IGNORECASE)
FIRST_PERSON_RE = re.compile(r"\b(I|me|my|mine|myself)\b")
VOWEL_GROUP_RE = re.compile(r"[aeiouy]+", re.IGNORECASE)


def _skill_pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term.lower())
    return re.compile(rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_+#])", re.IGNORECASE)


def extract_skills(raw_text: str) -> Dict[str, Any]:
    """Extract canonical skills using boundary-safe regex and synonym normalization."""
    lower = raw_text.lower()
    found: Set[str] = set()

    for skill in ALL_SKILLS:
        if _skill_pattern(skill).search(lower):
            found.add(skill)

    for alias, canonical in SKILL_SYNONYMS.items():
        if _skill_pattern(alias).search(lower):
            found.add(canonical)

    sorted_skills = sorted(found, key=lambda s: (SKILL_TO_CATEGORY.get(s, "Other"), s))
    by_category: Dict[str, List[str]] = {}
    technical_skills: List[str] = []
    soft_skills: List[str] = []

    for skill in sorted_skills:
        cat = SKILL_TO_CATEGORY.get(skill, "Other")
        by_category.setdefault(cat, []).append(skill)
        if cat == "Soft Skills":
            soft_skills.append(skill)
        else:
            technical_skills.append(skill)

    return {
        "all_skills": sorted_skills,
        "technical_skills": technical_skills,
        "soft_skills": soft_skills,
        "by_category": by_category,
    }


def _count_syllables(word: str) -> int:
    clean = re.sub(r"[^a-zA-Z]", "", word)
    if not clean:
        return 1
    groups = len(VOWEL_GROUP_RE.findall(clean))
    if clean.lower().endswith("e") and groups > 1:
        groups -= 1
    return max(1, groups)


def analyze_grammar_and_readability(raw_text: str, bullets: List[str]) -> Dict[str, Any]:
    """Compute readability metrics, impact ratios, and concrete grammar/style issues."""
    words = re.findall(r"[A-Za-z0-9+#.-]+", raw_text)
    word_count = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?\n]+", raw_text) if len(s.strip().split()) >= 3]
    sentence_count = max(1, len(sentences))
    avg_sentence_length = round(word_count / sentence_count, 1)

    alpha_words = [w for w in words if re.search(r"[A-Za-z]", w)]
    total_syllables = sum(_count_syllables(w) for w in alpha_words)
    if alpha_words:
        flesch_ease = round(
            206.835 - 1.015 * (len(alpha_words) / sentence_count) - 84.6 * (total_syllables / len(alpha_words)),
            1,
        )
    else:
        flesch_ease = 0.0
    flesch_ease = max(0.0, min(100.0, flesch_ease))

    issues: List[Dict[str, str]] = []

    # Check common typos
    lower_tokens = re.findall(r"\b[a-zA-Z]+\b", raw_text.lower())
    seen_typos: Set[str] = set()
    for token in lower_tokens:
        if token in COMMON_TYPOS and token not in seen_typos:
            seen_typos.add(token)
            issues.append(
                {
                    "type": "spelling",
                    "severity": "warning",
                    "found": token,
                    "suggestion": f"Replace '{token}' with '{COMMON_TYPOS[token]}'.",
                }
            )

    # Check repeated words
    for m in REPEATED_WORD_RE.finditer(raw_text):
        issues.append(
            {
                "type": "grammar",
                "severity": "warning",
                "found": m.group(0),
                "suggestion": f"Remove duplicated word in '{m.group(0)}'.",
            }
        )

    # Check first-person pronouns
    first_person_hits = FIRST_PERSON_RE.findall(raw_text)
    if first_person_hits:
        issues.append(
            {
                "type": "style",
                "severity": "info",
                "found": ", ".join(sorted(set(first_person_hits))[:4]),
                "suggestion": "Avoid first-person pronouns ('I', 'my', 'me') in resume prose; use concise action-first phrasing.",
            }
        )

    # Check weak phrases
    lower_text = raw_text.lower()
    weak_found = [p for p in WEAK_PHRASES if p in lower_text]
    if weak_found:
        issues.append(
            {
                "type": "impact",
                "severity": "warning",
                "found": ", ".join(weak_found[:4]),
                "suggestion": "Replace passive phrases ('" + "', '".join(weak_found[:3]) + "') with direct action verbs like Engineered, Implemented, or Reduced.",
            }
        )

    # Bullet metrics
    action_verb_bullets = 0
    quantified_bullets = 0
    for bullet in bullets:
        first_word = (bullet.strip().split() or [""])[0].lower().rstrip(",.:;")
        if first_word in STRONG_ACTION_VERBS:
            action_verb_bullets += 1
        if QUANTIFIED_RE.search(bullet):
            quantified_bullets += 1

    if bullets:
        action_verb_ratio = round(action_verb_bullets / len(bullets), 2)
        quantified_ratio = round(quantified_bullets / len(bullets), 2)
    else:
        action_verb_ratio = 0.0
        quantified_ratio = 0.0
        if word_count > 80:
            issues.append(
                {
                    "type": "formatting",
                    "severity": "warning",
                    "found": "No bullet points detected",
                    "suggestion": "Use concise bullet points under Experience and Projects so ATS parsers and recruiters can scan achievements quickly.",
                }
            )

    if word_count < 180:
        issues.append(
            {
                "type": "completeness",
                "severity": "warning",
                "found": f"{word_count} words",
                "suggestion": "Resume text is quite brief (<180 words). Expand experience or project impact details.",
            }
        )
    elif word_count > 1200:
        issues.append(
            {
                "type": "conciseness",
                "severity": "info",
                "found": f"{word_count} words",
                "suggestion": "Resume exceeds 1,200 words. Tighten older or redundant bullets to keep it focused.",
            }
        )

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "avg_sentence_length": avg_sentence_length,
        "flesch_reading_ease": flesch_ease,
        "bullet_count": len(bullets),
        "action_verb_bullets": action_verb_bullets,
        "action_verb_ratio": action_verb_ratio,
        "quantified_bullets": quantified_bullets,
        "quantified_ratio": quantified_ratio,
        "weak_phrases_found": weak_found,
        "issues": issues,
    }


def generate_section_feedback(
    structured: Dict[str, Any],
    skills_data: Dict[str, Any],
    readability: Dict[str, Any],
) -> List[Dict[str, str]]:
    """Produce actionable, section-by-section feedback grounded strictly in parsed content."""
    feedback: List[Dict[str, str]] = []
    contact = structured["contact"]
    sections = structured["sections"]

    # Contact
    missing_contact = []
    if not contact["emails"]:
        missing_contact.append("email")
    if not contact["phones"]:
        missing_contact.append("phone number")
    if not contact["linkedin"] and not contact["github"]:
        missing_contact.append("LinkedIn or GitHub profile")
    if missing_contact:
        feedback.append(
            {
                "section": "Contact Information",
                "status": "warning" if contact["emails"] else "critical",
                "summary": f"Missing {', '.join(missing_contact)}.",
                "recommendation": "Place email, phone, and professional profile links in a clean single-line header without icons that break plain-text ATS parsing.",
            }
        )
    else:
        feedback.append(
            {
                "section": "Contact Information",
                "status": "good",
                "summary": "Email, phone, and professional profile links detected.",
                "recommendation": "Keep contact details in body text (not PDF headers/footers) for reliable ATS extraction.",
            }
        )

    # Summary
    if sections["summary"]:
        feedback.append(
            {
                "section": "Professional Summary",
                "status": "good",
                "summary": "Summary section is present.",
                "recommendation": "Tailor the first two lines directly to the target role's core stack and domain.",
            }
        )
    else:
        feedback.append(
            {
                "section": "Professional Summary",
                "status": "warning",
                "summary": "No dedicated Summary/Profile heading detected.",
                "recommendation": "Add a 2-3 sentence summary highlighting your verified core skills, domain focus, and target role.",
            }
        )

    # Skills
    tech_count = len(skills_data["technical_skills"])
    if tech_count >= 6:
        feedback.append(
            {
                "section": "Skills",
                "status": "good",
                "summary": f"{tech_count} technical skills and {len(skills_data['soft_skills'])} soft skills detected.",
                "recommendation": "Group skills by category (Languages, Frameworks, Databases, Cloud) for faster scanning.",
            }
        )
    else:
        feedback.append(
            {
                "section": "Skills",
                "status": "warning",
                "summary": f"Only {tech_count} recognized technical skills detected.",
                "recommendation": "Add a dedicated Technical Skills section listing tools and frameworks you have genuinely used.",
            }
        )

    # Experience
    if structured["experience_items"]:
        if readability["quantified_ratio"] >= 0.25:
            feedback.append(
                {
                    "section": "Experience",
                    "status": "good",
                    "summary": f"{len(structured['experience_items'])} experience lines detected with measurable impact.",
                    "recommendation": "Continue leading bullets with strong verbs and verifiable outcomes.",
                }
            )
        else:
            feedback.append(
                {
                    "section": "Experience",
                    "status": "warning",
                    "summary": "Experience section found, but few bullets include measurable metrics.",
                    "recommendation": "Where accurate, add real scale/performance metrics (latency reduced, users served, test coverage) to existing bullets.",
                }
            )
    else:
        feedback.append(
            {
                "section": "Experience",
                "status": "critical",
                "summary": "No Experience section heading detected.",
                "recommendation": "Include internships, freelance engineering, or work history under an explicit 'Experience' heading.",
            }
        )

    # Education
    if structured["education_items"]:
        feedback.append(
            {
                "section": "Education",
                "status": "good",
                "summary": f"{len(structured['education_items'])} education lines detected.",
                "recommendation": "Ensure degree name, institution, and graduation year are clearly formatted.",
            }
        )
    else:
        feedback.append(
            {
                "section": "Education",
                "status": "warning",
                "summary": "No Education section detected.",
                "recommendation": "Add an Education section with your degree/program, institution, and completion date.",
            }
        )

    # Projects
    if structured["project_items"]:
        feedback.append(
            {
                "section": "Projects",
                "status": "good",
                "summary": f"{len(structured['project_items'])} project lines detected.",
                "recommendation": "Highlight the architecture, your specific contribution, and verified tech stack per project.",
            }
        )
    else:
        feedback.append(
            {
                "section": "Projects",
                "status": "warning",
                "summary": "No Projects section detected.",
                "recommendation": "Add 2-3 technical projects demonstrating applied skills if experience is early-career.",
            }
        )

    return feedback
