"""Prompt engineering for character and sprite sheet generation.

Constructs highly-specific prompts that enforce:
- Transparent backgrounds on character images
- No extra props/items unless explicitly described
- Consistent character appearance across sprite sheet frames
- Proper grid layout for sprite sheets
- Default "body motion only" for sheets — props must be opted-in via include_props
"""

from .core import GameContext


# ---------------------------------------------------------------------------
# Character generation prompts
# ---------------------------------------------------------------------------

_CHARACTER_PREFIX = (
    "Generate a single game character sprite. "
    "The character MUST be on a completely transparent background "
    "(alpha channel, no background at all). "
    "Show ONLY the character — no ground, no shadow, no environment, "
    "no extra items or props. "
    "The character should be centered in the image and shown in a neutral "
    "standing pose facing the viewer at a slight angle. "
    "Do NOT add any objects, weapons, tools, or accessories that are not "
    "explicitly described below."
)

_CHARACTER_SUFFIX = (
    "Transparent PNG, game sprite, clean edges, no anti-aliasing artifacts "
    "against background, full body visible, centered composition."
)


def build_character_prompt(
    description: str,
    context: GameContext | None = None,
) -> str:
    """Build the full prompt for character image generation.

    Args:
        description: User's character description
        context: Optional game context for style enhancement

    Returns:
        Complete prompt string
    """
    parts = [_CHARACTER_PREFIX]
    parts.append(f"Character: {description}.")

    if context and context.art_style:
        art = context.art_style
        if art.visual_style:
            parts.append(f"Art style: {art.visual_style.replace('-', ' ')}.")
        if art.aesthetic_keywords:
            parts.append(f"Aesthetic: {', '.join(art.aesthetic_keywords)}.")
        if art.color_palette:
            palette = ", ".join(art.color_palette[:3])
            parts.append(f"Color palette: {palette}.")
        if art.reference_games:
            parts.append(f"Visual reference: {art.reference_games[0]}.")

    parts.append(_CHARACTER_SUFFIX)
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Sprite sheet prompts — body-only by default, opt-in props
# ---------------------------------------------------------------------------

_SHEET_PREFIX = (
    "Generate a horizontal sprite sheet strip showing a character animation "
    "sequence. "
    "The sprite sheet MUST be a single horizontal row of evenly-spaced frames. "
    "Each frame shows the EXACT same character in a different pose of the "
    "animation. "
    "The character MUST be centered in each frame. "
    "The character's appearance (colors, proportions, outfit, features) MUST "
    "be perfectly consistent across ALL frames. "
    "Background MUST be completely transparent (alpha channel). "
    "Each frame should be the same size, evenly distributed across the full "
    "width of the image. "
    "Draw thin vertical separator lines between frames for easy slicing."
)

_SHEET_BODY_ONLY = (
    "CRITICAL CONSTRAINT — READ CAREFULLY: Each frame must contain ONLY the "
    "character's body and ABSOLUTELY NOTHING ELSE. "
    "Do NOT draw ANY lines, wires, cables, ropes, vines, strings, bars, "
    "rails, poles, weapons, tools, vehicles, ground, platforms, surfaces, "
    "environment, objects, props, or scenery of ANY kind. "
    "The animation describes a MOTION — you must show only the character's "
    "BODY POSE for that motion, NOT the thing the character interacts with. "
    "For example: 'zipline' means show the character in a sliding/hanging "
    "pose — do NOT draw the zipline cable. 'Shooting' means show the aiming "
    "pose — do NOT draw a gun. 'Swinging' means show the swinging body "
    "pose — do NOT draw a rope or vine. "
    "Every single frame must have ONLY the character floating against a "
    "completely empty transparent background. If you draw anything other "
    "than the character's body, the image is WRONG."
)

_SHEET_SUFFIX = (
    "Transparent background, game sprite sheet, clean edges, consistent "
    "character across all frames, evenly spaced grid cells, "
    "character centered in each frame, nothing else in the image."
)


def _build_props_instruction(include_props: list[str]) -> str:
    """Build an instruction that explicitly allows specific props.

    Args:
        include_props: List of prop names the user wants included

    Returns:
        Instruction string allowing those specific props
    """
    prop_list = ", ".join(include_props)
    return (
        f"EXCEPTION to the no-props rule: The following props SHOULD be "
        f"included in the sprite sheet alongside the character: {prop_list}. "
        f"Draw these props in each frame as the character interacts with them. "
        f"Do NOT add any other props or objects beyond this list."
    )


def build_sheet_prompt(
    animation: str,
    frame_count: int,
    context: GameContext | None = None,
    include_props: list[str] | None = None,
) -> str:
    """Build the full prompt for sprite sheet generation.

    By default, the prompt aggressively excludes ALL props and external
    objects — only the character's body motion is shown. Users can opt-in
    to specific props via the include_props list.

    Args:
        animation: Animation description (e.g. "idle animation 6 frames")
        frame_count: Number of frames to generate
        context: Optional game context for style
        include_props: Optional list of props to include (e.g. ["sword", "shield"])

    Returns:
        Complete prompt string
    """
    parts = [_SHEET_PREFIX, _SHEET_BODY_ONLY]

    # If user explicitly wants certain props, override the body-only rule
    if include_props:
        parts.append(_build_props_instruction(include_props))

    parts.append(f"Animation: {animation}.")
    parts.append(
        f"Number of frames: exactly {frame_count}, arranged left to right "
        f"in a single horizontal row."
    )

    if context and context.art_style:
        art = context.art_style
        if art.visual_style:
            parts.append(f"Art style: {art.visual_style.replace('-', ' ')}.")
        if art.aesthetic_keywords:
            parts.append(f"Aesthetic: {', '.join(art.aesthetic_keywords)}.")

    parts.append(_SHEET_SUFFIX)
    return " ".join(parts)
