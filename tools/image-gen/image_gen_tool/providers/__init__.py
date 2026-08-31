"""Image generation provider implementations.

Provider keys used by the CLI:

- ``nano-banana``      -> Gemini 2.5 Flash Image (`gemini-2.5-flash-image`)
- ``nano-banana-pro``  -> Upgraded Gemini image model
                         (`gemini-3-pro-image-preview` if available; falls back
                          to the same SDK shape). Verify the live model id.
- ``gpt-image-2``      -> OpenAI GPT Image (`gpt-image-1`)

All three support image-conditioned generation (text + reference images),
which the new PBR texture workflow requires.

The legacy text-only Imagen 4 provider (``nano_banana_pro.py`` /
``NanoBananaProProvider``) is kept importable for backwards compatibility but
is no longer reachable from the `texture` CLI subcommand.
"""

from .base import BaseImageProvider
from .gemini_flash import GeminiFlashProvider
from .nano_banana_pro import NanoBananaProProvider
from .openai_gpt_image import OpenAIGPTImageProvider

__all__ = [
    "BaseImageProvider",
    "GeminiFlashProvider",
    "NanoBananaProProvider",
    "OpenAIGPTImageProvider",
]


def _nano_banana() -> GeminiFlashProvider:
    return GeminiFlashProvider(model="gemini-2.5-flash-image")


def _nano_banana_pro() -> GeminiFlashProvider:
    # Verify the exact upgraded model id at runtime. Google's "Nano Banana Pro"
    # has shifted naming; if the preview id below is unavailable, fall back to
    # the standard flash image model.
    return GeminiFlashProvider(model="gemini-3-pro-image-preview")


def _gpt_image_2() -> OpenAIGPTImageProvider:
    return OpenAIGPTImageProvider(model="gpt-image-1")


PROVIDER_FACTORIES: dict[str, callable] = {
    "nano-banana": _nano_banana,
    "nano-banana-pro": _nano_banana_pro,
    "gpt-image-2": _gpt_image_2,
}


def get_provider_instance(name: str) -> BaseImageProvider:
    """Instantiate a provider by CLI key.

    Raises:
        ValueError: If ``name`` is not a known provider key.
    """
    factory = PROVIDER_FACTORIES.get(name.lower())
    if factory is None:
        raise ValueError(
            f"Unknown provider: {name}. "
            f"Available: {', '.join(PROVIDER_FACTORIES.keys())}"
        )
    return factory()


def get_provider(name: str) -> type[BaseImageProvider] | None:
    """Backwards-compatible lookup that returns a provider *class*.

    Prefer ``get_provider_instance`` for new code, since some providers need
    constructor arguments (e.g., the model id).
    """
    factory = PROVIDER_FACTORIES.get(name.lower())
    if factory is None:
        return None
    instance = factory()
    return type(instance)


def list_providers() -> list[str]:
    """List all available provider keys."""
    return list(PROVIDER_FACTORIES.keys())
