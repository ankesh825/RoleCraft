# Implementation Plan — AI Career Intelligence Platform Upgrade

## Guiding Principles
- Preserve existing Java source structure in `src/main/java/com/resumeanalyzer/` and fix verifiable defects without deleting working concepts.
- Build a genuine, end-to-end **Full-Stack Web Platform** (`backend/` + `frontend/`) powered by Python 3.11 so every requirement (SaaS UI, auth, REST API, SQLite persistence, PDF/DOCX parsing, AI studio, Resume Builder, PDF export, and automated testing) is executable and testable in the current environment.
- Never fabricate analysis scores, hiring probabilities, certifications, or unverified experience.
- Provide full transparency into every ATS sub-score and graceful local NLP fallback when external LLM APIs are unconfigured.

---

## Phase 1: Complete Project Audit & Architecture (Completed)
- Inspect all files in `src/main/java`, `pom.xml`, `.idea/`, `README.md`, and `resume_history.json`.
- Produce:
  - `PROJECT_AUDIT.md`
  - `IMPLEMENTATION_PLAN.md`
  - `TECHNICAL_ARCHITECTURE.md`

## Phase 2: Hygiene & Legacy Java Improvements
- Add `.gitignore` (ignore `.env`, `*.db`, `__pycache__/`, `uploads/`, `target/`, local history PII) and sanitize `resume_history.json` sample data (keep an anonymized/empty template instead of committed PII).
- Fix verifiable bugs in existing Java sources (`KeywordExtractor` boundary matching for `C++`/`C#`/`Node.js`, `ResumeAnalyzer` `.txt` handling, `ResumeStorage` UTF-8 & thread safety, `MainContainer`/`DashboardUI` refresh).

## Phase 3: Backend Core, Security & Database (`backend/`)
- Create `requirements.txt` and `.env.example`.
- Implement configuration (`config.py`) loading environment variables cleanly with safe defaults.
- Implement SQLite schema & repository layer (`database.py`) for:
  - `users` (PBKDF2-HMAC-SHA256 salted password hashes)
  - `resumes` & `analyses` (user-scoped, structured JSON + score breakdowns)
  - `job_descriptions` & `jd_matches`
  - `skill_progress` (user completed skills tracker)
  - `built_resumes` (Resume Builder drafts & templates)
- Implement security middleware (`security.py`):
  - Password hashing & verification (`hashlib.pbkdf2_hmac`, constant-time comparison)
  - Signed stateless access tokens (HMAC-SHA256 with expiry)
  - Protected route dependencies (`get_current_user`)
  - Sliding-window in-memory rate limiter
  - Strict CORS configuration
  - Secure file upload validator (extension, magic bytes `%PDF` / `PK\x03\x04`, max 5 MB, filename sanitization, no public exposure of uploaded files)

## Phase 4: Parsing, NLP, Explainable ATS & AI Engines (`backend/services/`)
- **Document Parser (`parser_service.py`)**:
  - PDF (`pypdf`), DOCX (`python-docx`), TXT/MD extraction with page/paragraph metadata.
  - Structured section extraction: Contact Info (email, phone, LinkedIn, GitHub, portfolio), Summary, Skills, Experience, Education, Projects, Certifications.
- **Skill Taxonomy & Grammar/Readability (`nlp_service.py`)**:
  - Categorized skill taxonomy (Languages, Frameworks, Databases, Cloud/DevOps, Data/AI, Soft Skills) with synonym normalization (`JS` -> `JavaScript`, `k8s` -> `Kubernetes`, `Postgres` -> `PostgreSQL`, `C++`, `C#`, `Node.js`).
  - Readability metrics (Flesch-Kincaid approximation, avg sentence length, bullet count, passive/weak phrase detection, quantified impact detection) + spell/grammar pattern checks.
