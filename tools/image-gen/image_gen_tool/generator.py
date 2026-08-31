"""Main image generation functionality."""

import re
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel

from .core import GameContext

from .prompt_enhancer import enhance_prompt

if TYPE_CHECKING:
    from .providers.base import BaseImageProvider


class GenerateResult(BaseModel):
    """Result of an image generation operation."""

    file_path: str
    original_prompt: str
    enhanced_prompt: str
    provider: str
    size: str
    cost: float | None = None
    ref_images: list[str] = []


class CharacterResult(BaseModel):
    """Result of character image generation."""

    file_path: str
    original_description: str
    final_prompt: str
    model: str
    size: str


class SheetResult(BaseModel):
    """Result of sprite sheet generation."""

    file_path: str
    character_path: str
    animation: str
    final_prompt: str
    frames: int
    model: str
    size: str


# Estimated costs per image (USD). Best-effort; verify against current pricing.
# Image-conditioned providers don't have neat per-size tables, so we use a
# single representative figure per provider/size where known.
PROVIDER_COSTS: dict[str, dict[str, float]] = {
    "nano-banana": {
        "1024x1024": 0.04,
        "1024x768": 0.04,
        "768x1024": 0.04,
        "1792x1024": 0.08,
        "1024x1792": 0.08,
        "1536x1024": 0.06,
        "1024x1536": 0.06,
    },
    "nano-banana-pro": {
        "1024x1024": 0.06,
        "1024x768": 0.06,
        "768x1024": 0.06,
        "1792x1024": 0.10,
        "1024x1792": 0.10,
        "1536x1024": 0.08,
        "1024x1536": 0.08,
    },
    "gpt-image-2": {
        "1024x1024": 0.04,
        "1024x1536": 0.06,
        "1536x1024": 0.06,
    },
}


def _get_provider(provider_name: str) -> "BaseImageProvider":
    """Get provider instance by CLI key."""
    from .providers import get_provider_instance

    return get_provider_instance(provider_name)


