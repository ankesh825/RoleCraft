"""AI Interview Assistant: resume-grounded questions, answer evaluation, and preparation plans."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from backend.services.taxonomy import ROLE_PROFILES, STRONG_ACTION_VERBS

TECHNICAL_QUESTION_BANK: Dict[str, Dict[str, str]] = {
    "Python": {
        "q": "Explain how Python's memory management, mutable vs. immutable types, and generators help keep data-heavy services efficient.",
        "a": "Discuss reference counting + cyclic GC, contrast list/dict vs. tuple/str for safe function defaults, and explain how generators yield items lazily to avoid loading large payloads into memory.",
    },
    "Java": {
        "q": "How do Java collections (HashMap vs. ConcurrentHashMap), streams, and exception handling influence service reliability?",
        "a": "Explain HashMap bucket collisions and thread-safety limits vs. ConcurrentHashMap segment/CAS locking, stream laziness, and checked vs. unchecked exception boundaries.",
    },
    "Spring Boot": {
        "q": "Walk through dependency injection, transaction boundaries (@Transactional), and validation in a Spring Boot REST service.",
        "a": "Cover constructor injection for testability, proxy-based @Transactional rollback rules, and DTO validation via Bean Validation with centralized @ControllerAdvice error mapping.",
    },
    "FastAPI": {
        "q": "How does FastAPI combine Pydantic validation, dependency injection, and async/sync route execution?",
        "a": "Explain request/response schema validation with Pydantic, Depends() for auth/DB lifecycle, and why blocking I/O should run in sync threadpool routes rather than stalling the async event loop.",
    },
    "SQL": {
        "q": "How would you diagnose a slow SQL query and decide when to add an index or rewrite a JOIN?",
        "a": "Mention inspecting EXPLAIN/EXPLAIN ANALYZE for sequential scans, checking index selectivity, avoiding functions on indexed columns in WHERE clauses, and balancing read speed vs. write overhead.",
    },
    "PostgreSQL": {
        "q": "Explain ACID transactions, isolation levels, and indexing choices (B-tree vs. GIN) in PostgreSQL.",
        "a": "Walk through Read Committed vs. Serializable trade-offs, B-tree for range/equality queries, and GIN for JSONB or full-text search.",
    },
    "React": {
        "q": "How do you prevent unnecessary re-renders and manage asynchronous server state cleanly in React?",
        "a": "Discuss component state colocation, stable keys, memoization only where profiling justifies it, and AbortController/cleanup in effects to avoid race conditions.",
    },
    "JavaScript": {
        "q": "Explain the JavaScript event loop (call stack, microtask queue, macrotask queue) and how Promises interact with it.",
        "a": "Trace synchronous execution first, then draining microtasks (Promise.then/await) before the next macrotask/render frame.",
    },
    "TypeScript": {
        "q": "How do discriminated unions and strict type narrowing prevent runtime bugs at API boundaries?",
        "a": "Show how a tagged union (`status: 'ok' | 'error'`) enables exhaustive switch checks alongside runtime validation of external JSON payloads.",
    },
    "Docker": {
        "q": "How do multi-stage Docker builds, layer caching, and non-root users improve container security and build speed?",
        "a": "Explain copying dependency manifests before application code for cache hits, discarding build toolchains in the final stage, and running as an unprivileged UID.",
    },
    "Kubernetes": {
        "q": "Explain how readiness probes, liveness probes, and rolling deployments keep a Kubernetes service available during updates.",
        "a": "Contrast readiness (traffic gating) vs. liveness (restart triggers) and describe maxSurge/maxUnavailable rollout controls.",
    },
    "Git": {
        "q": "Compare git merge vs. git rebase and explain how you resolve a multi-file conflict safely.",
        "a": "Contrast history preservation (merge) with linear history (rebase on local branches only), plus verifying tests after resolving conflict markers.",
    },
    "REST API": {
        "q": "How do you design idempotent endpoints, consistent error envelopes, and pagination for a public REST API?",
        "a": "Cover HTTP method semantics (PUT/DELETE idempotency, Idempotency-Key for POST), status codes (400/401/403/404/429), and cursor-based pagination.",
    },
    "Machine Learning": {
        "q": "How do you prevent data leakage during preprocessing and choose metrics for an imbalanced classification problem?",
        "a": "Explain fitting scalers/encoders strictly inside cross-validation training folds (Pipeline) and preferring precision-recall/F1 or PR-AUC over raw accuracy.",
    },
    "Data Analysis": {
        "q": "Walk through how you validate data quality, handle missing values, and verify a metric spike before presenting to stakeholders.",
        "a": "Describe schema/null/duplicate checks, distinguishing MCAR vs. systematic missingness, segmenting to rule out tracking bugs, and stating assumptions clearly.",
    },
}

HR_QUESTIONS: List[Dict[str, Any]] = [
    {
        "category": "HR / Behavioral",
        "skill_focus": "Ownership & Debugging",
        "question": "Tell me about a challenging technical bug or project blocker you faced and how you resolved it.",
        "sample_answer_framework": "Use STAR: (S) Context of the project from your resume, (T) What broke or blocked delivery, (A) How you isolated the root cause step by step, (R) Concrete outcome and what safeguard you added.",
        "key_points": ["Situation", "Root-cause steps", "Collaboration or trade-offs", "Measurable or verifiable result"],
    },
    {
        "category": "HR / Behavioral",
        "skill_focus": "Teamwork & Communication",
        "question": "Describe a time you had to explain a technical constraint or trade-off to a teammate or non-technical stakeholder.",
        "sample_answer_framework": "Focus on how you translated technical trade-offs (timeline, reliability, scope) into clear options without jargon and aligned on a practical decision.",
        "key_points": ["Audience awareness", "Clear options & trade-offs", "Constructive outcome"],
    },
    {
        "category": "HR / Behavioral",
        "skill_focus": "Learning Agility",
        "question": "Tell me about a skill or tool you had to learn quickly to deliver a project on your resume.",
        "sample_answer_framework": "Name a real tool or project from your resume, describe how you broke down learning (docs, small prototype, tests), and how you applied it responsibly.",
        "key_points": ["Structured learning approach", "Verification/testing", "Honest reflection on lessons learned"],
    },
    {
        "category": "HR / Behavioral",
        "skill_focus": "Role Motivation",
        "question": "Why are you interested in this role, and how does your verified background prepare you for it?",
        "sample_answer_framework": "Connect 2–3 verified skills/projects on your resume directly to the day-to-day responsibilities of the target role, plus one area you are actively growing into.",
        "key_points": ["Role alignment", "Evidence from real projects", "Realistic growth mindset"],
    },
]


def generate_interview_session(
    structured_resume: Dict[str, Any],
    target_role: str,
    experience_level: str = "fresher",
) -> Dict[str, Any]:
    """Generate resume-grounded, technical, and HR interview questions plus a prep plan."""
    skills = structured_resume.get("skills", {}).get("all_skills", [])
    projects = structured_resume.get("project_items", [])
    experience = structured_resume.get("experience_items", [])
    bullets = structured_resume.get("bullets", [])

    questions: List[Dict[str, Any]] = []
    qid = 1

    # 1. Resume-grounded questions from actual projects/experience
    if projects:
        proj_snippet = projects[0][:120]
        questions.append(
            {
                "id": f"q{qid}",
                "category": "Resume-Grounded",
                "skill_focus": "Project Architecture",
                "difficulty": "Standard" if experience_level == "fresher" else "Deep Dive",
                "question": f"On your resume, you listed: \"{proj_snippet}\". Walk me through its architecture, key design decisions, and what you would improve today.",
                "sample_answer_framework": "Outline the problem statement, data flow/components you personally built, why you chose the specific stack, one edge case you solved, and a concrete engineering improvement.",
                "key_points": ["Your specific contribution", "Trade-offs made", "Testing/edge cases", "Future improvement"],
            }
        )
        qid += 1

    if experience or bullets:
        exp_snippet = (bullets[0] if bullets else experience[0])[:120]
        questions.append(
            {
                "id": f"q{qid}",
                "category": "Resume-Grounded",
                "skill_focus": "Verified Experience",
                "difficulty": "Standard" if experience_level == "fresher" else "Deep Dive",
                "question": f"Regarding your resume point: \"{exp_snippet}\" — how did you validate correctness, and what measurable impact did it have?",
                "sample_answer_framework": "Explain what existed before, the exact change you implemented, how you tested or monitored it, and any verifiable metric or qualitative improvement.",
                "key_points": ["Baseline vs. change", "Testing & verification", "Honest impact"],
            }
        )
        qid += 1

    # 2. Technical questions matched to verified skills + target role core stack
    profile = ROLE_PROFILES.get(target_role, ROLE_PROFILES["Software Engineer"])
    candidate_tech_pool: List[str] = []
    for s in skills + list(profile["required"]):
        if s in TECHNICAL_QUESTION_BANK and s not in candidate_tech_pool:
            candidate_tech_pool.append(s)

    for skill in candidate_tech_pool[:4]:
        entry = TECHNICAL_QUESTION_BANK[skill]
        questions.append(
            {
                "id": f"q{qid}",
                "category": "Technical",
                "skill_focus": skill,
                "difficulty": "Foundational" if experience_level == "fresher" else "Production",
                "question": entry["q"],
                "sample_answer_framework": entry["a"],
                "key_points": [skill, "Trade-offs", "Edge cases / reliability"],
            }
        )
        qid += 1

    # 3. HR / Behavioral questions
    for hr in HR_QUESTIONS[:3]:
        questions.append(
            {
                "id": f"q{qid}",
                "category": hr["category"],
                "skill_focus": hr["skill_focus"],
                "difficulty": "Behavioral",
                "question": hr["question"],
                "sample_answer_framework": hr["sample_answer_framework"],
                "key_points": hr["key_points"],
            }
        )
        qid += 1

    # 4. Tailored preparation plan
    missing_core = [s for s in profile["required"] if s not in set(skills)]
    prep_plan = [
        {
            "day": "Days 1–2: Resume Walkthrough & Project Deep-Dives",
            "focus": "Be ready to explain every line, tool, and design choice on your resume without hesitation.",
            "tasks": [
                "Prepare a crisp 60-second introduction connecting your verified background to " + target_role + ".",
                "Draw architecture diagrams for your top 2 resume projects and list 2 trade-offs for each.",
            ],
        },
        {
            "day": "Days 3–4: Core Technical & Coding Practice",
            "focus": f"Reinforce your verified skills ({', '.join(skills[:5]) or 'core fundamentals'}) and close critical role gaps.",
            "tasks": [
                f"Review core concepts for: {', '.join(candidate_tech_pool[:4]) or target_role}.",
                (
                    f"Study fundamentals of missing target skills so you can discuss them honestly: {', '.join(missing_core[:3])}."
                    if missing_core
                    else "Practice timed problem-solving and debugging walkthroughs."
                ),
            ],
        },
        {
            "day": "Day 5: Behavioral (STAR) & Mock Practice",
            "focus": "Structure clear, concise answers backed by real examples.",
            "tasks": [
                "Draft 4 STAR stories (conflict, bug/failure, ownership, fast learning) using only real experiences.",
                "Use the Practice Evaluator below to test and refine at least 3 answers aloud or in writing.",
            ],
        },
    ]

    return {
        "target_role": target_role,
        "experience_level": experience_level,
        "questions": questions,
        "prep_plan": prep_plan,
        "grounding_note": "Questions are tailored from your verified resume content and target role without inventing unverified achievements.",
    }


def evaluate_interview_answer(
    question: Dict[str, Any],
    user_answer: str,
    target_role: str,
) -> Dict[str, Any]:
    """Evaluate a user-submitted practice answer transparently on structure, depth, and clarity."""
    cleaned = (user_answer or "").strip()
    if len(cleaned) < 15:
        raise ValueError("Please write a more complete answer (at least 15 characters) for meaningful feedback.")

    words = cleaned.split()
    word_count = len(words)
    low = cleaned.lower()

    # Check STAR & engineering depth signals
    has_action = any(v in low for v in STRONG_ACTION_VERBS) or any(
        w in low for w in ("i built", "i designed", "i implemented", "i debugged", "we used", "because")
    )
    has_reasoning = any(w in low for w in ("because", "trade-off", "tradeoff", "instead", "therefore", "so that", "edge case"))
    has_outcome = bool(re.search(r"(\d+|result|improved|reduced|prevented|verified|tested|learned|outcome)", low))

    key_points = [str(k).lower() for k in question.get("key_points", [])]
    matched_concepts = [
        kp for kp in key_points
        if any(tok in low for tok in re.findall(r"[a-z0-9+#]+", kp) if len(tok) >= 3)
    ]

    score = 35
    if 35 <= word_count <= 260:
        score += 20
    elif word_count >= 18:
        score += 10

    if has_action:
        score += 15
    if has_reasoning:
        score += 15
    if has_outcome:
        score += 10
    if matched_concepts:
        score += min(10, len(matched_concepts) * 4)

    score = max(15, min(98, score))

    strengths: List[str] = []
    missing_elements: List[str] = []
    if word_count >= 35:
        strengths.append(f"Good level of detail ({word_count} words).")
    else:
        missing_elements.append("Expand your answer slightly (aim for 50–150 words) with concrete technical specifics.")

    if has_action:
        strengths.append("Clear ownership and action-oriented explanation.")
    else:
        missing_elements.append("State explicitly what *you* built, analyzed, or decided.")

    if has_reasoning:
        strengths.append("Includes reasoning or trade-off analysis.")
    else:
        missing_elements.append("Explain *why* you chose that approach over alternatives (trade-offs / constraints).")

    if has_outcome:
        strengths.append("Connects work to verification or a concrete outcome.")
    else:
        missing_elements.append("Close with how you verified the solution (tests, metrics, or user outcome).")

    feedback = (
        "Strong, well-structured answer."
        if score >= 80
        else "Solid foundation—adding clearer trade-offs and verification details will make it stand out."
        if score >= 60
        else "Too brief or high-level right now; follow the STAR / Problem-Approach-Verification pattern below."
    )

    return {
        "score": score,
        "word_count": word_count,
        "strengths": strengths,
        "missing_elements": missing_elements,
        "constructive_feedback": feedback,
        "sample_answer_framework": question.get("sample_answer_framework", ""),
        "target_role": target_role,
    }
