"""SQLite persistence layer with strict user-level data isolation."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """Lightweight SQLite wrapper managing schema setup and user-scoped queries."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    target_role TEXT NOT NULL DEFAULT 'Software Engineer',
                    experience_level TEXT NOT NULL DEFAULT 'fresher',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS resume_analyses (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    target_role TEXT NOT NULL,
                    raw_text TEXT NOT NULL,
                    structured_json TEXT NOT NULL,
                    score_json TEXT NOT NULL,
                    ats_score INTEGER NOT NULL,
                    quality_score INTEGER NOT NULL,
                    version_label TEXT NOT NULL DEFAULT 'v1',
                    parent_analysis_id TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_analyses_user_created
                    ON resume_analyses(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS jd_matches (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    analysis_id TEXT,
                    job_title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    jd_text TEXT NOT NULL,
                    extracted_jd_json TEXT NOT NULL,
                    match_result_json TEXT NOT NULL,
                    match_score INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (analysis_id) REFERENCES resume_analyses(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_jd_matches_user_created
                    ON jd_matches(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS built_resumes (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    template TEXT NOT NULL,
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_built_resumes_user_updated
                    ON built_resumes(user_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS skill_progress (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    skill_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    status TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, skill_name),
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS interview_sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    analysis_id TEXT,
                    target_role TEXT NOT NULL,
                    experience_level TEXT NOT NULL,
                    questions_json TEXT NOT NULL,
                    prep_plan_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (analysis_id) REFERENCES resume_analyses(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_interview_sessions_user
                    ON interview_sessions(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS interview_attempts (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    question_text TEXT NOT NULL,
                    user_answer TEXT NOT NULL,
                    evaluation_json TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS cover_letters (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    analysis_id TEXT,
                    job_title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    tone TEXT NOT NULL,
                    letter_format TEXT NOT NULL,
                    content_text TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (analysis_id) REFERENCES resume_analyses(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_cover_letters_user
                    ON cover_letters(user_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS job_applications (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    location TEXT NOT NULL DEFAULT '',
                    job_url TEXT NOT NULL DEFAULT '',
                    salary_range TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'saved',
                    application_date TEXT NOT NULL DEFAULT '',
                    interview_date TEXT NOT NULL DEFAULT '',
                    follow_up_date TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_applications_user
                    ON job_applications(user_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS profile_reviews (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    github_url TEXT NOT NULL DEFAULT '',
                    linkedin_url TEXT NOT NULL DEFAULT '',
                    review_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS portfolios (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    layout TEXT NOT NULL,
                    content_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                );
                """
            )
            # Safe forward migrations for pre-existing SQLite databases
            user_cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "target_role" not in user_cols:
                conn.execute("ALTER TABLE users ADD COLUMN target_role TEXT NOT NULL DEFAULT 'Software Engineer'")
            if "experience_level" not in user_cols:
                conn.execute("ALTER TABLE users ADD COLUMN experience_level TEXT NOT NULL DEFAULT 'fresher'")

            analysis_cols = {r["name"] for r in conn.execute("PRAGMA table_info(resume_analyses)").fetchall()}
            if "version_label" not in analysis_cols:
                conn.execute("ALTER TABLE resume_analyses ADD COLUMN version_label TEXT NOT NULL DEFAULT 'v1'")
            if "parent_analysis_id" not in analysis_cols:
                conn.execute("ALTER TABLE resume_analyses ADD COLUMN parent_analysis_id TEXT")

    # --- Users ---
    def create_user(self, email: str, full_name: str, password_hash: str) -> Dict[str, Any]:
        user_id = str(uuid.uuid4())
        created_at = utc_now_iso()
        normalized_email = email.strip().lower()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO users (id, email, full_name, password_hash, target_role, experience_level, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user_id, normalized_email, full_name.strip(), password_hash, "Software Engineer", "fresher", created_at),
            )
        return {
            "id": user_id,
            "email": normalized_email,
            "full_name": full_name.strip(),
            "target_role": "Software Engineer",
            "experience_level": "fresher",
            "created_at": created_at,
        }

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, email, full_name, password_hash, target_role, experience_level, created_at FROM users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, email, full_name, target_role, experience_level, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def update_user_profile(
        self,
        user_id: str,
        full_name: str,
        target_role: str,
        experience_level: str,
    ) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            conn.execute(
                "UPDATE users SET full_name = ?, target_role = ?, experience_level = ? WHERE id = ?",
                (full_name.strip(), target_role.strip(), experience_level.strip(), user_id),
            )
        return self.get_user_by_id(user_id)

    def update_user_password(self, user_id: str, new_password_hash: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (new_password_hash, user_id),
            )
            return cur.rowcount > 0

    # --- Resume Analyses ---
    def create_analysis(
        self,
        user_id: str,
        filename: str,
        file_type: str,
        target_role: str,
        raw_text: str,
        structured_data: Dict[str, Any],
        score_data: Dict[str, Any],
        version_label: str = "v1",
        parent_analysis_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        analysis_id = str(uuid.uuid4())
        created_at = utc_now_iso()
        ats_score = int(score_data.get("ats_score", 0))
        quality_score = int(score_data.get("quality_score", 0))
        with self.connect() as conn:
            if version_label == "v1":
                count_row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM resume_analyses WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
                version_label = f"v{(count_row['cnt'] if count_row else 0) + 1}"
            conn.execute(
                """
                INSERT INTO resume_analyses
                (id, user_id, filename, file_type, target_role, raw_text, structured_json, score_json, ats_score, quality_score, version_label, parent_analysis_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis_id,
                    user_id,
                    filename,
                    file_type,
                    target_role,
                    raw_text,
                    json.dumps(structured_data),
                    json.dumps(score_data),
                    ats_score,
                    quality_score,
                    version_label,
                    parent_analysis_id,
                    created_at,
                ),
            )
        return {
            "id": analysis_id,
            "user_id": user_id,
            "filename": filename,
            "file_type": file_type,
            "target_role": target_role,
            "raw_text": raw_text,
            "structured": structured_data,
            "scores": score_data,
            "ats_score": ats_score,
            "quality_score": quality_score,
            "version_label": version_label,
            "parent_analysis_id": parent_analysis_id,
            "created_at": created_at,
        }

    def list_analyses(self, user_id: str, limit: int = 50, search: str = "") -> List[Dict[str, Any]]:
        with self.connect() as conn:
            if search.strip():
                like = f"%{search.strip()}%"
                rows = conn.execute(
                    """
                    SELECT id, user_id, filename, file_type, target_role, structured_json, score_json, ats_score, quality_score, version_label, parent_analysis_id, created_at
                    FROM resume_analyses
                    WHERE user_id = ? AND (filename LIKE ? OR target_role LIKE ? OR version_label LIKE ?)
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (user_id, like, like, like, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, user_id, filename, file_type, target_role, structured_json, score_json, ats_score, quality_score, version_label, parent_analysis_id, created_at
                    FROM resume_analyses
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (user_id, limit),
                ).fetchall()
        results: List[Dict[str, Any]] = []
        for row in rows:
            results.append(
                {
                    "id": row["id"],
                    "filename": row["filename"],
                    "file_type": row["file_type"],
                    "target_role": row["target_role"],
                    "structured": json.loads(row["structured_json"]),
                    "scores": json.loads(row["score_json"]),
                    "ats_score": row["ats_score"],
                    "quality_score": row["quality_score"],
                    "version_label": row["version_label"],
                    "parent_analysis_id": row["parent_analysis_id"],
                    "created_at": row["created_at"],
                }
            )
        return results

    def get_analysis(self, user_id: str, analysis_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT id, user_id, filename, file_type, target_role, raw_text, structured_json, score_json, ats_score, quality_score, version_label, parent_analysis_id, created_at
                FROM resume_analyses
                WHERE id = ? AND user_id = ?
                """,
                (analysis_id, user_id),
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "filename": row["filename"],
            "file_type": row["file_type"],
            "target_role": row["target_role"],
            "raw_text": row["raw_text"],
            "structured": json.loads(row["structured_json"]),
            "scores": json.loads(row["score_json"]),
            "ats_score": row["ats_score"],
            "quality_score": row["quality_score"],
            "version_label": row["version_label"],
            "parent_analysis_id": row["parent_analysis_id"],
            "created_at": row["created_at"],
        }

    def update_analysis_version_label(self, user_id: str, analysis_id: str, version_label: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE resume_analyses SET version_label = ? WHERE id = ? AND user_id = ?",
                (version_label.strip(), analysis_id, user_id),
            )
            return cur.rowcount > 0

    def delete_analysis(self, user_id: str, analysis_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM resume_analyses WHERE id = ? AND user_id = ?",
                (analysis_id, user_id),
            )
            return cur.rowcount > 0

    # --- JD Matches ---
    def create_jd_match(
        self,
        user_id: str,
        analysis_id: Optional[str],
        job_title: str,
        company: str,
        jd_text: str,
        extracted_jd: Dict[str, Any],
        match_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        match_id = str(uuid.uuid4())
        created_at = utc_now_iso()
        match_score = int(match_result.get("ats_score", 0))
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO jd_matches
                (id, user_id, analysis_id, job_title, company, jd_text, extracted_jd_json, match_result_json, match_score, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    match_id,
                    user_id,
                    analysis_id,
                    job_title,
                    company,
                    jd_text,
                    json.dumps(extracted_jd),
                    json.dumps(match_result),
                    match_score,
                    created_at,
                ),
            )
        return {
            "id": match_id,
            "analysis_id": analysis_id,
            "job_title": job_title,
            "company": company,
            "extracted_jd": extracted_jd,
            "match_result": match_result,
            "match_score": match_score,
            "created_at": created_at,
        }

    def list_jd_matches(self, user_id: str, limit: int = 30) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, analysis_id, job_title, company, extracted_jd_json, match_result_json, match_score, created_at
                FROM jd_matches
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "analysis_id": r["analysis_id"],
                "job_title": r["job_title"],
                "company": r["company"],
                "extracted_jd": json.loads(r["extracted_jd_json"]),
                "match_result": json.loads(r["match_result_json"]),
                "match_score": r["match_score"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # --- Built Resumes ---
    def save_built_resume(
        self,
        user_id: str,
        title: str,
        template: str,
        content: Dict[str, Any],
        resume_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            if resume_id:
                existing = conn.execute(
                    "SELECT id, created_at FROM built_resumes WHERE id = ? AND user_id = ?",
                    (resume_id, user_id),
                ).fetchone()
                if not existing:
                    raise KeyError("Resume draft not found.")
                conn.execute(
                    """
                    UPDATE built_resumes
                    SET title = ?, template = ?, content_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (title, template, json.dumps(content), now, resume_id, user_id),
                )
                created_at = existing["created_at"]
            else:
                resume_id = str(uuid.uuid4())
                created_at = now
                conn.execute(
                    """
                    INSERT INTO built_resumes (id, user_id, title, template, content_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (resume_id, user_id, title, template, json.dumps(content), created_at, now),
                )
        return {
            "id": resume_id,
            "title": title,
            "template": template,
            "content": content,
            "created_at": created_at,
            "updated_at": now,
        }

    def list_built_resumes(self, user_id: str) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, template, content_json, created_at, updated_at
                FROM built_resumes
                WHERE user_id = ?
                ORDER BY updated_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "title": r["title"],
                "template": r["template"],
                "content": json.loads(r["content_json"]),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def get_built_resume(self, user_id: str, resume_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT id, title, template, content_json, created_at, updated_at
                FROM built_resumes
                WHERE id = ? AND user_id = ?
                """,
                (resume_id, user_id),
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "title": row["title"],
            "template": row["template"],
            "content": json.loads(row["content_json"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def delete_built_resume(self, user_id: str, resume_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM built_resumes WHERE id = ? AND user_id = ?",
                (resume_id, user_id),
            )
            return cur.rowcount > 0

    # --- Skill Progress ---
    def set_skill_progress(self, user_id: str, skill_name: str, category: str, status: str) -> Dict[str, Any]:
        now = utc_now_iso()
        skill_id = str(uuid.uuid4())
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO skill_progress (id, user_id, skill_name, category, status, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, skill_name) DO UPDATE SET
                    category = excluded.category,
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (skill_id, user_id, skill_name, category, status, now),
            )
        return {"skill_name": skill_name, "category": category, "status": status, "updated_at": now}

    def list_skill_progress(self, user_id: str) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT skill_name, category, status, updated_at FROM skill_progress WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,),
            ).fetchall()
        return [dict(r) for r in rows]


    # --- Interview Assistant ---
    def create_interview_session(
        self,
        user_id: str,
        analysis_id: Optional[str],
        target_role: str,
        experience_level: str,
        questions: List[Dict[str, Any]],
        prep_plan: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        session_id = str(uuid.uuid4())
        created_at = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO interview_sessions (id, user_id, analysis_id, target_role, experience_level, questions_json, prep_plan_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    user_id,
                    analysis_id,
                    target_role,
                    experience_level,
                    json.dumps(questions),
                    json.dumps(prep_plan),
                    created_at,
                ),
            )
        return {
            "id": session_id,
            "analysis_id": analysis_id,
            "target_role": target_role,
            "experience_level": experience_level,
            "questions": questions,
            "prep_plan": prep_plan,
            "created_at": created_at,
        }

    def list_interview_sessions(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, analysis_id, target_role, experience_level, questions_json, prep_plan_json, created_at
                FROM interview_sessions
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "analysis_id": r["analysis_id"],
                "target_role": r["target_role"],
                "experience_level": r["experience_level"],
                "questions": json.loads(r["questions_json"]),
                "prep_plan": json.loads(r["prep_plan_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def get_interview_session(self, user_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            r = conn.execute(
                """
                SELECT id, analysis_id, target_role, experience_level, questions_json, prep_plan_json, created_at
                FROM interview_sessions
                WHERE id = ? AND user_id = ?
                """,
                (session_id, user_id),
            ).fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "analysis_id": r["analysis_id"],
            "target_role": r["target_role"],
            "experience_level": r["experience_level"],
            "questions": json.loads(r["questions_json"]),
            "prep_plan": json.loads(r["prep_plan_json"]),
            "created_at": r["created_at"],
        }

    def save_interview_attempt(
        self,
        user_id: str,
        session_id: str,
        question_id: str,
        question_text: str,
        user_answer: str,
        evaluation: Dict[str, Any],
    ) -> Dict[str, Any]:
        attempt_id = str(uuid.uuid4())
        created_at = utc_now_iso()
        score = int(evaluation.get("score", 0))
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO interview_attempts (id, user_id, session_id, question_id, question_text, user_answer, evaluation_json, score, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (attempt_id, user_id, session_id, question_id, question_text, user_answer, json.dumps(evaluation), score, created_at),
            )
        return {
            "id": attempt_id,
            "session_id": session_id,
            "question_id": question_id,
            "question_text": question_text,
            "user_answer": user_answer,
            "evaluation": evaluation,
            "score": score,
            "created_at": created_at,
        }

    def list_interview_attempts(self, user_id: str, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            if session_id:
                rows = conn.execute(
                    """
                    SELECT id, session_id, question_id, question_text, user_answer, evaluation_json, score, created_at
                    FROM interview_attempts
                    WHERE user_id = ? AND session_id = ?
                    ORDER BY created_at DESC
                    """,
                    (user_id, session_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, session_id, question_id, question_text, user_answer, evaluation_json, score, created_at
                    FROM interview_attempts
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    LIMIT 30
                    """,
                    (user_id,),
                ).fetchall()
        return [
            {
                "id": r["id"],
                "session_id": r["session_id"],
                "question_id": r["question_id"],
                "question_text": r["question_text"],
                "user_answer": r["user_answer"],
                "evaluation": json.loads(r["evaluation_json"]),
                "score": r["score"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # --- Cover Letters ---
    def save_cover_letter(
        self,
        user_id: str,
        job_title: str,
        company: str,
        tone: str,
        letter_format: str,
        content_text: str,
        analysis_id: Optional[str] = None,
        letter_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            if letter_id:
                existing = conn.execute(
                    "SELECT id, created_at, analysis_id FROM cover_letters WHERE id = ? AND user_id = ?",
                    (letter_id, user_id),
                ).fetchone()
                if not existing:
                    raise KeyError("Cover letter not found.")
                conn.execute(
                    """
                    UPDATE cover_letters
                    SET job_title = ?, company = ?, tone = ?, letter_format = ?, content_text = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (job_title, company, tone, letter_format, content_text, now, letter_id, user_id),
                )
                created_at = existing["created_at"]
                analysis_id = existing["analysis_id"]
            else:
                letter_id = str(uuid.uuid4())
                created_at = now
                conn.execute(
                    """
                    INSERT INTO cover_letters (id, user_id, analysis_id, job_title, company, tone, letter_format, content_text, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (letter_id, user_id, analysis_id, job_title, company, tone, letter_format, content_text, created_at, now),
                )
        return {
            "id": letter_id,
            "analysis_id": analysis_id,
            "job_title": job_title,
            "company": company,
            "tone": tone,
            "letter_format": letter_format,
            "content_text": content_text,
            "created_at": created_at,
            "updated_at": now,
        }

    def list_cover_letters(self, user_id: str, search: str = "") -> List[Dict[str, Any]]:
        with self.connect() as conn:
            if search.strip():
                like = f"%{search.strip()}%"
                rows = conn.execute(
                    """
                    SELECT id, analysis_id, job_title, company, tone, letter_format, content_text, created_at, updated_at
                    FROM cover_letters
                    WHERE user_id = ? AND (job_title LIKE ? OR company LIKE ?)
                    ORDER BY updated_at DESC
                    """,
                    (user_id, like, like),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, analysis_id, job_title, company, tone, letter_format, content_text, created_at, updated_at
                    FROM cover_letters
                    WHERE user_id = ?
                    ORDER BY updated_at DESC
                    """,
                    (user_id,),
                ).fetchall()
        return [dict(r) for r in rows]

    def get_cover_letter(self, user_id: str, letter_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            r = conn.execute(
                """
                SELECT id, analysis_id, job_title, company, tone, letter_format, content_text, created_at, updated_at
                FROM cover_letters
                WHERE id = ? AND user_id = ?
                """,
                (letter_id, user_id),
            ).fetchone()
        return dict(r) if r else None

    def delete_cover_letter(self, user_id: str, letter_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM cover_letters WHERE id = ? AND user_id = ?",
                (letter_id, user_id),
            )
            return cur.rowcount > 0

    # --- Job Application Tracker ---
    def save_application(
        self,
        user_id: str,
        company: str,
        role: str,
        status: str = "saved",
        location: str = "",
        job_url: str = "",
        salary_range: str = "",
        application_date: str = "",
        interview_date: str = "",
        follow_up_date: str = "",
        notes: str = "",
        app_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            if app_id:
                existing = conn.execute(
                    "SELECT id, created_at FROM job_applications WHERE id = ? AND user_id = ?",
                    (app_id, user_id),
                ).fetchone()
                if not existing:
                    raise KeyError("Application not found.")
                conn.execute(
                    """
                    UPDATE job_applications
                    SET company = ?, role = ?, location = ?, job_url = ?, salary_range = ?, status = ?,
                        application_date = ?, interview_date = ?, follow_up_date = ?, notes = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        company, role, location, job_url, salary_range, status,
                        application_date, interview_date, follow_up_date, notes, now, app_id, user_id,
                    ),
                )
                created_at = existing["created_at"]
            else:
                app_id = str(uuid.uuid4())
                created_at = now
                conn.execute(
                    """
                    INSERT INTO job_applications
                    (id, user_id, company, role, location, job_url, salary_range, status, application_date, interview_date, follow_up_date, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        app_id, user_id, company, role, location, job_url, salary_range, status,
                        application_date, interview_date, follow_up_date, notes, created_at, now,
                    ),
                )
        return {
            "id": app_id,
            "company": company,
            "role": role,
            "location": location,
            "job_url": job_url,
            "salary_range": salary_range,
            "status": status,
            "application_date": application_date,
            "interview_date": interview_date,
            "follow_up_date": follow_up_date,
            "notes": notes,
            "created_at": created_at,
            "updated_at": now,
        }

    def list_applications(self, user_id: str, status_filter: str = "", search: str = "") -> List[Dict[str, Any]]:
        query = """
            SELECT id, company, role, location, job_url, salary_range, status,
                   application_date, interview_date, follow_up_date, notes, created_at, updated_at
            FROM job_applications
            WHERE user_id = ?
        """
        params: List[Any] = [user_id]
        if status_filter.strip():
            query += " AND status = ?"
            params.append(status_filter.strip())
        if search.strip():
            like = f"%{search.strip()}%"
            query += " AND (company LIKE ? OR role LIKE ? OR notes LIKE ?)"
            params.extend([like, like, like])
        query += " ORDER BY updated_at DESC"
        with self.connect() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()
        return [dict(r) for r in rows]

    def delete_application(self, user_id: str, app_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM job_applications WHERE id = ? AND user_id = ?",
                (app_id, user_id),
            )
            return cur.rowcount > 0

    # --- LinkedIn & GitHub Profile Reviews ---
    def save_profile_review(
        self,
        user_id: str,
        github_url: str,
        linkedin_url: str,
        review_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        review_id = str(uuid.uuid4())
        created_at = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO profile_reviews (id, user_id, github_url, linkedin_url, review_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (review_id, user_id, github_url, linkedin_url, json.dumps(review_data), created_at),
            )
        return {
            "id": review_id,
            "github_url": github_url,
            "linkedin_url": linkedin_url,
            "review": review_data,
            "created_at": created_at,
        }

    def list_profile_reviews(self, user_id: str, limit: int = 15) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, github_url, linkedin_url, review_json, created_at
                FROM profile_reviews
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "github_url": r["github_url"],
                "linkedin_url": r["linkedin_url"],
                "review": json.loads(r["review_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # --- Portfolios ---
    def save_portfolio(
        self,
        user_id: str,
        title: str,
        layout: str,
        content: Dict[str, Any],
        portfolio_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            if portfolio_id:
                existing = conn.execute(
                    "SELECT id, created_at FROM portfolios WHERE id = ? AND user_id = ?",
                    (portfolio_id, user_id),
                ).fetchone()
                if not existing:
                    raise KeyError("Portfolio not found.")
                conn.execute(
                    """
                    UPDATE portfolios
                    SET title = ?, layout = ?, content_json = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (title, layout, json.dumps(content), now, portfolio_id, user_id),
                )
                created_at = existing["created_at"]
            else:
                portfolio_id = str(uuid.uuid4())
                created_at = now
                conn.execute(
                    """
                    INSERT INTO portfolios (id, user_id, title, layout, content_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (portfolio_id, user_id, title, layout, json.dumps(content), created_at, now),
                )
        return {
            "id": portfolio_id,
            "title": title,
            "layout": layout,
            "content": content,
            "created_at": created_at,
            "updated_at": now,
        }

    def list_portfolios(self, user_id: str) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, layout, content_json, created_at, updated_at
                FROM portfolios
                WHERE user_id = ?
                ORDER BY updated_at DESC
                """,
                (user_id,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "title": r["title"],
                "layout": r["layout"],
                "content": json.loads(r["content_json"]),
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]

    def get_portfolio(self, user_id: str, portfolio_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            r = conn.execute(
                """
                SELECT id, title, layout, content_json, created_at, updated_at
                FROM portfolios
                WHERE id = ? AND user_id = ?
                """,
                (portfolio_id, user_id),
            ).fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "title": r["title"],
            "layout": r["layout"],
            "content": json.loads(r["content_json"]),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }

    def delete_portfolio(self, user_id: str, portfolio_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM portfolios WHERE id = ? AND user_id = ?",
                (portfolio_id, user_id),
            )
            return cur.rowcount > 0
