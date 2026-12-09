"""Image validation utilities for clothing uploads."""

from dataclasses import dataclass
from io import BytesIO

from fastapi import status
from PIL import Image, UnidentifiedImageError

from app.core.exceptions import StyleMateError

MAX_IMAGE_SIZE_BYTES = 7 * 1024 * 1024  # 7 MB

_ALLOWED_FORMATS = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}


@dataclass(frozen=True)
class ValidatedImage:
    """Validated image payload metadata."""

    data: bytes
    mime_type: str
    extension: str
    width: int
    height: int


def validate_clothing_image(raw_bytes: bytes) -> ValidatedImage:
    """Verify image size, magic bytes, and dimensions using Pillow."""
    if not raw_bytes:
        raise StyleMateError(
            "Uploaded image file is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="EMPTY_IMAGE",
        )

    if len(raw_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise StyleMateError(
            "Image exceeds the 7 MB maximum upload limit.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="IMAGE_TOO_LARGE",
        )

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            width, height = img.size
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise StyleMateError(
            "Unsupported or corrupted image file. Please upload JPEG, PNG, or WEBP.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_IMAGE",
        ) from exc

    if img_format not in _ALLOWED_FORMATS:
        raise StyleMateError(
            f"Image format '{img_format or 'unknown'}' is not supported. Use JPEG, PNG, or WEBP.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="UNSUPPORTED_IMAGE_FORMAT",
        )

    mime_type, extension = _ALLOWED_FORMATS[img_format]
    return ValidatedImage(
        data=raw_bytes,
        mime_type=mime_type,
        extension=extension,
        width=width,
        height=height,
    )
