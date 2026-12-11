# Technical Architecture — AI Career Intelligence Platform

## 1. System Overview

The upgraded repository preserves the original Java Swing desktop package (`src/main/java/com/resumeanalyzer/`) while introducing a production-grade **FastAPI + SQLite + Modern SaaS Web Frontend** architecture (`backend/`, `frontend/`, `tests/`).

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        Browser SaaS Frontend                            │
│  Landing • Dashboard • Analyzer • JD Match • Studio • Builder • Career  │
│  Dark/Light Theme • Drag & Drop • Charts • Live A4 Preview • Print PDF  │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTPS / REST JSON + Multipart + Bearer Token
┌───────────────────────────────▼─────────────────────────────────────────┐
│                      FastAPI Backend (backend/main.py)                  │
│  CORS • Rate Limiter • Security Headers • Static SPA Server             │
├─────────────────────────────────────────────────────────────────────────┤
│  API Routers (backend/routers/)                                         │
│  /api/auth  /api/resumes  /api/jd  /api/studio  /api/builder  /api/career│
├─────────────────────────────────────────────────────────────────────────┤
│  Core & Security (backend/core/)                                        │
│  Config (.env) • PBKDF2 Auth • HMAC Tokens • File Magic-Byte Validator  │
├─────────────────────────────────────────────────────────────────────────┤
│  Service Layer (backend/services/)                                      │
│  • parser_service.py   (pypdf, python-docx, section/contact extraction) │
│  • nlp_service.py      (taxonomy, synonyms, grammar, readability)       │
│  • ats_service.py      (explainable 6-factor scoring + JD intelligence) │
│  • ai_service.py       (Gemini / OpenAI / deterministic truthful local) │
│  • career_service.py   (skills gap roadmap + career recommendations)    │
│  • export_service.py   (ReportLab PDF resumes & analysis reports)       │
├─────────────────────────────────────────────────────────────────────────┤
│  Persistence Layer (backend/db/)                                        │
│  SQLite (WAL mode, parameterized queries, user-scoped foreign keys)     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Database Schema (SQLite)

All user data is strictly isolated by `user_id` foreign keys and enforced on every query:

1. `users`
   - `id` (TEXT PK UUID), `email` (TEXT UNIQUE), `full_name` (TEXT), `password_hash` (TEXT `pbkdf2_sha256$iterations$salt$hash`), `created_at` (TEXT ISO-8601).
2. `resume_analyses`
   - `id` (TEXT PK UUID), `user_id` (TEXT FK -> `users.id`), `filename` (TEXT), `file_type` (TEXT), `target_role` (TEXT), `raw_text` (TEXT), `structured_json` (TEXT), `score_json` (TEXT), `ats_score` (INTEGER), `quality_score` (INTEGER), `created_at` (TEXT).
3. `jd_matches`
   - `id` (TEXT PK UUID), `user_id` (TEXT FK), `analysis_id` (TEXT FK nullable), `job_title` (TEXT), `company` (TEXT), `jd_text` (TEXT), `extracted_jd_json` (TEXT), `match_result_json` (TEXT), `match_score` (INTEGER), `created_at` (TEXT).
4. `built_resumes`
   - `id` (TEXT PK UUID), `user_id` (TEXT FK), `title` (TEXT), `template` (TEXT `modern|minimal|academic`), `content_json` (TEXT), `updated_at` (TEXT), `created_at` (TEXT).
5. `skill_progress`
   - `id` (TEXT PK UUID), `user_id` (TEXT FK), `skill_name` (TEXT), `category` (TEXT), `status` (TEXT `completed|in_progress`), `updated_at` (TEXT), UNIQUE(`user_id`, `skill_name`).

Uploaded files are processed in memory or isolated temporary buffers with immediate cleanup after text extraction; original binary documents are **never** stored in publicly accessible directories or served over static routes.

---

## 3. Explainable ATS Scoring Model

Every ATS score (`0–100`) is computed deterministically from six documented, transparent components:

| Component | Weight | Calculation Logic |
|---|---|---|
| Required Skills Match | 35% | `(matched_required / total_required) * 100` (defaults to 75 baseline if role/JD specifies 0 required skills, flagged explicitly) |
| Preferred Skills Alignment | 10% | `(matched_preferred / total_preferred) * 100` (or breadth of relevant taxonomy skills when no JD preferred list exists) |
| Experience Relevance & Impact | 20% | Presence of Experience section, action verbs ratio, quantified bullet ratio, and years/recency signals |
| Education & Qualifications | 10% | Presence of Education section and alignment with degree/field requirements if specified in JD |
| Section Completeness | 15% | Coverage of Contact (email/phone), Summary, Skills, Experience, Education, and Projects/Certifications |
| Formatting & Readability | 10% | Word count range (250–1,100 words ideal), bullet formatting, average sentence length, low grammar/spelling warning count |

Each score object returns `components[]` containing `{ name, score, weight, weighted_contribution, explanation, evidence }` plus an explicit methodology note clarifying that the score reflects structural and keyword alignment rather than any employer's proprietary ATS decision or hiring probability.

---

## 4. AI Provider & Truthfulness Architecture

- **Configurable Provider (`AI_PROVIDER`)**: `local` (default, zero external keys required), `gemini` (`GEMINI_API_KEY`), or `openai` (`OPENAI_API_KEY`).
- **Strict JSON Output & Validation**: AI responses are parsed and validated against expected keys/types; any API timeout, quota error, or invalid JSON triggers a clean fallback to the local NLP engine and notifies the user transparently.
- **Anti-Fabrication Guardrails**: Prompts and local rewriting templates strictly forbid inventing employers, job titles, degrees, dates, tools, or fake metrics. Where quantified metrics are missing, suggestions highlight *where* the user can add their own verified data using placeholders such as `[X%]` or `[N users]`.

---

## 5. Security Controls

- **Password Hashing**: `PBKDF2-HMAC-SHA256` with 200,000 iterations and 16-byte cryptographically random salt (`secrets.token_bytes`).
- **Authentication**: Stateless HMAC-SHA256 signed tokens (`Authorization: Bearer <token>`) with configurable expiration (`TOKEN_TTL_HOURS`, default 24h) and ephemeral/env-configured secret key (`APP_SECRET_KEY`).
- **Upload Security**: Allowlist `.pdf`, `.docx`, `.txt`; magic-byte checks (`%PDF-` for PDF, `PK\x03\x04` for DOCX); 5 MB hard size cap; filename sanitization.
- **API Hardening**: Sliding-window rate limiting on auth and compute endpoints, explicit CORS allowlist (`ALLOWED_ORIGINS`), security response headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`), and sanitized error payloads (no stack traces leaked to clients).
