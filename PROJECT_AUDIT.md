# Project Audit — AI Resume Analyzer

**Audit Date:** December 10, 2026  
**Repository:** `codesandstorm/Ai-Resume-Analyzer`  
**Audited Commit:** `0a9f090f52f150885c2510a8d9ef586faae336ee` (`initial-commit`)

---

## 1. Repository & Structure Overview

The existing repository is a **Java 17 Maven desktop application** built with Java Swing and FlatLaf. No web frontend (`package.json`), Python backend (`requirements.txt`), database schema, REST API, or automated test suite (`src/test`) currently exists.

### Observed Directory Layout
- `.idea/` — IntelliJ IDEA project files (`compiler.xml`, `encodings.xml`, `jarRepositories.xml`, `misc.xml`, `.gitignore`).
- `pom.xml` — Maven configuration (Java 17, PDFBox `2.0.29`, Apache POI `5.2.3`, FlatLaf `3.2.1`, Gson `2.10.1`).
- `src/main/java/com/resumeanalyzer/`
  - `Main.java` — Entry point launching `LoginUI` on the Swing EDT.
  - `model/` — `Resume.java`, `ScoreResult.java`.
  - `parser/` — `ResumeParser.java` (interface), `PDFParser.java`, `DocxParser.java`.
  - `analytics/` — `AnalyticsEngine.java`, `KeywordExtractor.java`, `SkillMatcher.java`, `ATSScorer.java`, `SuggestionsEngine.java`.
  - `service/` — `ResumeAnalyzer.java`, `ExportService.java`.
  - `storage/` — `ResumeStorage.java`.
  - `ui/` — `ThemeManager.java`, `LoginUI.java`, `MainContainer.java`, `DashboardUI.java`, `UploadPanel.java`, `AnalysisPanel.java`, `ChartsPanel.java`.
  - `utils/` — `Constants.java`, `FileUtils.java`.
- `target/classes/` — Compiled `.class` files committed directly to version control.
- `resume_history.json` — Local JSON file containing a real user's personal resume data (`rawText`, email, phone number, local Windows path) committed to the repository.

---

## 2. Technology Identification

| Layer | Current Technology | Notes |
|---|---|---|
| Language / Runtime | Java 17 (`pom.xml`), `.idea/misc.xml` references JDK `26` | Mismatch between `pom.xml` (17) and `.idea/misc.xml` (26). JDK/Maven are not installed in the current host environment. |
| UI Framework | Java Swing + FlatLaf `3.2.1` (`FlatDarkLaf`) | Desktop-only; dark theme only; fixed minimum dimensions. |
| Document Parsing | Apache PDFBox `2.0.29`, Apache POI `5.2.3` | Extracts raw text only; no structured section parsing. |
| Analytics / AI | Rule-based Java regex + static lists (`Constants.ALL_SKILLS`) | No LLM integration, no semantic matching, no JD parsing. |
| Persistence | Local JSON (`resume_history.json`) via Gson `2.10.1` | Single flat file in working directory; no user isolation or database. |
| API / Web / Tests | None | No HTTP server, no REST endpoints, no `src/test` directory. |

---

## 3. Incomplete Features & Placeholders

1. **Mock Authentication (`LoginUI.java:82-90`)**: `handleLogin()` ignores `userField`, `passField`, and `rememberBox` (`// Mock authentication`), disposing the login frame and opening `MainContainer` unconditionally.
2. **Mock Drag-and-Drop (`UploadPanel.java:38-49`)**: Comment explicitly states `// Upload Area (Mock Drag and Drop visual)`. No `DropTarget` or `TransferHandler` is registered; users can only click `Browse Files`.
3. **Unpopulated Structured Resume Fields (`Resume.java:16-17`, `resume_history.json:33-34`)**: `education` and `experience` lists exist on `Resume` and serialize as `[]` in `resume_history.json`, because `KeywordExtractor` never extracts education, experience, projects, or sections.
4. **Hardcoded Role List (`SkillMatcher.java:41-54`)**: Only 5 hardcoded roles (`Java Developer`, `Frontend Developer`, `Backend Developer`, `Data Analyst`, `Software Engineer`) with 5–6 static required skills each. No job description paste/upload or preferred vs. required skill distinction.
5. **Mock AI Suggestions (`SuggestionsEngine.java:40-45`)**: Uses static threshold templates (`// Action-Oriented AI Suggestions (Mock AI feel)`). No rewriting studio, no grammar/readability analysis, no before/after comparison.
6. **Static Dashboard Elements (`DashboardUI.java:48, 52`)**: `System Status: Online` is hardcoded; `Recent History Placeholder` is a non-interactive `JTextArea` capped at 5 summary lines.
7. **Missing Core Platform Modules**: No Resume Builder, no PDF report/resume export (`ExportService.java` writes `.txt` only), no Skills Gap learning roadmap, no Career Recommendation Engine, no Dark/Light theme switcher, no user registration/logout/data deletion.

---

## 4. Bugs, Security Vulnerabilities & Performance Bottlenecks

