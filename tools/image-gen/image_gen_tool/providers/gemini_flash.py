"""Gemini Flash Image provider for character and sprite sheet generation.

Uses Google Gemini's generateContent API which supports both text-to-image
and image-to-image generation (unlike Imagen which only supports text-to-image).
"""

from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

from ..core import GameContext, get_api_key

from .base import BaseImageProvider


class GeminiFlashProvider(BaseImageProvider):
    """Provider using Gemini 2.5 Flash Image for character/sprite generation."""

    name = "Gemini Flash Image"

    def __init__(self, model: str = "gemini-2.5-flash-image"):
        """Initialize the Gemini Flash provider.

        Args:
            model: Gemini model name. Defaults to gemini-2.5-flash-image.
        """
        self.model = model
        self.api_key = get_api_key("gemini")
        self._client: genai.Client | None = None

    def _get_client(self) -> genai.Client:
        """Get or create the Google GenAI client."""
        if self._client is None:
            if not self.api_key:
                raise RuntimeError(
                    "Gemini API key not found. "
                    "Set GEMINI_API_KEY environment variable or use "
                    "'api_keys.gemini in ~/.gamescout/config.yaml'"
                )
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def _size_to_aspect_ratio(self, size: str) -> str:
        """Convert WxH size string to Gemini aspect ratio."""
        size_to_ratio = {
            "1024x1024": "1:1",
            "1024x768": "4:3",
            "768x1024": "3:4",
            "1792x1024": "16:9",
            "1024x1792": "9:16",
            "1536x1024": "3:2",
            "1024x1536": "2:3",
        }
        return size_to_ratio.get(size, "1:1")

    async def generate(
        self,
        prompt: str,
        size: str,
        output_path: Path,
        context: GameContext | None = None,
    ) -> None:
        """Generate an image from text prompt only (text-to-image).

        Used for character generation step.

        Args:
            prompt: The image generation prompt (already enhanced)
            size: Image dimensions (e.g. "1024x1024")
            output_path: Path to save the generated image
            context: Optional game context (unused, prompt already built)

        Raises:
            RuntimeError: If generation fails
        """
        client = self._get_client()
        aspect_ratio = self._size_to_aspect_ratio(size)

        try:
            response = await client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(
                        aspect_ratio=aspect_ratio,
                    ),
                ),
            )

            self._save_image_from_response(response, output_path)

        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"Character generation failed: {e}") from e

    async def edit(
        self,
        prompt: str,
        reference_image_path: Path,
        size: str,
        output_path: Path,
    ) -> None:
        """Generate an image using a single reference image + text prompt.

        Thin wrapper around `edit_multi` kept for backwards compatibility with
        the sprite-sheet flow.
        """
        await self.edit_multi(
            prompt=prompt,
            reference_image_paths=[reference_image_path],
            size=size,
            output_path=output_path,
        )

    async def edit_multi(
        self,
        prompt: str,
        reference_image_paths: list[Path],
        size: str,
        output_path: Path,
    ) -> None:
        """Generate an image from a list of reference images + text prompt.

        Used for image-conditioned texture generation: callers pass multi-view
        renders followed by the UV-layout image (in that order). The model
        sees the prompt first, then each image in sequence.

        Args:
            prompt: The image generation prompt (already built / enhanced)
            reference_image_paths: Ordered list of reference image paths. For
                PBR texture flows, pass multi-view renders first and the UV
                layout image last so the model treats it as the authoritative
                canvas.
            size: Image dimensions (e.g. "1024x1024")
            output_path: Path to save the generated image

        Raises:
            RuntimeError: If generation fails
        """
        if not reference_image_paths:
            raise ValueError("edit_multi requires at least one reference image")

        client = self._get_client()
        aspect_ratio = self._size_to_aspect_ratio(size)

        ref_images = [Image.open(p) for p in reference_image_paths]

        try:
            response = await client.aio.models.generate_content(
                model=self.model,
                contents=[prompt, *ref_images],
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(
                        aspect_ratio=aspect_ratio,
                    ),
                ),
            )

            self._save_image_from_response(response, output_path)

        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"Image-conditioned generation failed: {e}") from e

    @staticmethod
    def _save_image_from_response(response, output_path: Path) -> None:
        """Extract and save image from Gemini response.

        Args:
            response: Gemini generateContent response
            output_path: Path to save the image

        Raises:
            RuntimeError: If no image found in response
        """
        for part in response.parts:
            if part.inline_data is not None:
                # part.as_image() returns a google.genai Image, not PIL.
                # Its save() only takes a path string (no format kwarg).
                genai_image = part.as_image()
                genai_image.save(str(output_path))
                return

        raise RuntimeError("No image found in Gemini response")
