# gamescout-core

Core library for GameScout - intelligent game asset discovery and evaluation.

## Features

- **Context-aware asset evaluation**: Load project context from `.gamescout.yaml` files
- **AI-powered scoring**: Evaluate assets against your game's art style and requirements using GPT-4o-mini
- **Flexible configuration**: Support for Unity, Unreal, Godot, and custom engines
- **Async HTTP client**: Built-in rate limiting, caching, and retry logic

## Installation

```bash
pip install gamescout-core
```

## Quick Start

### Define your game context

Create a `.gamescout.yaml` file in your project root:

```yaml
version: "1.0"

game:
  name: "My Game"
  genre: ["rpg", "adventure"]
  engine: "Unity"
  engine_version: "2022.3"

art_style:
  visual_style: "stylized-3d"
  aesthetic_keywords: ["fantasy", "medieval"]
  avoid_styles: ["horror", "sci-fi"]

technical_requirements:
  max_poly_count: 10000
  preferred_3d_formats: ["FBX", "GLTF"]
  unity_render_pipeline: "URP"

licensing:
  allowed_licenses: ["CC0", "CC-BY"]
  require_commercial_use: true
```

### Load context and evaluate assets

```python
from gamescout_core import load_context, evaluate_asset, SearchResult

# Load your project context
context = load_context("./my-game-project")

# Create a search result (typically from a provider)
result = SearchResult(
    id="abc123",
    title="Medieval Sword",
    description="Low-poly medieval sword model",
    url="https://example.com/sword",
    source="Sketchfab",
    tags=["medieval", "weapon", "fantasy"],
    license="CC0",
    format="FBX"
)

# Evaluate the asset against your context
evaluated = await evaluate_asset(result, context)
print(f"Score: {evaluated.score}/100")
print(f"Reasoning: {evaluated.reasoning}")
```

## API Reference

### Types

- `GameContext` - Complete project context
- `GameConfig` - Game name, genre, engine
- `ArtStyle` - Visual style preferences
- `AudioStyle` - Audio/music preferences
- `TechnicalRequirements` - Format, poly count, etc.
- `Licensing` - License requirements
- `SearchResult` - Single asset result
- `SearchResponse` - Collection of results with recommendation

### Functions

- `load_context(project_path)` - Load `.gamescout.yaml` from project
- `evaluate_asset(result, context)` - AI evaluation of asset
- `quick_evaluate(result, context)` - Fast local scoring
- `get_api_key(service)` - Get API key from env or config
- `set_api_key(service, key)` - Save API key to config

## Configuration

API keys can be set via environment variables or `~/.gamescout/config.yaml`:

```yaml
api_keys:
  openai: "sk-..."
  sketchfab: "..."
  freesound: "..."
```

Environment variables take precedence:
- `OPENAI_API_KEY`
- `SKETCHFAB_API_KEY`
- `FREESOUND_API_KEY`

## License

MIT
