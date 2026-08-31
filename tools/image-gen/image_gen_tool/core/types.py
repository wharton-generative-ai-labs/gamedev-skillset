"""Pydantic models for the .gamescout.yaml game-context types."""

from pydantic import BaseModel, Field


class GameConfig(BaseModel):
    """Configuration for the game project."""

    name: str
    genre: list[str] = Field(default_factory=list)
    engine: str = "Custom"  # Unity, Unreal, Godot, Custom
    engine_version: str | None = None


class ArtStyle(BaseModel):
    """Visual art style preferences for asset evaluation."""

    visual_style: str | None = None  # pixel-art, realistic, low-poly, stylized-3d, etc.
    color_palette: list[str] = Field(default_factory=list)
    aesthetic_keywords: list[str] = Field(default_factory=list)
    reference_games: list[str] = Field(default_factory=list)
    avoid_styles: list[str] = Field(default_factory=list)


class AudioStyle(BaseModel):
    """Audio and music style preferences."""

    music_genre: list[str] = Field(default_factory=list)
    mood: list[str] = Field(default_factory=list)
    sfx_style: str | None = None


class TechnicalRequirements(BaseModel):
    """Technical requirements for assets."""

    max_poly_count: int | None = None
    preferred_3d_formats: list[str] = Field(default_factory=lambda: ["FBX", "GLTF", "OBJ"])
    texture_formats: list[str] = Field(default_factory=lambda: ["PNG", "TGA"])
    audio_formats: list[str] = Field(default_factory=lambda: ["WAV", "OGG"])
    unity_render_pipeline: str | None = None  # URP, HDRP, Built-in
    unreal_version: str | None = None
    godot_version: str | None = None


class Licensing(BaseModel):
    """Licensing requirements for assets."""

    allowed_licenses: list[str] = Field(default_factory=lambda: ["CC0", "CC-BY", "CC-BY-SA", "MIT"])
    require_commercial_use: bool = True
    max_price_usd: float | None = None


class GameContext(BaseModel):
    """Complete game context loaded from .gamescout.yaml."""

    version: str = "1.0"
    game: GameConfig
    art_style: ArtStyle | None = None
    audio_style: AudioStyle | None = None
    technical_requirements: TechnicalRequirements | None = None
    licensing: Licensing | None = None


class SearchResult(BaseModel):
    """A single asset search result from a provider."""

    id: str
    title: str
    description: str = ""
    url: str
    thumbnail_url: str | None = None
    author: str = "Unknown"
    license: str = "Unknown"
    tags: list[str] = Field(default_factory=list)
    format: str | None = None
    is_free: bool = True
    price: float | None = None
    source: str  # Provider name like "Sketchfab", "TurboSquid", etc.
    score: int | None = None  # 0-100 after evaluation
    reasoning: str | None = None
    metadata: dict = Field(default_factory=dict)


class SearchResponse(BaseModel):
    """Response containing search results and recommendation."""

    query: str
    results: list[SearchResult] = Field(default_factory=list)
    recommendation: SearchResult | None = None  # Top scored result