### Critical Security & Privacy Issues
1. **PII Exposure in Version Control (`resume_history.json`)**: Contains real personal email, phone number, full resume text, and local filesystem path (`C:\Users\ASUS\Desktop\...`) committed to Git.
2. **Complete Authentication Bypass (`LoginUI.java:82-90`)**: Anyone can enter the application without valid credentials; no password hashing, session management, or protected routes exist.
3. **No User Data Isolation (`ResumeStorage.java`)**: All analyses are stored in one shared `resume_history.json` file with no ownership checks or delete capability.
4. **Missing File Validation Safeguards (`ResumeAnalyzer.java`, `PDFParser.java`, `DocxParser.java`)**:
   - No file size limits (vulnerable to OOM on oversized/malformed archives or PDFs).
   - No magic-byte signature verification (trusts file extension only).
   - No rate limiting, CORS policy, or environment secret management.

### Functional Bugs
1. **Regex Word-Boundary Bug (`KeywordExtractor.java:34-36`)**:
   `Pattern.compile("\\b" + Pattern.quote(skill.toLowerCase()) + "\\b")` fails to match skills containing non-word characters at boundaries such as `C++`, `C#`, and `Node.js` (e.g., `+` followed by space is `\W\W`, which has no `\b`).
2. **`.txt` Support Contradiction (`FileUtils.java:31` vs `ResumeAnalyzer.java:50-58`)**:
   `FileUtils.isSupportedFile()` returns `true` for `.txt`, but `ResumeAnalyzer.getParserForFile()` throws `IllegalArgumentException("Unsupported file type: txt")`.
3. **Flawed Technical & ATS Scoring (`ATSScorer.java:31-57`)**:
   - `technicalScore` computes `extracted / (extracted + missing)` where `extracted` counts *all* detected skills regardless of role relevance. In `resume_history.json`, a candidate missing 4 of 5 `Java Developer` skills still receives `technicalScore = 66` and `atsScore = 83` because they had 8 unrelated web skills.
   - `communicationScore` (`ATSScorer.java:43-49`) starts at 60 and only checks the literal words `"Communication"`, `"Leadership"`, and `"Teamwork"`.
   - `AnalysisPanel.java` omits `communicationScore` from the rendered gauges.
4. **Phone & Email Regex Issues (`KeywordExtractor.java:15-17`)**:
   - `EMAIL_REGEX` restricts TLDs to 2–6 chars (rejects `.technology`, `.software`, etc.).
   - `PHONE_REGEX` is overly permissive and can capture numeric sequences/years.
5. **Stale Dashboard & Component Accumulation (`MainContainer.java:57-88`)**:
   - `DashboardUI` loads `resume_history.json` only once at construction and never refreshes after new uploads.
   - `showPanel(analysisPanel, "Analysis")` appends panels repeatedly without replacing prior `"Analysis"` panels.
6. **Charset & Concurrency Bug (`ResumeStorage.java:33, 50`)**:
   - Uses default platform encoding via `FileWriter`/`FileReader` instead of UTF-8 (visible as `\u202f` / encoding edge cases).
   - Rewrites the entire JSON array on every write without locking or atomic swap.

---

## 5. Deployment Limitations

1. **Desktop-Only Swing Architecture**: Cannot be served over HTTP, deployed to cloud PaaS/containers, or accessed from browsers/mobile devices.
2. **Host Toolchain Gap**: `java` and `mvn` are not installed on the target host environment, whereas `Python 3.11.9` (with `python-docx`, `scikit-learn`, `pandas`, `numpy`, `scipy`, `matplotlib`, `pillow`, `lxml`, `sqlite3`) is installed and operational.
3. **Flat-File Storage**: `resume_history.json` does not scale to concurrent users, relational queries, or user-scoped deletion.
4. **No Environment Configuration**: No `.env` / `.env.example` support for optional LLM API keys (Gemini / OpenAI) or security secrets.

---

## 6. Upgrade Strategy

1. **Preserve & Fix Existing Java Module**: Keep `pom.xml` and `src/main/java/com/resumeanalyzer/` intact, fixing clear static bugs (`KeywordExtractor` boundary regex, `FileUtils`/`.txt` consistency, `ResumeStorage` UTF-8, `DashboardUI` refresh, `.gitignore` hygiene) while clearly documenting that Java compilation could not be executed without a local JDK.
2. **Evolve into a Modern Full-Stack Career Intelligence Web Platform**:
   - **Backend (`backend/`)**: Python 3.11 FastAPI + SQLite REST API with PBKDF2-HMAC-SHA256 password hashing, HMAC-SHA256 signed JWT-style bearer tokens, CORS, rate limiting, strict file validation, PDF/DOCX/TXT parsers, explainable ATS & JD matching engine, grammar/readability analyzer, AI Improvement Studio (optional Gemini/OpenAI provider + deterministic truthful local NLP engine), Skills Gap Analyzer, Career Recommendation Engine, and ReportLab/HTML PDF Resume & Report exporter.
   - **Frontend (`frontend/`)**: Linear/Vercel/Notion-inspired SaaS web application with Landing Page, Auth Views, Career Intelligence Dashboard (interactive SVG/Canvas charts), Drag-and-Drop Resume Analyzer, Job Description Intelligence, AI Improvement Studio (before/after diffs), AI Resume Builder (Modern, Minimal, Academic templates + live preview + PDF/print export), Skills Gap Roadmap, Career Explorer, Dark/Light theme toggle, skeleton loaders, toast notifications, and responsive navigation.
   - **Verification (`tests/`)**: Comprehensive `pytest` / `unittest` suite covering auth, isolation, parsing, invalid files, scoring transparency, JD matching, improvement truthfulness, resume builder CRUD & PDF export, skills gap, career recommendations, rate limiting, and API error handling.
