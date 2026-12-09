"""Google Gemini API service using the official google-genai SDK."""

from io import BytesIO
import json
import logging
from typing import Any, Optional

from fastapi import status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from PIL import Image

from app.config import Settings, get_settings
from app.core.exceptions import StyleMateError
from app.schemas.advisor import GeminiAdvisorStructuredResponse
from app.schemas.recommendation import (
    GeminiOutfitGenerationResult,
    OutfitRecommendationRequest,
)
from app.schemas.shopping import GeminiShoppingAnalysisResult
from app.schemas.vision import ClothingAnalysisResult, ClothingAnalyzeResponse
from app.utils.image_validation import validate_clothing_image

logger = logging.getLogger(__name__)

_CLOTHING_VISION_PROMPT = """
You are an expert fashion merchandiser and personal stylist.
Analyze the clothing item shown in this image and extract accurate structured attributes.
Rules:
- Choose the single most appropriate `category` (topwear, bottomwear, footwear, outerwear, one_piece, accessory).
- Use `one_piece` for full outfits/sets shown together (such as a two-piece suit, dress, jumpsuit, or kurta set). Use `outerwear` only for standalone jackets, blazers, coats, or cardigans. Use `topwear` for shirts, t-shirts, polos, sweaters, and tops.
- Be specific in `clothing_type` (e.g., "Button-Down Linen Shirt", "Straight-Leg Blue Jeans", "Leather Loafers").
- Name colors clearly (e.g., "Charcoal Grey", "Cream", "Olive Green").
- Select realistic `occasions` and `seasons` based on the garment's formality and fabric appearance.
- Keep `notes` to one helpful, concise sentence describing visible fabric/silhouette details.
""".strip()

_OUTFIT_RECOMMENDATION_PROMPT = """
You are StyleMate AI, a senior personal fashion stylist.
Create up to {num_outfits} complete outfit combinations strictly from the user's real wardrobe catalog below.

CRITICAL RULES:
1. You MUST ONLY reference exact `id` values present in `wardrobe_catalog`. NEVER invent IDs or items not in the catalog.
2. Do not reuse the exact same topwear+bottomwear+footwear combination across multiple outfits in the same response.
3. Prefer complete combinations: either (topwear_id + bottomwear_id) OR one_piece_id, plus footwear_id and optional outerwear_id / accessory_ids when suitable items exist in the catalog. If a slot has no item in the catalog, set it to null (or [] for accessories).
4. Respect the requested occasion, preferred style, dress code, weather conditions, and user preferences (including colors to avoid).
5. If `selected_item_ids` is non-empty, incorporate at least one of those items in the outfits when possible.

Context JSON:
{context_json}
""".strip()

_FASHION_ADVISOR_PROMPT = """
You are StyleMate AI, a personal fashion stylist conversing with the user about their actual wardrobe.

CRITICAL RULES:
1. Base your styling advice on the user's `wardrobe_catalog`, `user_preferences`, and optional `weather`.
2. ONLY include exact `id` values from `wardrobe_catalog` in `referenced_item_ids`. NEVER invent wardrobe items or IDs.
3. If the user asks about a garment or category they do not currently own in `wardrobe_catalog`, state that clearly and suggest how to work with what they have (or note what would complement their closet).
4. Keep `reply` clear, practical, and well-structured. Provide 2-3 concise `follow_up_prompts`.

Conversation & Wardrobe Context JSON:
{context_json}
""".strip()

_SMART_SHOPPING_PROMPT = """
You are StyleMate AI's sustainable wardrobe analyst and smart shopping assistant.

Analyze the user's current wardrobe inventory and identify up to 4 genuinely useful, versatile missing pieces that unlock multiple new outfits with clothes they ALREADY own.

CRITICAL RULES:
1. Emphasize sustainability: always include 2-3 practical `reuse_before_buying_tips` using their existing garments first.
2. Only suggest missing items that address clear category, occasion, or versatility gaps (e.g., versatile footwear or layering pieces).
3. Respect `shopping_budget`, `preferred_brands`, `preferred_categories`, and `user_preferences` (including `avoid_colors`).
4. Never encourage wasteful or duplicate purchases.

Wardrobe & Shopping Context JSON:
{context_json}
""".strip()