- **Explainable ATS & JD Matcher (`ats_service.py`)**:
  - Transparent 6-component score breakdown with explicit formulas & weights:
    1. Required Keyword & Skill Match (35%)
    2. Preferred Skill & Bonus Alignment (10%)
    3. Experience Relevance & Impact Quantification (20%)
    4. Education & Qualifications Alignment (10%)
    5. Section Completeness (15%)
    6. Formatting & Readability Compatibility (10%)
  - Explicit disclaimer: calculated score measures structural & keyword alignment only, never an employer ATS pass guarantee or hiring probability.
  - Job Description Intelligence: parse pasted JD text or uploaded JD file (`.pdf`/`.docx`/`.txt`) to extract required skills, preferred skills, years of experience, and education requirements.
- **Modular AI Service (`ai_service.py`)**:
  - Provider abstraction supporting `gemini`, `openai`, or `local` (deterministic NLP fallback).
  - Strict JSON schema validation and truthful grounding constraints (never invent metrics, employers, degrees, or skills).
  - Improvement Studio: rewrite bullet points, summaries, and project descriptions with strong action verbs, clarity improvements, missing-quantification prompts (placeholders like `[X%]` rather than fabricated numbers), and before-and-after diffs.
  - Explicit status endpoint reporting whether an external LLM provider is active or local NLP mode is in use.
- **Skills Gap & Career Engines (`career_service.py`)**:
  - Skills Gap Analyzer: categorizes matched vs. missing technical and soft skills, prioritizes learning order, tracks user-completed skills in SQLite, generates phased learning roadmaps with reputable public documentation resources (MDN, Python docs, Spring docs, AWS Skill Builder, etc.).
  - Career Recommendation Engine: evaluates verified skills/experience/education against role profiles, ranks suitable roles with transparent rationale, missing qualifications, and realistic portfolio project ideas.
- **PDF & Report Exporter (`export_service.py`)**:
  - Generates clean PDF resumes for Modern, Minimal, and Academic templates via `reportlab`, plus downloadable TXT/JSON/PDF ATS analysis reports.

## Phase 5: Premium SaaS Frontend (`frontend/`)
- Modern multi-view web app styled after Linear, Notion, Vercel, and Stripe:
  - **Landing Page** with product overview, transparent ATS methodology callout, and Sign In / Create Account entry.
  - **App Shell**: Collapsible sidebar, top status bar (AI provider badge, Light/Dark theme toggle, user menu), toast notifications, skeleton loaders, empty states.
  - **Career Intelligence Dashboard**: KPI cards (Total Resumes, Latest ATS Score, Resume Quality Score, Detected vs. Missing Skills), trend chart, skill category breakdown chart, recent analysis & JD match history, recommended next actions, and delete controls.
  - **AI Resume Analyzer**: Real HTML5 drag-and-drop + file picker (`.pdf`, `.docx`), structured extraction viewer, grammar/readability diagnostics, section-by-section feedback, transparent ATS score breakdown modal/cards.
  - **Job Description Intelligence**: Paste JD or upload JD document, inspect extracted required vs. preferred qualifications, run side-by-side comparison.
  - **AI Improvement Studio**: Interactive editor for bullets, summary, and project descriptions with before-and-after comparison and one-click copy/apply to Resume Builder.
  - **AI Resume Builder**: Template switcher (`Modern`, `Minimal`, `Academic`), structured editors (Personal, Summary, Experience, Education, Skills, Projects, Certifications), live real-time A4 preview, save drafts to backend, Print (`@media print`) and PDF Export.
  - **Skills Gap Analyzer & Career Recommendations**: Interactive checklist for completed skills persisted to backend, learning roadmap timeline, and career role match cards.

## Phase 6: Testing, Quality Assurance & Documentation
- Write automated `pytest` suite (`tests/`) covering auth, password hashing, user isolation, rate limiting, PDF/DOCX/invalid file parsing, ATS score breakdown math, JD parsing, AI studio fallback & truthfulness, Resume Builder persistence & PDF export, Skills Gap progress, and Career Recommendations.
- Run live end-to-end API & UI verification against the running FastAPI server.
- Update `README.md` and produce `FINAL_PROJECT_REPORT.md` with honest test results, configuration guide, costs/API notes, deployment instructions, and known limitations.