def _generate_filename(prompt: str, provider: str) -> str:
    """Generate a timestamped filename for the image."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_prompt = "".join(c if c.isalnum() else "_" for c in prompt[:30]).strip("_")
    return f"{timestamp}_{provider}_{safe_prompt}.png"


async def generate(
    prompt: str,
    ref_images: list[Path] | None = None,
    context: GameContext | None = None,
    provider: str = "nano-banana-pro",
    size: str = "1024x1024",
    enhance: bool = True,
    output_dir: str = "./generated/",
) -> GenerateResult:
    """Generate an image from a text prompt and optional reference images.

    Args:
        prompt: The image generation prompt.
        ref_images: Ordered list of reference image paths. If provided, the
            provider's ``edit_multi`` path is used (text + images). If empty
            or None, the provider's plain ``generate`` (text-to-image) is
            used.
        context: Optional game context for art-style enhancement.
        provider: Provider key (see ``providers.PROVIDER_FACTORIES``).
        size: Image dimensions string (e.g., "1024x1024").
        enhance: Whether to apply art-style enhancement to the prompt.
        output_dir: Directory to write the output to.

    Returns:
        A ``GenerateResult`` describing the generated file.

    Raises:
        ValueError: If a ref image path doesn't exist, or the chosen provider
            doesn't support image conditioning when refs are supplied.
        RuntimeError: If the provider call fails.
    """
    provider_lower = provider.lower()

    enhanced_prompt = prompt
    if enhance and context:
        enhanced_prompt = enhance_prompt(prompt, context)

    refs = list(ref_images or [])
    for p in refs:
        if not p.exists():
            raise ValueError(f"Reference image not found: {p}")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    filename = _generate_filename(prompt, provider_lower)
    file_path = output_path / filename

    provider_instance = _get_provider(provider_lower)

    try:
        if refs:
            if not hasattr(provider_instance, "edit_multi"):
                raise ValueError(
                    f"Provider '{provider}' does not support reference images"
                )
            await provider_instance.edit_multi(
                prompt=enhanced_prompt,
                reference_image_paths=refs,
                size=size,
                output_path=file_path,
            )
        else:
            await provider_instance.generate(
                prompt=enhanced_prompt,
                size=size,
                output_path=file_path,
                context=context,
            )
    except ValueError:
        raise
    except Exception as e:
        print(f"Generation failed: {e}", file=sys.stderr)
        raise RuntimeError(f"Image generation failed: {e}") from e

    cost = PROVIDER_COSTS.get(provider_lower, {}).get(size)

    return GenerateResult(
        file_path=str(file_path.resolve()),
        original_prompt=prompt,
        enhanced_prompt=enhanced_prompt,
        provider=provider_lower,
        size=size,
        cost=cost,
        ref_images=[str(p) for p in refs],
    )


# ---------------------------------------------------------------------------
# Character generation
# ---------------------------------------------------------------------------

def _parse_frame_count(animation: str, explicit_frames: int | None) -> int:
    """Extract frame count from animation description or use explicit value.

    Parses patterns like "6 frames", "8-frame", etc.
    Falls back to 6 if nothing found and no explicit value given.
    """
    if explicit_frames is not None:
        return explicit_frames

    match = re.search(r"(\d+)\s*[-\s]?frames?", animation, re.IGNORECASE)
    if match:
        return int(match.group(1))

    return 6  # sensible default


async def generate_character(
    description: str,
    context: GameContext | None = None,
    size: str = "1024x1024",
    output_dir: str = "./generated/",
    model: str = "gemini-2.5-flash-image",
    enhance: bool = True,
) -> CharacterResult:
    """Generate a character image with transparent background.

    Args:
        description: Character visual description
        context: Optional game context for style enhancement
        size: Image dimensions (default: "1024x1024")
        output_dir: Directory to save generated images
        model: Gemini model to use
        enhance: Whether to enhance prompt with art style

    Returns:
        CharacterResult with file path and metadata

    Raises:
        RuntimeError: If generation fails
    """
    from .prompt_builder import build_character_prompt
    from .providers.gemini_flash import GeminiFlashProvider

    provider = GeminiFlashProvider(model=model)

    final_prompt = build_character_prompt(
        description, context if enhance else None
    )

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    filename = _generate_filename(description, "char")
    file_path = output_path / filename

    try:
        await provider.generate(
            prompt=final_prompt,
            size=size,
            output_path=file_path,
        )
    except Exception as e:
        print(f"Character generation failed: {e}", file=sys.stderr)
        raise RuntimeError(f"Character generation failed: {e}") from e

    return CharacterResult(
        file_path=str(file_path.resolve()),
        original_description=description,
        final_prompt=final_prompt,
        model=model,
        size=size,
    )


# ---------------------------------------------------------------------------
# Sprite sheet generation
# ---------------------------------------------------------------------------

async def generate_sheet(
    animation: str,
    character_path: str,
    frames: int | None = None,
    context: GameContext | None = None,
    size: str = "1792x1024",
    output_dir: str = "./generated/",
    model: str = "gemini-2.5-flash-image",
    include_props: list[str] | None = None,
) -> SheetResult:
    """Generate a sprite sheet from a character image + animation description.

    Args:
        animation: Animation description (e.g. "idle animation 6 frames")
        character_path: Path to the character image from step 1
        frames: Explicit frame count (auto-parsed from animation if None)
        context: Optional game context for style
        size: Sheet dimensions (default: "1792x1024" for 16:9)
        output_dir: Directory to save generated images
        model: Gemini model to use
        include_props: Optional list of props to include (default: body only)

    Returns:
        SheetResult with file path and metadata

    Raises:
        ValueError: If character image not found
        RuntimeError: If generation fails
    """
    from .prompt_builder import build_sheet_prompt
    from .providers.gemini_flash import GeminiFlashProvider

    char_path = Path(character_path)
    if not char_path.exists():
        raise ValueError(f"Character image not found: {character_path}")

    provider = GeminiFlashProvider(model=model)

    frame_count = _parse_frame_count(animation, frames)
    final_prompt = build_sheet_prompt(animation, frame_count, context, include_props)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    filename = _generate_filename(animation, "sheet")
    file_path = output_path / filename

    try:
        await provider.edit(
            prompt=final_prompt,
            reference_image_path=char_path,
            size=size,
            output_path=file_path,
        )
    except Exception as e:
        print(f"Sheet generation failed: {e}", file=sys.stderr)
        raise RuntimeError(f"Sheet generation failed: {e}") from e

    return SheetResult(
        file_path=str(file_path.resolve()),
        character_path=str(char_path.resolve()),
        animation=animation,
        final_prompt=final_prompt,
        frames=frame_count,
        model=model,
        size=size,
    )