class GeminiService:
    """Wrapper around the official google-genai Client for vision and styling tasks."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Any | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._client = client

    @property
    def client(self) -> Any:
        if self._client is not None:
            return self._client

        api_key = self._settings.gemini_api_key.strip()
        if not api_key:
            raise StyleMateError(
                "Gemini API key is not configured on the server.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                error_code="GEMINI_NOT_CONFIGURED",
            )
        self._client = genai.Client(api_key=api_key)
        return self._client

    def _generate_structured(
        self,
        contents: Any,
        schema_cls: type[Any],
        temperature: float,
        error_code_prefix: str,
    ) -> Any:
        try:
            response = self.client.models.generate_content(
                model=self._settings.gemini_model,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema_cls,
                    temperature=temperature,
                ),
            )
        except StyleMateError:
            raise
        except genai_errors.APIError as exc:
            logger.warning("Gemini API error (%s): %s", error_code_prefix, exc)
            raise StyleMateError(
                "Gemini AI service returned an error. Please try again.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="GEMINI_API_ERROR",
            ) from exc
        except Exception as exc:
            logger.exception("Unexpected Gemini error (%s): %s", error_code_prefix, exc)
            raise StyleMateError(
                "Failed to communicate with Gemini AI service.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code=f"{error_code_prefix}_FAILED",
            ) from exc

        parsed = getattr(response, "parsed", None)
        if parsed is not None:
            return parsed

        raw_text = (getattr(response, "text", None) or "").strip()
        if not raw_text:
            raise StyleMateError(
                "Gemini AI returned an empty response.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="GEMINI_EMPTY_RESPONSE",
            )
        try:
            return schema_cls.model_validate_json(raw_text)
        except Exception as exc:
            logger.warning("Failed to parse Gemini JSON (%s): %s", error_code_prefix, exc)
            raise StyleMateError(
                "Could not parse structured output from Gemini AI.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                error_code="GEMINI_INVALID_OUTPUT",
            ) from exc

    def analyze_clothing_image(self, image_bytes: bytes) -> ClothingAnalyzeResponse:
        """Validate a clothing photo and extract structured garment attributes via Gemini Vision."""
        validated = validate_clothing_image(image_bytes)

        with Image.open(BytesIO(validated.data)) as pil_image:
            rgb_image = pil_image.convert("RGB")
            parsed: ClothingAnalysisResult = self._generate_structured(
                contents=[rgb_image, _CLOTHING_VISION_PROMPT],
                schema_cls=ClothingAnalysisResult,
                temperature=0.2,
                error_code_prefix="GEMINI_VISION",
            )

        return ClothingAnalyzeResponse(
            analysis=parsed,
            model=self._settings.gemini_model,
            image_width=validated.width,
            image_height=validated.height,
        )

    def generate_outfits(
        self,
        wardrobe_catalog: list[dict[str, Any]],
        user_preferences: dict[str, Any],
        request: OutfitRecommendationRequest,
        corrective_feedback: Optional[list[str]] = None,
    ) -> GeminiOutfitGenerationResult:
        """Generate structured outfit recommendations using only real wardrobe IDs."""
        context = {
            "occasion": request.occasion.value,
            "preferred_style": request.preferred_style,
            "dress_code": request.dress_code,
            "weather": request.weather.model_dump() if request.weather else None,
            "budget": request.budget,
            "selected_item_ids": request.selected_item_ids,
            "user_preferences": user_preferences,
            "wardrobe_catalog": wardrobe_catalog,
        }
        if corrective_feedback:
            context["previous_verification_errors_to_fix"] = corrective_feedback
        prompt = _OUTFIT_RECOMMENDATION_PROMPT.format(
            num_outfits=request.num_outfits,
            context_json=json.dumps(context, ensure_ascii=False),
        )
        return self._generate_structured(
            contents=prompt,
            schema_cls=GeminiOutfitGenerationResult,
            temperature=0.4,
            error_code_prefix="GEMINI_OUTFIT",
        )

    def chat_fashion_advisor(
        self,
        message: str,
        history: list[dict[str, str]],
        wardrobe_catalog: list[dict[str, Any]],
        user_preferences: dict[str, Any],
        weather_context: Optional[dict[str, Any]] = None,
    ) -> GeminiAdvisorStructuredResponse:
        """Generate a wardrobe-grounded conversational response from the AI Fashion Advisor."""
        context = {
            "latest_user_message": message,
            "recent_history": history[-10:],
            "user_preferences": user_preferences,
            "weather": weather_context,
            "wardrobe_catalog": wardrobe_catalog,
        }
        prompt = _FASHION_ADVISOR_PROMPT.format(
            context_json=json.dumps(context, ensure_ascii=False)
        )
        return self._generate_structured(
            contents=prompt,
            schema_cls=GeminiAdvisorStructuredResponse,
            temperature=0.5,
            error_code_prefix="GEMINI_ADVISOR",
        )

    def analyze_shopping_gaps(
        self,
        wardrobe_catalog: list[dict[str, Any]],
        category_counts: dict[str, int],
        user_preferences: dict[str, Any],
        shopping_budget: Optional[float] = None,
        preferred_brands: Optional[list[str]] = None,
        preferred_categories: Optional[list[str]] = None,
    ) -> GeminiShoppingAnalysisResult:
        """Analyze wardrobe gaps and generate sustainable, budget-aware shopping suggestions."""
        context = {
            "wardrobe_count": len(wardrobe_catalog),
            "category_counts": category_counts,
            "shopping_budget": shopping_budget,
            "preferred_brands": preferred_brands or [],
            "preferred_categories": preferred_categories or [],
            "user_preferences": user_preferences,
            "wardrobe_catalog": wardrobe_catalog,
        }
        prompt = _SMART_SHOPPING_PROMPT.format(
            context_json=json.dumps(context, ensure_ascii=False)
        )
        return self._generate_structured(
            contents=prompt,
            schema_cls=GeminiShoppingAnalysisResult,
            temperature=0.4,
            error_code_prefix="GEMINI_SHOPPING",
        )
