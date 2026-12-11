"""Modular AI service with strict JSON validation, anti-fabrication guardrails, and local fallback."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List

import httpx

from backend.core.config import Settings
from backend.services.taxonomy import STRONG_ACTION_VERBS, WEAK_PHRASES

TRUTHFULNESS_NOTE = (
    "Truthfulness guarantee: Improvements refine phrasing and clarity using only your provided "
    "information. Bracketed placeholders like [X%] indicate where you may insert verified metrics."
)

WEAK_REPLACEMENTS = {
    "responsible for": "Led",
    "worked on": "Built",
    "helped with": "Contributed to",
    "assisted in": "Supported",
    "duties included": "Executed",
    "tasked with": "Delivered",
    "involved in": "Collaborated on",
    "handled": "Managed",
}


class AIService:
    """Configurable AI Improvement Studio supporting Gemini, OpenAI, and deterministic local NLP."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def provider_status(self) -> Dict[str, Any]:
        provider = self.settings.ai_provider
        if provider == "gemini" and self.settings.gemini_api_key:
            return {
                "configured_provider": "gemini",
                "active_mode": "gemini",
                "model": self.settings.gemini_model,
                "external_api_ready": True,
                "note": "Google Gemini API is configured. Falls back to local NLP automatically if unavailable.",
            }
        if provider == "openai" and self.settings.openai_api_key:
            return {
                "configured_provider": "openai",
                "active_mode": "openai",
                "model": self.settings.openai_model,
                "external_api_ready": True,
                "note": "OpenAI API is configured. Falls back to local NLP automatically if unavailable.",
            }
        return {
            "configured_provider": provider,
            "active_mode": "local",
            "model": "deterministic-nlp-v1",
            "external_api_ready": False,
            "note": (
                "No external AI API key is configured. Running truthful local NLP rewriting and "
                "explainable scoring. Set AI_PROVIDER and GEMINI_API_KEY or OPENAI_API_KEY in .env to enable LLM mode."
            ),
        }

    def improve_content(
        self,
        mode: str,
        text: str,
        target_role: str = "Software Engineer",
        context: str = "",
    ) -> Dict[str, Any]:
        """Improve a bullet point, professional summary, or project description truthfully."""
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Input text cannot be empty.")

        status = self.provider_status()
        if status["external_api_ready"]:
            try:
                llm_result = self._call_external_llm(mode, cleaned, target_role, context)
                llm_result["provider_used"] = status["active_mode"]
                llm_result["fallback_used"] = False
                llm_result["truthfulness_note"] = TRUTHFULNESS_NOTE
                return llm_result
            except Exception as exc:
                local_result = self._local_improve(mode, cleaned, target_role, context)
                local_result["provider_used"] = "local"
                local_result["fallback_used"] = True
                local_result["fallback_reason"] = f"External AI provider unavailable ({type(exc).__name__}); used local NLP engine."
                local_result["truthfulness_note"] = TRUTHFULNESS_NOTE
                return local_result

        local_result = self._local_improve(mode, cleaned, target_role, context)
        local_result["provider_used"] = "local"
        local_result["fallback_used"] = False
        local_result["truthfulness_note"] = TRUTHFULNESS_NOTE
        return local_result

    def _call_external_llm(
        self, mode: str, text: str, target_role: str, context: str
    ) -> Dict[str, Any]:
        prompt = (
            "You are a factual, conservative career editor. Improve the following resume text "
            f"(mode={mode}) for target role '{target_role}'.\n"
            "STRICT RULES:\n"
            "1. Never invent employers, degrees, certifications, tools, or numeric metrics.\n"
            "2. If metrics are missing, add a bracketed placeholder like [X%] or [N users] so the user can verify.\n"
            "3. Return ONLY valid JSON with keys: improved (string), changes (array of strings), "
            "action_verbs_suggested (array of strings), missing_info_prompts (array of strings).\n\n"
            f"Context: {context or 'None'}\n"
            f"Original text:\n{text}"
        )

        if self.settings.ai_provider == "gemini":
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
            )
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
            }
            resp = httpx.post(url, json=payload, timeout=15.0)
            resp.raise_for_status()
            data = resp.json()
            raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
        elif self.settings.ai_provider == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
            payload = {
                "model": self.settings.openai_model,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "user", "content": prompt}],
            }
            resp = httpx.post(url, headers=headers, json=payload, timeout=15.0)
            resp.raise_for_status()
            data = resp.json()
            raw_json = data["choices"][0]["message"]["content"]
        else:
            raise RuntimeError("External provider not configured")

        parsed = json.loads(raw_json)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("improved"), str):
            raise ValueError("Invalid JSON schema from AI provider")

        return {
            "mode": mode,
            "original": text,
            "improved": parsed["improved"].strip(),
            "changes": [str(c) for c in parsed.get("changes", [])][:6],
            "action_verbs_suggested": [str(v) for v in parsed.get("action_verbs_suggested", [])][:6],
            "missing_info_prompts": [str(m) for m in parsed.get("missing_info_prompts", [])][:4],
        }

    def _local_improve(
        self, mode: str, text: str, target_role: str, context: str
    ) -> Dict[str, Any]:
        changes: List[str] = []
        missing_info_prompts: List[str] = []
        improved = re.sub(r"\s+", " ", text).strip()

        # Remove first-person pronouns
        without_fp = re.sub(r"\b(?:I|my|me)\b\s*", "", improved, flags=re.IGNORECASE).strip()
        if without_fp != improved:
            improved = without_fp
            changes.append("Removed first-person pronouns for concise resume tone.")

        if mode == "bullet":
            lower = improved.lower()
            replaced = False
            for weak, strong in WEAK_REPLACEMENTS.items():
                if lower.startswith(weak):
                    rest = improved[len(weak):].lstrip(" ,:-")
                    improved = f"{strong} {rest}"
                    changes.append(f"Replaced passive opening '{weak}' with action verb '{strong}'.")
                    replaced = True
                    break

            first_word = (improved.split() or [""])[0].lower().rstrip(",.:;")
            if not replaced and first_word not in STRONG_ACTION_VERBS:
                improved = f"Developed {improved[0].lower() + improved[1:]}" if len(improved) > 1 else improved
                changes.append("Added direct action-verb lead ('Developed').")

            if not re.search(r"\d", improved):
                improved = improved.rstrip(".") + ", achieving [measurable outcome, e.g., X% faster / N users]."
                missing_info_prompts.append("Add a verified metric (latency, percentage improvement, or user count) if available.")
                changes.append("Flagged where to insert a verified outcome metric without fabricating numbers.")
            elif not improved.endswith("."):
                improved += "."

        elif mode == "objective":
            if improved:
                improved = improved[0].upper() + improved[1:]
            if not improved.endswith("."):
                improved += "."
            ctx_part = f" applying {context}" if context else ""
            has_exact_role = bool(re.search(rf"\b{re.escape(target_role.lower())}\b", improved.lower()))
            if not has_exact_role or len(improved.split()) < 16:
                improved = (
                    f"Motivated {target_role} candidate{ctx_part} seeking to contribute verified engineering "
                    f"fundamentals and collaborative execution. {improved}"
                )
                changes.append(f"Structured a concise fresher/entry-level career objective targeting '{target_role}'.")
            if not changes:
                changes.append("Refined career objective tone and target-role clarity.")

        elif mode == "summary":
            if improved:
                improved = improved[0].upper() + improved[1:]
            if not improved.endswith("."):
                improved += "."
            if target_role.lower() not in improved.lower():
                improved += f" Focused on applying verified skills toward {target_role} deliverables."
                changes.append(f"Aligned summary closing cleanly to target role '{target_role}'.")
            if len(text.split()) < 22:
                missing_info_prompts.append("Consider adding your verified core tech stack and domain focus (2–3 sentences total).")
            if not changes:
                changes.append("Normalized spacing, capitalization, and concise third-person phrasing.")

        elif mode == "project":
            if improved:
                improved = improved[0].upper() + improved[1:]
            if not improved.endswith("."):
                improved += "."
            lower = improved.lower()
            for weak in WEAK_PHRASES:
                if weak in lower:
                    improved = re.sub(re.escape(weak), "implemented", improved, flags=re.IGNORECASE)
                    changes.append(f"Strengthened passive phrase '{weak}' -> 'implemented'.")
            if context and context.lower() not in improved.lower():
                improved += f" Built with {context}."
                changes.append("Appended provided tech stack context.")
            if not re.search(r"\d", improved):
                missing_info_prompts.append("Include your specific architectural role and any verified benchmark or user adoption metric.")

        else:
            raise ValueError("Unsupported improvement mode. Choose 'bullet', 'summary', 'objective', or 'project'.")

        suggested_verbs = [
            v.capitalize() for v in ("Engineered", "Architected", "Implemented", "Automated", "Optimized", "Delivered")
        ]

        return {
            "mode": mode,
            "original": text,
            "improved": improved,
            "changes": changes or ["Refined formatting and punctuation while preserving original facts."],
            "action_verbs_suggested": suggested_verbs,
            "missing_info_prompts": missing_info_prompts,
        }
