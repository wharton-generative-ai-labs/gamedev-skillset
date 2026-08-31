"""Tests for image generation providers."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from pathlib import Path

from image_gen_tool.providers import GeminiFlashProvider, get_provider, list_providers
from image_gen_tool.providers.nano_banana_pro import NanoBananaProProvider


class TestProviderRegistry:
    """Tests for provider registry."""

    def test_list_providers(self):
        """Should list available providers."""
        providers = list_providers()
        assert "nano-banana-pro" in providers

    def test_get_nano_banana_pro_provider(self):
        """nano-banana-pro maps to the ref-capable GeminiFlashProvider
        (the legacy Imagen NanoBananaProProvider is import-only back-compat)."""
        provider_class = get_provider("nano-banana-pro")
        assert provider_class == GeminiFlashProvider

    def test_get_unknown_provider(self):
        """Should return None for unknown provider."""
        assert get_provider("nonexistent") is None

    def test_case_insensitive(self):
        """Provider names should be case-insensitive."""
        assert get_provider("NANO-BANANA-PRO") == GeminiFlashProvider
        assert get_provider("Nano-Banana-Pro") == GeminiFlashProvider


class TestNanoBananaProProvider:
    """Tests for NanoBananaProProvider."""

    def test_name(self):
        """Provider should have correct name."""
        with patch("image_gen_tool.providers.nano_banana_pro.get_api_key", return_value="test-key"):
            provider = NanoBananaProProvider()
            assert provider.name == "Nano Banana Pro"

    def test_missing_api_key(self):
        """Should raise if API key missing."""
        with patch("image_gen_tool.providers.nano_banana_pro.get_api_key", return_value=None):
            provider = NanoBananaProProvider()
            with pytest.raises(RuntimeError, match="API key not found"):
                provider._get_client()

    def test_size_to_aspect_ratio(self):
        """Should convert sizes to correct aspect ratios."""
        with patch("image_gen_tool.providers.nano_banana_pro.get_api_key", return_value="test-key"):
            provider = NanoBananaProProvider()
            assert provider._size_to_aspect_ratio("1024x1024") == "1:1"
            assert provider._size_to_aspect_ratio("1792x1024") == "16:9"
            assert provider._size_to_aspect_ratio("1024x1792") == "9:16"
            assert provider._size_to_aspect_ratio("1024x768") == "4:3"
            assert provider._size_to_aspect_ratio("768x1024") == "3:4"
            assert provider._size_to_aspect_ratio("unknown") == "1:1"  # default

    @pytest.mark.asyncio
    @patch("image_gen_tool.providers.nano_banana_pro.get_api_key", return_value="test-key")
    @patch("image_gen_tool.providers.nano_banana_pro.genai.Client")
    async def test_generate_calls_api(self, mock_client_class, mock_get_key, tmp_path):
        """Should call Gemini API to generate image."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        # Mock the async generate_images response
        mock_image = MagicMock()
        mock_image.image.image_bytes = b"fake image data"
        mock_response = MagicMock()
        mock_response.generated_images = [mock_image]
        mock_client.aio.models.generate_images = AsyncMock(return_value=mock_response)

        provider = NanoBananaProProvider()

        await provider.generate(
            prompt="test prompt",
            size="1024x1024",
            output_path=tmp_path / "test.png",
        )

        mock_client.aio.models.generate_images.assert_called_once()
        call_kwargs = mock_client.aio.models.generate_images.call_args.kwargs
        assert call_kwargs["model"] == "imagen-4.0-generate-001"
        assert call_kwargs["prompt"] == "test prompt"

    @pytest.mark.asyncio
    @patch("image_gen_tool.providers.nano_banana_pro.get_api_key", return_value="test-key")
    @patch("image_gen_tool.providers.nano_banana_pro.genai.Client")
    async def test_saves_image_to_file(self, mock_client_class, mock_get_key, tmp_path):
        """Should save generated image to file."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        image_data = b"fake image data for testing"
        mock_image = MagicMock()
        mock_image.image.image_bytes = image_data
        mock_response = MagicMock()
        mock_response.generated_images = [mock_image]
        mock_client.aio.models.generate_images = AsyncMock(return_value=mock_response)

        provider = NanoBananaProProvider()
        output_path = tmp_path / "test.png"

        await provider.generate(
            prompt="test prompt",
            size="1024x1024",
            output_path=output_path,
        )

        assert output_path.exists()
        assert output_path.read_bytes() == image_data

    @pytest.mark.asyncio
    @patch("image_gen_tool.providers.nano_banana_pro.get_api_key", return_value="test-key")
    @patch("image_gen_tool.providers.nano_banana_pro.genai.Client")
    async def test_raises_on_empty_response(self, mock_client_class, mock_get_key, tmp_path):
        """Should raise RuntimeError if no image generated."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.generated_images = []
        mock_client.aio.models.generate_images = AsyncMock(return_value=mock_response)

        provider = NanoBananaProProvider()

        with pytest.raises(RuntimeError, match="No image generated"):
            await provider.generate(
                prompt="test prompt",
                size="1024x1024",
                output_path=tmp_path / "test.png",
            )
