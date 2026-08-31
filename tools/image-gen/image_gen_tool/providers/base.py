"""Base class for image generation providers."""

from abc import ABC, abstractmethod
from pathlib import Path

from ..core import GameContext


class BaseImageProvider(ABC):
    """Abstract base class for image generation providers."""

    name: str = "BaseProvider"

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        size: str,
        output_path: Path,
        context: GameContext | None = None,
    ) -> None:
        """
        Generate an image and save to file.

        Args:
            prompt: The image generation prompt (already enhanced)
            size: Image dimensions (e.g., "1024x1024")
            output_path: Path to save the generated image
            context: Optional game context for additional parameters

        Raises:
            RuntimeError: If generation fails
        """
        pass
