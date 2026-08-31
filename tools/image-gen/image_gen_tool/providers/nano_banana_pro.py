"""Nano Banana Pro image generation provider using Google Imagen 3."""

import sys
from pathlib import Path

import aiofiles
from google import genai
from google.genai import types

from ..core import GameContext, get_api_key

from .base import BaseImageProvider


class NanoBananaProProvider(BaseImageProvider):
    """Provider for Nano Banana Pro image generation using Google Imagen 3."""

    name = "Nano Banana Pro"

    def __init__(self):
        """Initialize the Nano Banana Pro provider."""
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

    async def generate(
        self,
        prompt: str,
        size: str,
        output_path: Path,
        context: GameContext | None = None,
    ) -> None:
        """
        Generate an image using Nano Banana Pro (Imagen 3) and save to file.

        Args:
            prompt: The image generation prompt
            size: Image dimensions (e.g., "1024x1024")
            output_path: Path to save the generated image
            context: Optional game context for additional parameters

        Raises:
            RuntimeError: If generation fails
        """
        client = self._get_client()

        # Parse size to aspect ratio
        aspect_ratio = self._size_to_aspect_ratio(size)

        try:
            response = await client.aio.models.generate_images(
                model="imagen-4.0-generate-001",
                prompt=prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio=aspect_ratio,
                    safety_filter_level="BLOCK_LOW_AND_ABOVE",
                ),
            )

            if not response.generated_images:
                raise RuntimeError("No image generated in response")

            image = response.generated_images[0]

            # Save image to file
            async with aiofiles.open(output_path, "wb") as f:
                await f.write(image.image.image_bytes)

        except Exception as e:
            raise RuntimeError(f"Nano Banana Pro generation failed: {e}") from e

    def _size_to_aspect_ratio(self, size: str) -> str:
        """Convert size string to Imagen aspect ratio."""
        # Imagen 3 supports: 1:1, 3:4, 4:3, 9:16, 16:9
        size_to_ratio = {
            "1024x1024": "1:1",
            "1536x1024": "3:2",
            "1024x1536": "2:3",
            "1792x1024": "16:9",
            "1024x1792": "9:16",
            "768x1024": "3:4",
            "1024x768": "4:3",
        }
        return size_to_ratio.get(size, "1:1")
