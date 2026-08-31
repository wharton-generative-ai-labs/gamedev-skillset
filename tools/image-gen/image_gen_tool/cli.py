"""Command-line interface for image-gen-tool.

Supports three generation modes:
  - texture:   Generate an image from a prompt and zero or more reference
               images. The caller decides what the references mean (style
               references, UV layouts, view renders, masks, etc.).
  - character: Generate a character sprite with transparent background.
  - sheet:     Generate a sprite sheet from a character image.
"""

import asyncio
import json
import sys
from pathlib import Path

import click

from .core import load_context

from .generator import (
    CharacterResult,
    GenerateResult,
    SheetResult,
    generate,
    generate_character,
    generate_sheet,
)

PROVIDER_CHOICES = ["nano-banana", "nano-banana-pro", "gpt-image-2"]


@click.group()
def main():
    """Generate AI images for game development.

    \b
    Modes:
      texture    Prompt + optional reference images -> one image
      character  Generate a character sprite with transparent background
      sheet      Generate a sprite sheet from a character image

    \b
    Examples:
      image-gen texture "wood planks, top-down tileable"
      image-gen texture "candy-world repaint of this UV layout" \\
        --ref uv_layout.png --ref view_front.png
      image-gen character "a small floating plant-bot enemy"
      image-gen sheet --character char.png "idle animation 6 frames"
    """
    pass


# ---------------------------------------------------------------------------
# texture subcommand
# ---------------------------------------------------------------------------


