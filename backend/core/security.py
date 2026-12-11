"""Security utilities: password hashing, signed tokens, upload validation, and rate limiting."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Deque, Dict, Optional, Tuple

PBKDF2_ITERATIONS = 200_000
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    hash_b64 = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_b64}${hash_b64}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        scheme, iter_str, salt_b64, expected_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(expected_b64.encode("ascii"))
    except Exception:
        return False

    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def create_access_token(user_id: str, email: str, secret_key: str, ttl_hours: int = 24) -> str:
    """Create a compact HMAC-SHA256 signed bearer token."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + (ttl_hours * 3600),
        "jti": secrets.token_hex(8),
    }
    header_part = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_part = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_part}.{payload_part}".encode("ascii")
    sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_part}.{payload_part}.{_b64url_encode(sig)}"


def decode_access_token(token: str, secret_key: str) -> Optional[Dict[str, object]]:
    """Verify signature and expiration of a bearer token and return its payload, or None."""
    if not token or token.count(".") != 2:
        return None
    try:
        header_part, payload_part, sig_part = token.split(".", 2)
        signing_input = f"{header_part}.{payload_part}".encode("ascii")
        expected_sig = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_part)
        if not hmac.compare_digest(actual_sig, expected_sig):
            return None
        payload = json.loads(_b64url_decode(payload_part).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        if not payload.get("sub"):
            return None
        return payload
    except Exception:
        return None


def sanitize_filename(filename: str) -> str:
    """Strip path components and unsafe characters from an uploaded filename."""
    base = Path(filename or "resume").name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned[:120] or "resume"


def validate_uploaded_file(filename: str, content: bytes, max_size_bytes: int) -> Tuple[str, str]:
    """
    Validate file size, extension, and magic-byte signature.

    Returns (sanitized_filename, normalized_extension).
    Raises ValueError on any validation failure.
    """
    if not filename:
        raise ValueError("No filename was provided.")
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Allowed formats: PDF, DOCX, and TXT.")
    if not content:
        raise ValueError("Uploaded file is empty.")
    if len(content) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise ValueError(f"File exceeds the maximum allowed size of {max_mb} MB.")

    if ext == "pdf":
        if not content.lstrip()[:5].startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file signature.")
    elif ext == "docx":
        if not content.startswith(b"PK\x03\x04"):
            raise ValueError("Invalid DOCX archive signature.")
    elif ext == "txt":
        if b"\x00" in content[:4096]:
            raise ValueError("Binary content is not allowed in TXT uploads.")

    return safe_name, ext


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by client/route bucket."""

    def __init__(self) -> None:
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_seconds: int = 60) -> Tuple[bool, int]:
        """Record an attempt and return (is_allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(window_seconds - (now - q[0])) + 1)
                return False, retry_after
            q.append(now)
            return True, 0
