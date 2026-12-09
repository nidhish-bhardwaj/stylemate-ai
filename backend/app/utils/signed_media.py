"""Private local media storage and HMAC-signed URL helpers.

Used as a secure fallback when a Firebase Storage bucket has not been provisioned yet
(for example, on Firebase projects without Blaze billing enabled).
"""

import hashlib
import hmac
import os
from pathlib import Path
import time
from urllib.parse import urlencode

from fastapi import status

from app.config import get_settings
from app.core.exceptions import StyleMateError

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_LOCAL_STORAGE_ROOT = (_BACKEND_ROOT / ".local_storage").resolve()
_EPHEMERAL_FALLBACK_KEY = os.urandom(32).hex()


def _signing_secret() -> bytes:
    settings = get_settings()
    seed = (
        settings.gemini_api_key.strip()
        or settings.firebase_credentials_path.strip()
        or _EPHEMERAL_FALLBACK_KEY
    )
    return hashlib.sha256(f"stylemate-media:{seed}".encode("utf-8")).digest()


def _safe_resolve(storage_path: str) -> Path:
    cleaned = storage_path.lstrip("/\\")
    target = (_LOCAL_STORAGE_ROOT / cleaned).resolve()
    if _LOCAL_STORAGE_ROOT not in target.parents:
        raise StyleMateError(
            "Invalid media storage path.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_MEDIA_PATH",
        )
    return target


def save_local_media(storage_path: str, data: bytes) -> None:
    """Persist validated image bytes inside the private local storage directory."""
    target = _safe_resolve(storage_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def read_local_media(storage_path: str) -> bytes:
    """Read bytes for a stored local image, raising 404 if missing."""
    target = _safe_resolve(storage_path)
    if not target.is_file():
        raise StyleMateError(
            "Requested image was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="MEDIA_NOT_FOUND",
        )
    return target.read_bytes()


def delete_local_media(storage_path: str) -> None:
    """Delete a local media file if it exists."""
    target = _safe_resolve(storage_path)
    if target.is_file():
        target.unlink()


def create_local_signed_url(storage_path: str, ttl_seconds: int = 7200) -> str:
    """Generate a time-limited HMAC-signed relative URL for private image retrieval."""
    expires = int(time.time()) + ttl_seconds
    payload = f"{storage_path}:{expires}".encode("utf-8")
    sig = hmac.new(_signing_secret(), payload, hashlib.sha256).hexdigest()
    query = urlencode({"path": storage_path, "expires": expires, "sig": sig})
    return f"/api/v1/wardrobe/media?{query}"


def verify_local_signed_url(storage_path: str, expires: int, sig: str) -> bool:
    """Verify expiration and HMAC signature using constant-time comparison."""
    if expires < int(time.time()):
        return False
    payload = f"{storage_path}:{expires}".encode("utf-8")
    expected = hmac.new(_signing_secret(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)
