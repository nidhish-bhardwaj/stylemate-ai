"""Firebase Admin SDK initialization, ID token verification, Firestore, and Storage helpers."""

import json
import logging
from pathlib import Path
from typing import Any, Optional

import firebase_admin
from fastapi import status
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials, firestore, storage

from app.config import get_settings
from app.core.exceptions import StyleMateError

logger = logging.getLogger(__name__)

_BACKEND_ROOT = Path(__file__).resolve().parents[2]
_firebase_app: Optional[firebase_admin.App] = None


def _resolve_credentials_path(raw_path: str) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    if path.exists():
        return path.resolve()
    return (_BACKEND_ROOT / path).resolve()


def get_firebase_app() -> firebase_admin.App:
    """Initialize (once) and return the Firebase Admin App."""
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return _firebase_app

    settings = get_settings()
    raw_json = settings.firebase_credentials_json.strip()
    if raw_json:
        try:
            cred = credentials.Certificate(json.loads(raw_json))
        except Exception as exc:
            raise StyleMateError(
                "FIREBASE_CREDENTIALS_JSON is not valid service account JSON.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                error_code="FIREBASE_CREDENTIALS_INVALID",
            ) from exc
    elif settings.firebase_credentials_path.strip():
        cred_path = _resolve_credentials_path(settings.firebase_credentials_path.strip())
        if not cred_path.exists():
            raise StyleMateError(
                "Configured Firebase service account file was not found.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                error_code="FIREBASE_CREDENTIALS_MISSING",
            )
        cred = credentials.Certificate(str(cred_path))
    else:
        raise StyleMateError(
            "Firebase credentials are not configured on the server.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="FIREBASE_NOT_CONFIGURED",
        )
    options: dict[str, Any] = {}
    if settings.firebase_storage_bucket.strip():
        options["storageBucket"] = settings.firebase_storage_bucket.strip()

    _firebase_app = firebase_admin.initialize_app(cred, options or None)
    logger.info("Initialized Firebase Admin SDK for project credentials.")
    return _firebase_app


def verify_firebase_id_token(id_token: str) -> dict[str, Any]:
    """Verify a Firebase ID token and return its decoded claims."""
    app = get_firebase_app()
    try:
        return firebase_auth.verify_id_token(id_token, app=app)
    except firebase_auth.ExpiredIdTokenError as exc:
        raise StyleMateError(
            "Authentication token has expired. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="TOKEN_EXPIRED",
        ) from exc
    except firebase_auth.RevokedIdTokenError as exc:
        raise StyleMateError(
            "Authentication token has been revoked. Please sign in again.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="TOKEN_REVOKED",
        ) from exc
    except (firebase_auth.InvalidIdTokenError, ValueError) as exc:
        raise StyleMateError(
            "Invalid authentication token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_TOKEN",
        ) from exc


def get_firestore_client():
    """Return the Cloud Firestore client bound to the initialized Firebase app."""
    app = get_firebase_app()
    return firestore.client(app=app)


def get_storage_bucket():
    """Return the configured Firebase Storage bucket."""
    settings = get_settings()
    if not settings.firebase_storage_bucket.strip():
        raise StyleMateError(
            "Firebase Storage bucket is not configured.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="STORAGE_NOT_CONFIGURED",
        )
    app = get_firebase_app()
    return storage.bucket(name=settings.firebase_storage_bucket.strip(), app=app)
