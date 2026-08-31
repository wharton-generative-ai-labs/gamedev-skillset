"""Load and parse .gamescout.yaml context files."""

import sys
from pathlib import Path

import yaml

from .types import (
    ArtStyle,
    AudioStyle,
    GameConfig,
    GameContext,
    Licensing,
    TechnicalRequirements,
)

CONTEXT_FILENAME = ".gamescout.yaml"
ALTERNATIVE_FILENAMES = [".gamescout.yml", "gamescout.yaml", "gamescout.yml"]


def find_context_file(project_path: str = ".") -> Path | None:
    """
    Find .gamescout.yaml file in the given path or parent directories.

    Args:
        project_path: Starting directory to search from

    Returns:
        Path to the context file if found, None otherwise
    """
    current = Path(project_path).resolve()

    # Search up the directory tree
    while current != current.parent:
        # Try primary filename
        context_file = current / CONTEXT_FILENAME
        if context_file.exists():
            return context_file

        # Try alternative filenames
        for alt_name in ALTERNATIVE_FILENAMES:
            context_file = current / alt_name
            if context_file.exists():
                return context_file

        current = current.parent

    # Check root directory
    for filename in [CONTEXT_FILENAME] + ALTERNATIVE_FILENAMES:
        context_file = current / filename
        if context_file.exists():
            return context_file

    return None


def load_context(project_path: str = ".") -> GameContext | None:
    """
    Load GameContext from .gamescout.yaml file.

    Searches the given path and parent directories for the context file.

    Args:
        project_path: Directory to start searching from (default: current directory)

    Returns:
        GameContext if file found and valid, None if not found
    """
    context_file = find_context_file(project_path)

    if context_file is None:
        return None

    try:
        with open(context_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if data is None:
            print(f"Warning: Empty context file: {context_file}", file=sys.stderr)
            return None

        return _parse_context(data)

    except yaml.YAMLError as e:
        print(f"Error parsing YAML in {context_file}: {e}", file=sys.stderr)
        return None
    except (OSError, IOError) as e:
        print(f"Error reading {context_file}: {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"Unexpected error loading context from {context_file}: {e}", file=sys.stderr)
        return None


def _parse_context(data: dict) -> GameContext:
    """
    Parse raw YAML data into a GameContext object.

    Args:
        data: Dictionary from YAML parsing

    Returns:
        Validated GameContext object
    """
    # Parse game config (required)
    game_data = data.get("game", {})
    game = GameConfig(
        name=game_data.get("name", "Untitled"),
        genre=game_data.get("genre", []),
        engine=game_data.get("engine", "Custom"),
        engine_version=game_data.get("engine_version"),
    )

    # Parse art style (optional)
    art_style = None
    if "art_style" in data:
        art_data = data["art_style"]
        art_style = ArtStyle(
            visual_style=art_data.get("visual_style"),
            color_palette=art_data.get("color_palette", []),
            aesthetic_keywords=art_data.get("aesthetic_keywords", []),
            reference_games=art_data.get("reference_games", []),
            avoid_styles=art_data.get("avoid_styles", []),
        )

    # Parse audio style (optional)
    audio_style = None
    if "audio_style" in data:
        audio_data = data["audio_style"]
        audio_style = AudioStyle(
            music_genre=audio_data.get("music_genre", []),
            mood=audio_data.get("mood", []),
            sfx_style=audio_data.get("sfx_style"),
        )

    # Parse technical requirements (optional)
    tech_reqs = None
    if "technical_requirements" in data:
        tech_data = data["technical_requirements"]
        tech_reqs = TechnicalRequirements(
            max_poly_count=tech_data.get("max_poly_count"),
            preferred_3d_formats=tech_data.get("preferred_3d_formats", ["FBX", "GLTF", "OBJ"]),
            texture_formats=tech_data.get("texture_formats", ["PNG", "TGA"]),
            audio_formats=tech_data.get("audio_formats", ["WAV", "OGG"]),
            unity_render_pipeline=tech_data.get("unity_render_pipeline"),
            unreal_version=tech_data.get("unreal_version"),
            godot_version=tech_data.get("godot_version"),
        )

    # Parse licensing (optional)
    licensing = None
    if "licensing" in data:
        lic_data = data["licensing"]
        licensing = Licensing(
            allowed_licenses=lic_data.get("allowed_licenses", ["CC0", "CC-BY", "CC-BY-SA", "MIT"]),
            require_commercial_use=lic_data.get("require_commercial_use", True),
            max_price_usd=lic_data.get("max_price_usd"),
        )

    return GameContext(
        version=data.get("version", "1.0"),
        game=game,
        art_style=art_style,
        audio_style=audio_style,
        technical_requirements=tech_reqs,
        licensing=licensing,
    )


def validate_context(context: GameContext) -> list[str]:
    """
    Validate a GameContext and return any warnings.

    Args:
        context: The GameContext to validate

    Returns:
        List of warning messages (empty if valid)
    """
    warnings = []

    # Check for common issues
    if not context.game.name or context.game.name == "Untitled":
        warnings.append("Game name is not set")

    if context.art_style:
        if not context.art_style.aesthetic_keywords:
            warnings.append("No aesthetic keywords defined - AI evaluation may be less accurate")

    if context.licensing:
        if not context.licensing.allowed_licenses:
            warnings.append("No allowed licenses specified")

    return warnings
