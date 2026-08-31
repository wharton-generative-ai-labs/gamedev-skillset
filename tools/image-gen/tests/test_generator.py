"""Tests for the main generator module."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from image_gen_tool.core import ArtStyle, GameConfig, GameContext

from image_gen_tool.generator import (
    GenerateResult,
    _generate_filename,
)


class TestGenerateFilename:
    """Tests for filename generation."""

    def test_includes_provider(self):
        """Filename should include provider name."""
        filename = _generate_filename("test prompt", "nano-banana-pro")
        assert "nano-banana-pro" in filename

    def test_includes_png_extension(self):
        """Filename should have .png extension."""
        filename = _generate_filename("test prompt", "nano-banana-pro")
        assert filename.endswith(".png")

    def test_sanitizes_prompt(self):
        """Should sanitize special characters in prompt."""
        filename = _generate_filename("test/prompt:with*special", "nano-banana-pro")
        assert "/" not in filename
        assert ":" not in filename
        assert "*" not in filename

    def test_limits_prompt_length(self):
        """Should limit prompt portion to 30 chars."""
        long_prompt = "a" * 100
        filename = _generate_filename(long_prompt, "nano-banana-pro")
        # Filename format: timestamp_provider_prompt.png
        parts = filename.split("_")
        # Provider name has dashes, so we need to find the prompt part differently
        prompt_part = parts[-1].replace(".png", "")
        assert len(prompt_part) <= 30


class TestGenerateResult:
    """Tests for GenerateResult model."""

    def test_all_fields(self):
        """Should accept all fields."""
        result = GenerateResult(
            file_path="/path/to/image.png",
            original_prompt="a sword",
            enhanced_prompt="a sword, fantasy style",
            provider="nano-banana-pro",
            size="1024x1024",
            cost=0.04,
        )
        assert result.file_path == "/path/to/image.png"
        assert result.original_prompt == "a sword"
        assert result.enhanced_prompt == "a sword, fantasy style"
        assert result.provider == "nano-banana-pro"
        assert result.size == "1024x1024"
        assert result.cost == 0.04

    def test_optional_cost(self):
        """Cost should be optional."""
        result = GenerateResult(
            file_path="/path/to/image.png",
            original_prompt="a sword",
            enhanced_prompt="a sword",
            provider="nano-banana-pro",
            size="1024x1024",
        )
        assert result.cost is None


class TestGenerate:
    """Tests for the main generate function."""

    @pytest.mark.asyncio
    @patch("image_gen_tool.generator._get_provider")
    async def test_calls_provider(self, mock_get_provider, tmp_path):
        """Should call provider's generate method."""
        from image_gen_tool.generator import generate

        mock_provider = AsyncMock()
        mock_get_provider.return_value = mock_provider

        await generate(
            "test prompt",
            provider="nano-banana-pro",
            output_dir=str(tmp_path),
        )

        mock_provider.generate.assert_called_once()

    @pytest.mark.asyncio
    @patch("image_gen_tool.generator._get_provider")
    async def test_enhances_prompt_with_context(self, mock_get_provider, tmp_path):
        """Should enhance prompt when context provided."""
        from image_gen_tool.generator import generate

        mock_provider = AsyncMock()
        mock_get_provider.return_value = mock_provider

        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(visual_style="pixel-art"),
        )

        result = await generate(
            "a sword",
            context=context,
            provider="nano-banana-pro",
            output_dir=str(tmp_path),
        )

        assert "pixel art" in result.enhanced_prompt
        assert result.original_prompt == "a sword"

    @pytest.mark.asyncio
    @patch("image_gen_tool.generator._get_provider")
    async def test_no_enhance_flag(self, mock_get_provider, tmp_path):
        """Should not enhance prompt when enhance=False."""
        from image_gen_tool.generator import generate

        mock_provider = AsyncMock()
        mock_get_provider.return_value = mock_provider

        context = GameContext(
            game=GameConfig(name="Test"),
            art_style=ArtStyle(visual_style="pixel-art"),
        )

        result = await generate(
            "a sword",
            context=context,
            provider="nano-banana-pro",
            enhance=False,
            output_dir=str(tmp_path),
        )

        assert result.enhanced_prompt == "a sword"

    @pytest.mark.asyncio
    @patch("image_gen_tool.generator._get_provider")
    async def test_creates_output_directory(self, mock_get_provider, tmp_path):
        """Should create output directory if it doesn't exist."""
        from image_gen_tool.generator import generate

        mock_provider = AsyncMock()
        mock_get_provider.return_value = mock_provider

        output_dir = tmp_path / "new_dir" / "nested"

        await generate(
            "test prompt",
            provider="nano-banana-pro",
            output_dir=str(output_dir),
        )

        assert output_dir.exists()

    @pytest.mark.asyncio
    @patch("image_gen_tool.generator._get_provider")
    async def test_returns_cost_estimate(self, mock_get_provider, tmp_path):
        """Should return cost estimate for known sizes."""
        from image_gen_tool.generator import generate

        mock_provider = AsyncMock()
        mock_get_provider.return_value = mock_provider

        result = await generate(
            "test prompt",
            provider="nano-banana-pro",
            size="1024x1024",
            output_dir=str(tmp_path),
        )

        assert result.cost == 0.06
