"""Vendored context/config core (extracted from gamescout-core) so image-gen-tool is standalone.

Provides the game-context types, the .gamescout.yaml context loader, and API-key
resolution (env var first, then ~/.gamescout/config.yaml > api_keys.<service>).
"""

from .config import get_api_key, get_config_dir, list_configured_services, remove_api_key, set_api_key
from .context import find_context_file, load_context, validate_context
from .types import (
    ArtStyle,
    AudioStyle,
    GameConfig,
    GameContext,
    Licensing,
    TechnicalRequirements,
)

__all__ = [
    "ArtStyle",
    "AudioStyle",
    "GameConfig",
    "GameContext",
    "Licensing",
    "TechnicalRequirements",
    "find_context_file",
    "load_context",
    "validate_context",
    "get_api_key",
    "set_api_key",
    "remove_api_key",
    "list_configured_services",
    "get_config_dir",
]