@main.command()
@click.argument("prompt")
@click.option(
    "--ref", "ref_images",
    multiple=True,
    type=click.Path(exists=True, dir_okay=False),
    help=(
        "Reference image to condition on (repeatable). Sent to the model in "
        "the order given, after the prompt. Caller decides what the refs "
        "mean. Omit for plain text-to-image."
    ),
)
@click.option(
    "--context", "-c", "context_path",
    type=click.Path(exists=True),
    help="Path to project with .gamescout.yaml (for art-style enhancement)",
)
@click.option(
    "--provider", "-p",
    type=click.Choice(PROVIDER_CHOICES, case_sensitive=False),
    default="nano-banana-pro",
    help="Image generation provider (default: nano-banana-pro)",
)
@click.option(
    "--size", "-s",
    default="1024x1024",
    help="Image size (default: 1024x1024)",
)
@click.option(
    "--output", "-o", "output_dir",
    default="./generated/",
    type=click.Path(),
    help="Output directory (default: ./generated/)",
)
@click.option(
    "--no-enhance",
    is_flag=True,
    help="Disable prompt enhancement with art style",
)
@click.option(
    "--output-format",
    type=click.Choice(["json", "text"], case_sensitive=False),
    default="text",
    help="Output format (default: text)",
)
def texture(
    prompt: str,
    ref_images: tuple[str, ...],
    context_path: str | None,
    provider: str,
    size: str,
    output_dir: str,
    no_enhance: bool,
    output_format: str,
) -> None:
    """Generate an image from a prompt and optional reference images.

    PROMPT is the description of the image to generate. Add ``--ref PATH``
    for each reference image you want the model to condition on (caller
    decides what they mean — style references, UV layouts, view renders,
    masks, ...). The references are sent to the model in the order given,
    after the prompt.

    \b
    Examples:
      image-gen texture "wood planks, top-down tileable"
      image-gen texture "candy-world repaint of this UV layout, \\
        keep island positions, remove labels" --ref uv_layout.png
      image-gen texture "PBR diffuse for this model" \\
        --ref view_front.png --ref view_side.png --ref uv_layout.png
      image-gen texture "a fantasy sword with magical glow"
    """
    context = None
    if context_path:
        context = load_context(context_path)
        if context is None:
            click.echo(
                f"Warning: No .gamescout.yaml found in {context_path}",
                err=True,
            )

    refs = [Path(p) for p in ref_images]

    try:
        result = asyncio.run(
            generate(
                prompt=prompt,
                ref_images=refs,
                context=context,
                provider=provider,
                size=size,
                enhance=not no_enhance,
                output_dir=output_dir,
            )
        )
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except RuntimeError as e:
        click.echo(f"Generation failed: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        sys.exit(1)

    if output_format == "json":
        _output_texture_json(result)
    else:
        _output_texture_text(result)


# ---------------------------------------------------------------------------
# character subcommand
# ---------------------------------------------------------------------------


@main.command()
@click.argument("description")
@click.option(
    "--context", "-c", "context_path",
    type=click.Path(exists=True),
    help="Path to project with .gamescout.yaml",
)
@click.option(
    "--size", "-s",
    default="1024x1024",
    help="Image size (default: 1024x1024)",
)
@click.option(
    "--output", "-o", "output_dir",
    default="./generated/",
    type=click.Path(),
    help="Output directory (default: ./generated/)",
)
@click.option(
    "--model", "-m",
    default="gemini-2.5-flash-image",
    help="Gemini model (default: gemini-2.5-flash-image)",
)
@click.option(
    "--no-enhance",
    is_flag=True,
    help="Disable prompt enhancement with art style",
)
@click.option(
    "--output-format",
    type=click.Choice(["json", "text"], case_sensitive=False),
    default="text",
    help="Output format (default: text)",
)
def character(
    description: str,
    context_path: str | None,
    size: str,
    output_dir: str,
    model: str,
    no_enhance: bool,
    output_format: str,
) -> None:
    """Generate a character sprite with transparent background.

    DESCRIPTION is the character's visual appearance.

    \b
    Examples:
      image-gen character "a small floating plant-bot enemy"
      image-gen character "a hooded swordsman with katana"
      image-gen character "a large corrupted machine overgrown with vines"
    """
    context = None
    if context_path:
        context = load_context(context_path)
        if context is None:
            click.echo(
                f"Warning: No .gamescout.yaml found in {context_path}",
                err=True,
            )

    try:
        result = asyncio.run(
            generate_character(
                description=description,
                context=context,
                size=size,
                output_dir=output_dir,
                model=model,
                enhance=not no_enhance,
            )
        )
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except RuntimeError as e:
        click.echo(f"Generation failed: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        sys.exit(1)

    if output_format == "json":
        _output_character_json(result)
    else:
        _output_character_text(result)


# ---------------------------------------------------------------------------
# sheet subcommand
# ---------------------------------------------------------------------------


@main.command()
@click.argument("animation")
@click.option(
    "--character", "-ch", "character_path",
    required=True,
    type=click.Path(exists=True),
    help="Path to the character image (from character step)",
)
@click.option(
    "--frames", "-f",
    type=int,
    default=None,
    help="Number of frames (auto-detected from prompt if omitted)",
)
@click.option(
    "--context", "-c", "context_path",
    type=click.Path(exists=True),
    help="Path to project with .gamescout.yaml",
)
@click.option(
    "--size", "-s",
    default="1792x1024",
    help="Sheet size WxH (default: 1792x1024 for 16:9)",
)
@click.option(
    "--output", "-o", "output_dir",
    default="./generated/",
    type=click.Path(),
    help="Output directory (default: ./generated/)",
)
@click.option(
    "--model", "-m",
    default="gemini-2.5-flash-image",
    help="Gemini model (default: gemini-2.5-flash-image)",
)
@click.option(
    "--include-props", "-ip",
    multiple=True,
    help="Props to include in the sheet (repeatable, e.g. -ip sword -ip shield)",
)
@click.option(
    "--output-format",
    type=click.Choice(["json", "text"], case_sensitive=False),
    default="text",
    help="Output format (default: text)",
)
def sheet(
    animation: str,
    character_path: str,
    frames: int | None,
    context_path: str | None,
    size: str,
    output_dir: str,
    model: str,
    include_props: tuple[str, ...],
    output_format: str,
) -> None:
    """Generate a sprite sheet from a character image.

    ANIMATION is the animation description (e.g. "idle animation 6 frames").

    By default, sprite sheets show ONLY the character's body — no props,
    weapons, or external objects. Use --include-props to opt-in to specific props.

    \b
    Examples:
      image-gen sheet --character char.png "idle animation 6 frames"
      image-gen sheet -ch hero.png "3-hit punch combo 9 frames"
      image-gen sheet -ch enemy.png "zipline slide 6 frames" -ip zipline -ip cable
    """
    context = None
    if context_path:
        context = load_context(context_path)
        if context is None:
            click.echo(
                f"Warning: No .gamescout.yaml found in {context_path}",
                err=True,
            )

    # Convert click's tuple to list (or None if empty)
    props_list = list(include_props) if include_props else None

    try:
        result = asyncio.run(
            generate_sheet(
                animation=animation,
                character_path=character_path,
                frames=frames,
                context=context,
                size=size,
                output_dir=output_dir,
                model=model,
                include_props=props_list,
            )
        )
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except RuntimeError as e:
        click.echo(f"Generation failed: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        sys.exit(1)

    if output_format == "json":
        _output_sheet_json(result)
    else:
        _output_sheet_text(result)


# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------


def _output_texture_json(result: GenerateResult) -> None:
    """Output texture result as JSON."""
    data = {
        "file_path": result.file_path,
        "original_prompt": result.original_prompt,
        "enhanced_prompt": result.enhanced_prompt,
        "provider": result.provider,
        "size": result.size,
        "cost": result.cost,
        "ref_images": result.ref_images,
    }
    click.echo(json.dumps(data, indent=2))


def _output_texture_text(result: GenerateResult) -> None:
    """Output texture result as human-readable text."""
    click.echo("\n" + "=" * 60)
    click.echo("Image Generated Successfully!")
    click.echo("=" * 60)
    click.echo(f"  File:     {result.file_path}")
    click.echo(f"  Provider: {result.provider}")
    click.echo(f"  Size:     {result.size}")
    if result.cost:
        click.echo(f"  Est Cost: ${result.cost:.4f}")
    if result.ref_images:
        click.echo(f"  Refs:     {len(result.ref_images)}")
        for r in result.ref_images:
            click.echo(f"            - {r}")
    click.echo(f"\n  Original: {result.original_prompt}")
    if result.enhanced_prompt != result.original_prompt:
        click.echo(f"  Enhanced: {result.enhanced_prompt}")
    click.echo("=" * 60 + "\n")


def _output_character_json(result: CharacterResult) -> None:
    """Output character result as JSON."""
    data = {
        "file_path": result.file_path,
        "original_description": result.original_description,
        "final_prompt": result.final_prompt,
        "model": result.model,
        "size": result.size,
    }
    click.echo(json.dumps(data, indent=2))


def _output_character_text(result: CharacterResult) -> None:
    """Output character result as human-readable text."""
    click.echo("\n" + "=" * 60)
    click.echo("Character Generated Successfully!")
    click.echo("=" * 60)
    click.echo(f"  File:        {result.file_path}")
    click.echo(f"  Model:       {result.model}")
    click.echo(f"  Size:        {result.size}")
    click.echo(f"\n  Description: {result.original_description}")
    click.echo("=" * 60 + "\n")


def _output_sheet_json(result: SheetResult) -> None:
    """Output sheet result as JSON."""
    data = {
        "file_path": result.file_path,
        "character_path": result.character_path,
        "animation": result.animation,
        "final_prompt": result.final_prompt,
        "frames": result.frames,
        "model": result.model,
        "size": result.size,
    }
    click.echo(json.dumps(data, indent=2))


def _output_sheet_text(result: SheetResult) -> None:
    """Output sheet result as human-readable text."""
    click.echo("\n" + "=" * 60)
    click.echo("Sprite Sheet Generated Successfully!")
    click.echo("=" * 60)
    click.echo(f"  File:      {result.file_path}")
    click.echo(f"  Character: {result.character_path}")
    click.echo(f"  Animation: {result.animation}")
    click.echo(f"  Frames:    {result.frames}")
    click.echo(f"  Model:     {result.model}")
    click.echo(f"  Size:      {result.size}")
    click.echo("=" * 60 + "\n")


if __name__ == "__main__":
    main()
