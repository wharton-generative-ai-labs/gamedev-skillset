"""OpenAI GPT Image provider.

Uses OpenAI's `images.edit` endpoint which accepts a list of input images plus
a text prompt. Suitable for image-conditioned texture generation.

Default model id is `gpt-image-1` (the latest GPT Image as of plan time).
The CLI surfaces this provider under the key `gpt-image-2`.
"""

import asyncio
import base64
from pathlib import Path

from ..core import GameContext, get_api_key

from .base import BaseImageProvider

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - dependency check happens at call time
    OpenAI = None  # type: ignore[assignment]


class OpenAIGPTImageProvider(BaseImageProvider):
    """Provider using OpenAI's GPT Image model (`gpt-image-1` / 'GPT Image 2')."""

    name = "GPT Image 2"

    def __init__(self, model: str = "gpt-image-1"):
        self.model = model
        self.api_key = get_api_key("openai")
        self._client = None

    def _get_client(self):
        if OpenAI is None:
            raise RuntimeError(
                "openai package not installed. Install with: pip install openai"
            )
        if self._client is None:
            if not self.api_key:
                raise RuntimeError(
                    "OpenAI API key not found. "
                    "Set OPENAI_API_KEY environment variable or use "
                    "'api_keys.openai in ~/.gamescout/config.yaml'"
                )
            self._client = OpenAI(api_key=self.api_key)
        return self._client

    @staticmethod
    def _normalize_size(size: str) -> str:
        """Map our WxH size strings to GPT Image accepted sizes.

        GPT Image (`gpt-image-1`) currently accepts: 1024x1024, 1024x1536,
        1536x1024, plus 'auto'. Map anything else to the closest supported.
        """
        supported = {"1024x1024", "1024x1536", "1536x1024"}
        if size in supported:
            return size

        try:
            w, h = (int(x) for x in size.lower().split("x"))
        except (ValueError, AttributeError):
            return "1024x1024"

        if w > h:
            return "1536x1024"
        if h > w:
            return "1024x1536"
        return "1024x1024"

    async def generate(
        self,
        prompt: str,
        size: str,
        output_path: Path,
        context: GameContext | None = None,
    ) -> None:
        """Text-to-image via OpenAI `images.generate`."""
        client = self._get_client()
        normalized = self._normalize_size(size)

        def _call():
            return client.images.generate(
                model=self.model,
                prompt=prompt,
                size=normalized,
                n=1,
            )

        try:
            response = await asyncio.to_thread(_call)
            self._save_image_from_response(response, output_path)
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"GPT Image generation failed: {e}") from e

    async def edit_multi(
        self,
        prompt: str,
        reference_image_paths: list[Path],
        size: str,
        output_path: Path,
    ) -> None:
        """Image-conditioned generation via OpenAI `images.edit`.

        Args:
            prompt: The image generation prompt (already built / enhanced)
            reference_image_paths: Ordered list of reference image paths. For
                PBR texture flows, pass multi-view renders first and the UV
                layout image last.
            size: Image dimensions (will be normalized to a supported size).
            output_path: Path to save the generated image.

        Raises:
            RuntimeError: If generation fails.
        """
        if not reference_image_paths:
            raise ValueError("edit_multi requires at least one reference image")

        client = self._get_client()
        normalized = self._normalize_size(size)

        # OpenAI SDK accepts a list of file handles for `image` on `images.edit`.
        file_handles = [open(p, "rb") for p in reference_image_paths]

        def _call():
            return client.images.edit(
                model=self.model,
                image=file_handles,
                prompt=prompt,
                size=normalized,
                n=1,
            )

        try:
            response = await asyncio.to_thread(_call)
            self._save_image_from_response(response, output_path)
        except RuntimeError:
            raise
        except Exception as e:
            raise RuntimeError(f"GPT Image edit failed: {e}") from e
        finally:
            for fh in file_handles:
                try:
                    fh.close()
                except Exception:
                    pass

    @staticmethod
    def _save_image_from_response(response, output_path: Path) -> None:
        """Extract a base64-encoded image from an OpenAI images response."""
        data = getattr(response, "data", None)
        if not data:
            raise RuntimeError("No image data in OpenAI response")

        first = data[0]
        b64 = getattr(first, "b64_json", None)
        if not b64:
            raise RuntimeError(
                "OpenAI response missing b64_json — model may have returned a URL "
                "(unsupported for gpt-image-1)"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(base64.b64decode(b64))
