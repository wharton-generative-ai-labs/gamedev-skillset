"""GameScout Core - Game asset discovery and evaluation library."""

from .config import get_api_key, get_cache_dir, get_config_dir, list_configured_services, remove_api_key, set_api_key
from .context import find_context_file, load_context, validate_context
from .evaluator import evaluate_asset, evaluate_batch, quick_evaluate
from .http_client import AsyncHttpClient
from .types import (
    ArtStyle,
    AudioStyle,
    GameConfig,
    GameContext,
    Licensing,
    SearchResponse,
    SearchResult,
    TechnicalRequirements,
)

__version__ = "1.0.0"

__all__ = [
    # Types
    "ArtStyle",
    "AudioStyle",
    "GameConfig",
    "GameContext",
    "Licensing",
    "SearchResponse",
    "SearchResult",
    "TechnicalRequirements",
    # Context loading
    "find_context_file",
    "load_context",
    "validate_context",
    # Evaluation
    "evaluate_asset",
    "evaluate_batch",
    "quick_evaluate",
    # Configuration
    "get_api_key",
    "set_api_key",
    "remove_api_key",
    "list_configured_services",
    "get_cache_dir",
    "get_config_dir",
    # HTTP Client
    "AsyncHttpClient",
]
