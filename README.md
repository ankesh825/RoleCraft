# RoleCraft AI — AI Resume Analyzer & Career Intelligence Platform

![Version](https://img.shields.io/badge/version-2.0.0-indigo.svg)
![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688.svg)
![Java](https://img.shields.io/badge/Legacy%20Desktop-Java%2017%20Maven-orange.svg)

An intelligent, full-stack **AI Resume Analyzer & Career Intelligence Platform** upgraded from the original Java 17 Swing desktop repository (`src/main/java/com/resumeanalyzer/`). It combines secure multi-user persistence, PDF/DOCX/TXT document parsing, an explainable 6-factor ATS scoring engine, Job Description Intelligence, a truthful AI Resume Improvement Studio, a live A4 Resume Builder with PDF export, a Skills Gap Analyzer, and a Career Recommendation Engine.

---

## Core Modules

1. **AI Resume Analyzer & Version Management** — Drag-and-drop or browse `.pdf`, `.docx`, and `.txt` resumes (5 MB limit, magic-byte validation). Extracts contact details, candidate name, sections, categorized technical/soft skills, grammar/spelling warnings, readability metrics, section-by-section feedback, version labels, search filtering, and before/after version comparison.
2. **Explainable ATS Scoring** — Transparent 6-component weighted score breakdown (`Required Skills 35%`, `Preferred Skills 10%`, `Experience & Impact 20%`, `Education 10%`, `Section Completeness 15%`, `Formatting & Readability 10%`). Includes explicit methodology disclaimers and never fabricates hiring probabilities.
3. **Job Description Intelligence** — Paste a job posting or upload a JD document (`.pdf`/`.docx`/`.txt`) to extract required vs. preferred skills, minimum years of experience, education criteria, and TF-IDF semantic similarity.
4. **AI Resume Improvement Studio** — Rewrites experience bullets, professional summaries, fresher career objectives, and project descriptions with before/after comparison, suggested action verbs, and strict anti-fabrication guardrails (supports optional Google Gemini or OpenAI APIs with automatic fallback to the deterministic local NLP engine).
5. **AI Resume Builder (9 Customizable Templates)** — Live A4 preview across **Minimal ATS-Friendly**, **Modern Professional**, **Software Developer**, **Data Scientist**, **Academic**, **Fresher**, **Experienced Professional**, **Internship Applicant**, and **Management & Business** templates, with accent color, font scale, heading style, draft persistence, print formatting, and ReportLab PDF export.
6. **AI Interview Assistant** — Generates resume-grounded, technical, and HR/behavioral interview questions with sample answer frameworks, interactive answer evaluation, persisted practice history, and a structured preparation plan.
7. **Cover Letter Generator** — Produces editable, job-specific cover letters grounded in verified resume facts with tone/format customization and PDF export.
8. **Job Application Tracker** — Track saved opportunities, application status pipeline, application/interview/follow-up dates, notes, conversion analytics, and topbar reminder notifications.
9. **LinkedIn & Public GitHub Review** — Inspects accessible public GitHub profile/repository metadata and pasted LinkedIn profile sections with explicit privacy & anti-fabrication guarantees.
10. **Portfolio Generator** — Builds responsive personal portfolios from verified resume data across 3 layouts with Desktop/Mobile live preview and standalone HTML export.
11. **Career Roadmap & Explorer** — Technical vs. soft skill gap identification, persistent study tracker, 3-phase learning roadmap, project recommendations, and ranked role recommendations.
12. **Download Center & Profile Security** — Unified export hub, PBKDF2-HMAC-SHA256 auth, password updates, user-scoped SQLite persistence, and Dark/Light themes.

---

## Project Structure

```text
├── backend/
│   ├── core/          # Env config, PBKDF2 hashing, HMAC bearer tokens, file validator, rate limiter
│   ├── db/            # SQLite persistence layer (WAL mode, user-scoped isolation)
│   ├── routers/       # FastAPI routes (/api/auth, /api/resumes, /api/jd, /api/studio, /api/builder, /api/career)
│   ├── services/      # Parsing, NLP/taxonomy, ATS & JD matching, AI provider, Career engine, PDF export
│   └── main.py        # FastAPI app factory, CORS, security headers, static SPA serving
├── frontend/          # SaaS UI (index.html, styles.css, app.js, api.js, charts.js, builder.js)
├── tests/             # Automated pytest suite
├── src/main/java/     # Preserved & bug-fixed legacy Java 17 Swing desktop application
├── pom.xml            # Legacy Maven configuration
├── requirements.txt   # Python dependencies
├── .env.example       # Environment template
├── PROJECT_AUDIT.md
├── IMPLEMENTATION_PLAN.md
└── TECHNICAL_ARCHITECTURE.md
```

---

## Local Development Setup

### Prerequisites
- **Python 3.11+** (`pip` included)
- *(Optional, for legacy Swing desktop app only)* **JDK 17+** and **Maven 3.6+**

### Installation & Running the Web Platform
1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Configure environment variables:
   ```bash
   copy .env.example .env
   ```
   Edit `.env` to set a strong `APP_SECRET_KEY`.
   *(Optional)* To enable external LLM rewriting instead of the free built-in local NLP engine:
   - Set `AI_PROVIDER=gemini` and provide `GEMINI_API_KEY` (Google AI Studio / Gemini API pricing & free-tier limits apply), **or**
   - Set `AI_PROVIDER=openai` and provide `OPENAI_API_KEY` (OpenAI usage is billed per token).
   - Leave `AI_PROVIDER=local` to run 100% locally with zero API keys or external costs.

3. Start the server:
   ```bash
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
4. Open `http://127.0.0.1:8000` in your browser.

---

## Running Automated Tests

```bash
python -m pytest -v
```

---

## Deployment Instructions

1. Set environment variables on your host/container:
   - `APP_ENV=production`
   - `APP_SECRET_KEY=<64-char-random-secret>`
   - `ALLOWED_ORIGINS=https://your-domain.com`
   - `DATABASE_PATH=/var/data/career_platform.db` (mount persistent disk volume for SQLite, or migrate `backend/db/database.py` to PostgreSQL for horizontal scaling).
2. Run behind a reverse proxy (Nginx, Caddy, Cloudflare, or Railway/Render) with TLS termination:
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 1
   ```
   *(Keep `--workers 1` when using in-memory rate limiting and SQLite, or switch rate limiting & DB to Redis + PostgreSQL for multi-worker deployments.)*

---

## Legacy Java Desktop Application (`src/main/java/`)

The original Java 17 Swing desktop source in `src/main/java/com/resumeanalyzer/` is preserved with targeted fixes applied to regex skill boundary matching (`C++`, `C#`, `Node.js`), `.txt` parser support, UTF-8 history storage, role-based technical scoring, and dashboard refresh behavior. To build and run it in an environment with JDK 17+ and Maven:
```bash
mvn clean compile exec:java
```
