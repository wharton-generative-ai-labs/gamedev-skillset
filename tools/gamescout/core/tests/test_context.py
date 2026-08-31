"""Tests for context loading functionality."""

import tempfile
from pathlib import Path

import pytest

from gamescout_core import (
    ArtStyle,
    GameConfig,
    GameContext,
    Licensing,
    TechnicalRequirements,
    find_context_file,
    load_context,
    validate_context,
)


class TestFindContextFile:
    """Tests for find_context_file function."""

    def test_find_context_file_in_current_dir(self, tmp_path):
        """Should find .gamescout.yaml in the given directory."""
        context_file = tmp_path / ".gamescout.yaml"
        context_file.write_text("game:\n  name: Test Game\n")

        result = find_context_file(str(tmp_path))
        assert result is not None
        assert result == context_file

    def test_find_context_file_in_parent_dir(self, tmp_path):
        """Should find .gamescout.yaml in parent directory."""
        context_file = tmp_path / ".gamescout.yaml"
        context_file.write_text("game:\n  name: Test Game\n")

        # Create subdirectory
        subdir = tmp_path / "src" / "assets"
        subdir.mkdir(parents=True)

        result = find_context_file(str(subdir))
        assert result is not None
        assert result == context_file

    def test_find_context_file_not_found(self, tmp_path):
        """Should return None if no context file exists."""
        subdir = tmp_path / "empty_project"
        subdir.mkdir()

        result = find_context_file(str(subdir))
        assert result is None

    def test_find_context_file_alternative_names(self, tmp_path):
        """Should find alternative filename .gamescout.yml."""
        context_file = tmp_path / ".gamescout.yml"
        context_file.write_text("game:\n  name: Test Game\n")

        result = find_context_file(str(tmp_path))
        assert result is not None
        assert result == context_file


class TestLoadContext:
    """Tests for load_context function."""

    def test_load_minimal_context(self, tmp_path):
        """Should load minimal context with just game name."""
        context_file = tmp_path / ".gamescout.yaml"
        context_file.write_text(
            """
game:
  name: My Game
"""
        )

        result = load_context(str(tmp_path))
        assert result is not None
        assert result.game.name == "My Game"
        assert result.game.engine == "Custom"
        assert result.art_style is None

    def test_load_full_context(self, tmp_path):
        """Should load complete context with all sections."""
        context_file = tmp_path / ".gamescout.yaml"
        context_file.write_text(
            """
version: "1.0"

game:
  name: Fantasy RPG
  genre:
    - rpg
    - adventure
  engine: Unity
  engine_version: "2022.3"

art_style:
  visual_style: stylized-3d
  color_palette:
    - vibrant
    - warm
  aesthetic_keywords:
    - fantasy
    - medieval
  reference_games:
    - Zelda BOTW
  avoid_styles:
    - horror
    - sci-fi

technical_requirements:
  max_poly_count: 10000
  preferred_3d_formats:
    - FBX
    - GLTF
  unity_render_pipeline: URP

licensing:
  allowed_licenses:
    - CC0
    - CC-BY
  require_commercial_use: true
  max_price_usd: 50.0
"""
        )

        result = load_context(str(tmp_path))
        assert result is not None

        # Check game config
        assert result.game.name == "Fantasy RPG"
        assert "rpg" in result.game.genre
        assert result.game.engine == "Unity"
        assert result.game.engine_version == "2022.3"

        # Check art style
        assert result.art_style is not None
        assert result.art_style.visual_style == "stylized-3d"
        assert "fantasy" in result.art_style.aesthetic_keywords
        assert "horror" in result.art_style.avoid_styles

        # Check technical requirements
        assert result.technical_requirements is not None
        assert result.technical_requirements.max_poly_count == 10000
        assert "FBX" in result.technical_requirements.preferred_3d_formats
        assert result.technical_requirements.unity_render_pipeline == "URP"

        # Check licensing
        assert result.licensing is not None
        assert "CC0" in result.licensing.allowed_licenses
        assert result.licensing.require_commercial_use is True
        assert result.licensing.max_price_usd == 50.0

    def test_load_context_not_found(self, tmp_path):
        """Should return None when no context file exists."""
        result = load_context(str(tmp_path))
        assert result is None

    def test_load_context_invalid_yaml(self, tmp_path):
        """Should return None for invalid YAML."""
        context_file = tmp_path / ".gamescout.yaml"
        context_file.write_text(
            """
game:
  name: Test
  invalid: [unclosed bracket
"""
        )

        result = load_context(str(tmp_path))
        assert result is None

    def test_load_context_empty_file(self, tmp_path):
        """Should return None for empty file."""
        context_file = tmp_path / ".gamescout.yaml"
        context_file.write_text("")

        result = load_context(str(tmp_path))
        assert result is None


class TestValidateContext:
    """Tests for validate_context function."""

    def test_validate_complete_context(self):
        """Should return no warnings for complete context."""
        context = GameContext(
            game=GameConfig(name="My Game", genre=["rpg"]),
            art_style=ArtStyle(aesthetic_keywords=["fantasy"]),
            licensing=Licensing(allowed_licenses=["CC0"]),
        )

        warnings = validate_context(context)
        assert len(warnings) == 0

    def test_validate_missing_name(self):
        """Should warn about missing game name."""
        context = GameContext(game=GameConfig(name="Untitled"))

        warnings = validate_context(context)
        assert any("name" in w.lower() for w in warnings)

    def test_validate_missing_keywords(self):
        """Should warn about missing aesthetic keywords."""
        context = GameContext(
            game=GameConfig(name="My Game"),
            art_style=ArtStyle(),
        )

        warnings = validate_context(context)
        assert any("keyword" in w.lower() for w in warnings)

    def test_validate_missing_licenses(self):
        """Should warn about missing licenses."""
        context = GameContext(
            game=GameConfig(name="My Game"),
            licensing=Licensing(allowed_licenses=[]),
        )

        warnings = validate_context(context)
        assert any("license" in w.lower() for w in warnings)


class TestGameContextModel:
    """Tests for GameContext Pydantic model."""

    def test_context_defaults(self):
        """Should have sensible defaults."""
        context = GameContext(game=GameConfig(name="Test"))

        assert context.version == "1.0"
        assert context.game.engine == "Custom"
        assert context.art_style is None
        assert context.audio_style is None
        assert context.technical_requirements is None
        assert context.licensing is None

    def test_technical_requirements_defaults(self):
        """Should have correct default formats."""
        tech = TechnicalRequirements()

        assert "FBX" in tech.preferred_3d_formats
        assert "GLTF" in tech.preferred_3d_formats
        assert "PNG" in tech.texture_formats
        assert "WAV" in tech.audio_formats

    def test_licensing_defaults(self):
        """Should have sensible licensing defaults."""
        licensing = Licensing()

        assert "CC0" in licensing.allowed_licenses
        assert "CC-BY" in licensing.allowed_licenses
        assert licensing.require_commercial_use is True
        assert licensing.max_price_usd is None
