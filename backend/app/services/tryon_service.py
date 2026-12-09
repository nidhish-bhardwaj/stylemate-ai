"""Virtual Try-On service supporting IDM-VTON (Hugging Face Space) and Vertex AI.

Never fabricates fake previews when the configured provider is disabled or unavailable.
"""

from datetime import datetime, timezone
import logging
from pathlib import Path
import tempfile
from typing import Any, Optional
import uuid

from fastapi import status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from gradio_client import Client as GradioClient
from gradio_client import handle_file

from app.config import Settings, get_settings
from app.core.exceptions import StyleMateError
from app.core.firebase import get_storage_bucket
from app.schemas.tryon import VirtualTryOnResponse, VirtualTryOnStatusResponse
from app.services.wardrobe_service import SIGNED_URL_TTL, WardrobeService
from app.utils.image_validation import ValidatedImage, validate_clothing_image
from app.utils.signed_media import create_local_signed_url, save_local_media

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class VirtualTryOnService:
    """Isolated Virtual Try-On adapter supporting IDM-VTON and Vertex AI."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        wardrobe_service: Optional[WardrobeService] = None,
        bucket: Any | None = None,
        vertex_client: Any | None = None,
        gradio_client: Any | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._wardrobe_service = wardrobe_service
        self._bucket = bucket
        self._vertex_client = vertex_client
        self._gradio_client = gradio_client

    @property
    def provider(self) -> str:
        return self._settings.virtual_tryon_provider.strip().lower() or "idm-vton"

    @property
    def wardrobe_service(self) -> WardrobeService:
        if self._wardrobe_service is None:
            self._wardrobe_service = WardrobeService(bucket=self._bucket)
        return self._wardrobe_service

    @property
    def bucket(self) -> Any:
        if self._bucket is None:
            self._bucket = get_storage_bucket()
        return self._bucket

    @property
    def vertex_client(self) -> Any:
        if self._vertex_client is not None:
            return self._vertex_client
        self._vertex_client = genai.Client(
            vertexai=True,
            project=self._settings.google_cloud_project.strip(),
            location=self._settings.google_cloud_location.strip(),
        )
        return self._vertex_client

    def _get_gradio_client(self) -> Any:
        if self._gradio_client is not None:
            return self._gradio_client
        hf_token = self._settings.hf_token.strip() or None
        return GradioClient(self._settings.idm_vton_space.strip(), hf_token=hf_token)

    def get_status(self) -> VirtualTryOnStatusResponse:
        """Report whether the configured Virtual Try-On provider is ready."""
        if self.provider == "vertex-ai":
            requirements = [
                "Enable Vertex AI API (aiplatform.googleapis.com) in a billed Google Cloud project.",
                "Set GOOGLE_CLOUD_PROJECT=<your-gcp-project-id> in backend/.env.",
                "Set ENABLE_VIRTUAL_TRYON=true and VIRTUAL_TRYON_PROVIDER=vertex-ai.",
            ]
            if not self._settings.enable_virtual_tryon:
                return VirtualTryOnStatusResponse(
                    available=False,
                    model=self._settings.virtual_tryon_model,
                    provider="vertex-ai",
                    reason="Virtual Try-On is currently disabled (ENABLE_VIRTUAL_TRYON=false).",
                    setup_requirements=requirements,
                )
            if not self._settings.google_cloud_project.strip():
                return VirtualTryOnStatusResponse(
                    available=False,
                    model=self._settings.virtual_tryon_model,
                    provider="vertex-ai",
                    reason="GOOGLE_CLOUD_PROJECT is not configured for Vertex AI Virtual Try-On.",
                    setup_requirements=requirements,
                )
            return VirtualTryOnStatusResponse(
                available=True,
                model=self._settings.virtual_tryon_model,
                provider="vertex-ai",
                reason="Vertex AI Virtual Try-On is enabled and ready.",
                setup_requirements=requirements,
            )

        # Default: IDM-VTON via Hugging Face Space
        idm_requirements = [
            f"Uses Hugging Face Space '{self._settings.idm_vton_space}' via gradio_client.",
            "Optional: Set HF_TOKEN in backend/.env for higher ZeroGPU quota stability.",
        ]
        if not self._settings.enable_virtual_tryon:
            return VirtualTryOnStatusResponse(
                available=False,
                model=self._settings.idm_vton_space,
                provider="idm-vton",
                reason="Virtual Try-On is currently disabled (ENABLE_VIRTUAL_TRYON=false).",
                setup_requirements=idm_requirements,
            )

        return VirtualTryOnStatusResponse(
            available=True,
            model=self._settings.idm_vton_space,
            provider="idm-vton",
            reason=f"IDM-VTON ({self._settings.idm_vton_space}) is enabled and ready.",
            setup_requirements=idm_requirements,
        )

    def _run_idm_vton(
        self,
        person: ValidatedImage,
        garment: ValidatedImage,
        garment_description: str,
        auto_crop: bool = False,
        denoise_steps: int = 30,
    ) -> bytes:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            person_path = tmp / f"person.{person.extension}"
            garment_path = tmp / f"garment.{garment.extension}"
            person_path.write_bytes(person.data)
            garment_path.write_bytes(garment.data)

            try:
                client = self._get_gradio_client()
                result = client.predict(
                    dict={
                        "background": handle_file(str(person_path)),
                        "layers": [],
                        "composite": None,
                    },
                    garm_img=handle_file(str(garment_path)),
                    garment_des=garment_description,
                    is_checked=True,
                    is_checked_crop=auto_crop,
                    denoise_steps=denoise_steps,
                    seed=42,
                    api_name="/tryon",
                )
            except StyleMateError:
                raise
            except Exception as exc:
                msg = str(exc)
                logger.warning("IDM-VTON prediction failed: %s", msg)
                if "quota" in msg.lower() or "zerogpu" in msg.lower() or "429" in msg:
                    raise StyleMateError(
                        "IDM-VTON free ZeroGPU quota is temporarily busy. Try again shortly or add HF_TOKEN in backend/.env.",
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        error_code="IDM_VTON_QUOTA_EXCEEDED",
                    ) from exc
                raise StyleMateError(
                    f"IDM-VTON failed to generate preview: {msg}",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    error_code="IDM_VTON_FAILED",
                ) from exc

            output_file = result[0] if isinstance(result, (list, tuple)) and result else result
            if isinstance(output_file, dict):
                output_file = output_file.get("path") or output_file.get("url")
            if not output_file or not Path(str(output_file)).is_file():
                raise StyleMateError(
                    "IDM-VTON did not return a valid generated image file.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    error_code="VIRTUAL_TRYON_EMPTY_OUTPUT",
                )
            return Path(str(output_file)).read_bytes()

    def _run_vertex_tryon(
        self,
        person: ValidatedImage,
        garment: ValidatedImage,
    ) -> bytes:
        try:
            response = self.vertex_client.models.recontext_image(
                model=self._settings.virtual_tryon_model,
                source=types.RecontextImageSource(
                    person_image=types.Image(
                        image_bytes=person.data,
                        mime_type=person.mime_type,
                    ),
                    product_images=[
                        types.ProductImage(
                            product_image=types.Image(
                                image_bytes=garment.data,
                                mime_type=garment.mime_type,
                            )
                        )
                    ],
                ),
                config=types.RecontextImageConfig(
                    number_of_images=1,
                    person_generation="allow_adult",
                    output_mime_type="image/png",
                ),
            )
        except StyleMateError:
            raise
        except genai_errors.APIError as exc:
            logger.warning("Vertex AI Virtual Try-On error: %s", exc)
            raise StyleMateError(
                "Vertex AI Virtual Try-On returned an error while generating the preview.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="VIRTUAL_TRYON_API_ERROR",
            ) from exc
        except Exception as exc:
            logger.exception("Unexpected error in Vertex AI Virtual Try-On: %s", exc)
            raise StyleMateError(
                "Failed to generate Virtual Try-On preview.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="VIRTUAL_TRYON_FAILED",
            ) from exc

        generated = getattr(response, "generated_images", None) or []
        if not generated or not getattr(generated[0], "image", None) or not generated[0].image.image_bytes:
            raise StyleMateError(
                "Virtual Try-On service returned no output image.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="VIRTUAL_TRYON_EMPTY_OUTPUT",
            )
        return generated[0].image.image_bytes

    def _save_preview_and_sign(self, uid: str, job_id: str, output_bytes: bytes) -> str:
        validated_out = validate_clothing_image(output_bytes)
        output_path = f"tryon/{uid}/{job_id}.{validated_out.extension}"

        if self.wardrobe_service._is_firebase_storage_available():
            out_blob = self.bucket.blob(output_path)
            out_blob.upload_from_string(validated_out.data, content_type=validated_out.mime_type)
            return out_blob.generate_signed_url(
                version="v4",
                expiration=SIGNED_URL_TTL,
                method="GET",
            )

        save_local_media(output_path, validated_out.data)
        return create_local_signed_url(output_path, ttl_seconds=int(SIGNED_URL_TTL.total_seconds()))

    def generate_preview(
        self,
        uid: str,
        person_image_bytes: bytes,
        wardrobe_item_id: str,
        garment_description: Optional[str] = None,
        auto_crop: bool = False,
    ) -> VirtualTryOnResponse:
        """Generate a realistic virtual try-on preview pairing user photo and wardrobe garment."""
        status_info = self.get_status()
        if not status_info.available:
            raise StyleMateError(
                status_info.reason,
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                error_code="VIRTUAL_TRYON_UNAVAILABLE",
            )

        validated_person = validate_clothing_image(person_image_bytes)
        wardrobe_item = self.wardrobe_service.get_item(uid, wardrobe_item_id)
        garment_bytes = self.wardrobe_service.get_item_image_bytes(uid, wardrobe_item_id)
        validated_garment = validate_clothing_image(garment_bytes)

        effective_desc = (garment_description or "").strip() or (
            f"{wardrobe_item.main_color} {wardrobe_item.clothing_type} ({wardrobe_item.style})"
        )

        if self.provider == "vertex-ai":
            output_bytes = self._run_vertex_tryon(validated_person, validated_garment)
        else:
            output_bytes = self._run_idm_vton(
                person=validated_person,
                garment=validated_garment,
                garment_description=effective_desc,
                auto_crop=auto_crop,
            )

        job_id = f"tryon_{uuid.uuid4().hex[:12]}"
        signed_url = self._save_preview_and_sign(uid, job_id, output_bytes)

        return VirtualTryOnResponse(
            job_id=job_id,
            wardrobe_item_id=wardrobe_item.id,
            wardrobe_item_name=wardrobe_item.clothing_type,
            model=status_info.model,
            preview_image_url=signed_url,
            created_at=_utc_now_iso(),
        )
