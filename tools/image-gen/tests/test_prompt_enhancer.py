"""Tests for prompt enhancement."""

import pytest
from image_gen_tool.core import ArtStyle, GameConfig, GameContext

from image_gen_tool.prompt_enhancer import build_negative_prompt, enhance_prompt


class TestEnhancePrompt:
    """Tests for enhance_prompt function."""

    def test_no_art_style_returns_original(self):
        """Without art_style, returns original prompt."""
        context = GameContext(game=GameConfig(name="Test"))
        result = enhance_prompt("a sword", context)
        assert result == "a sword"

    def test_adds_visual_style(self):
        """Should add visual style to prompt."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(visual_style="pixel-art"),
        )
        result = enhance_prompt("a sword", context)
        assert "pixel art style" in result

    def test_adds_aesthetic_keywords(self):
        """Should add aesthetic keywords."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(aesthetic_keywords=["fantasy", "medieval"]),
        )
        result = enhance_prompt("a sword", context)
        assert "fantasy" in result
        assert "medieval" in result

    def test_adds_color_palette(self):
        """Should add color palette hints."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(color_palette=["vibrant", "warm"]),
        )
        result = enhance_prompt("a sword", context)
        assert "vibrant, warm colors" in result

    def test_limits_color_palette_to_three(self):
        """Should limit color palette to first 3 colors."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(color_palette=["red", "blue", "green", "yellow", "purple"]),
        )
        result = enhance_prompt("a sword", context)
        assert "red, blue, green colors" in result
        assert "yellow" not in result

    def test_adds_reference_game(self):
        """Should add first reference game."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(reference_games=["Zelda BOTW", "Elden Ring"]),
        )
        result = enhance_prompt("a sword", context)
        assert "in the style of Zelda BOTW" in result
        assert "Elden Ring" not in result

    def test_full_enhancement(self):
        """Should combine all enhancements."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(
                visual_style="stylized-3d",
                aesthetic_keywords=["fantasy"],
                color_palette=["vibrant"],
                reference_games=["Zelda BOTW"],
            ),
        )
        result = enhance_prompt("a sword", context)
        assert result.startswith("a sword, ")
        assert "stylized 3d style" in result
        assert "fantasy" in result
        assert "vibrant colors" in result
        assert "in the style of Zelda BOTW" in result

    def test_empty_art_style_returns_original(self):
        """Empty art_style should return original prompt."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(),
        )
        result = enhance_prompt("a sword", context)
        assert result == "a sword"


class TestBuildNegativePrompt:
    """Tests for build_negative_prompt function."""

    def test_empty_without_art_style(self):
        """Returns empty string without art_style."""
        context = GameContext(game=GameConfig(name="Test"))
        result = build_negative_prompt(context)
        assert result == ""

    def test_empty_without_avoid_styles(self):
        """Returns empty string without avoid_styles."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(),
        )
        result = build_negative_prompt(context)
        assert result == ""

    def test_expands_horror(self):
        """Should expand 'horror' to related terms."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(avoid_styles=["horror"]),
        )
        result = build_negative_prompt(context)
        assert "horror" in result
        assert "scary" in result
        assert "creepy" in result
        assert "disturbing" in result

    def test_expands_gore(self):
        """Should expand 'gore' to related terms."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(avoid_styles=["gore"]),
        )
        result = build_negative_prompt(context)
        assert "gore" in result
        assert "bloody" in result
        assert "violent" in result

    def test_unknown_style_passed_through(self):
        """Unknown styles should be passed through as-is."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(avoid_styles=["custom-style"]),
        )
        result = build_negative_prompt(context)
        assert result == "custom-style"

    def test_deduplicates(self):
        """Should deduplicate expanded terms."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(avoid_styles=["horror", "dark"]),
        )
        result = build_negative_prompt(context)
        # Count occurrences - should only appear once each
        terms = result.split(", ")
        assert len(terms) == len(set(t.lower() for t in terms))

    def test_multiple_styles(self):
        """Should handle multiple avoid_styles."""
        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(avoid_styles=["horror", "realistic"]),
        )
        result = build_negative_prompt(context)
        assert "horror" in result
        assert "photorealistic" in result
