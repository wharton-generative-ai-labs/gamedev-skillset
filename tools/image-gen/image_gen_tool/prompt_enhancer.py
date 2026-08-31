"""Prompt enhancement using game context."""

from .core import GameContext


def enhance_prompt(prompt: str, context: GameContext) -> str:
    """
    Enhance a prompt with art style information from game context.

    Args:
        prompt: Original user prompt
        context: Game context with art style preferences

    Returns:
        Enhanced prompt with style keywords appended

    Example:
        >>> context.art_style.visual_style = "stylized-3d"
        >>> context.art_style.aesthetic_keywords = ["fantasy", "medieval"]
        >>> enhance_prompt("a sword", context)
        "a sword, stylized 3d style, fantasy, medieval"
    """
    if not context.art_style:
        return prompt

    enhancements: list[str] = []
    art_style = context.art_style

    # Add visual style
    if art_style.visual_style:
        style_readable = art_style.visual_style.replace("-", " ")
        enhancements.append(f"{style_readable} style")

    # Add aesthetic keywords
    if art_style.aesthetic_keywords:
        enhancements.extend(art_style.aesthetic_keywords)

    # Add color palette hints (limit to 3 colors)
    if art_style.color_palette:
        palette_hint = ", ".join(art_style.color_palette[:3])
        enhancements.append(f"{palette_hint} colors")

    # Add reference game style hint (only first one to avoid bloat)
    if art_style.reference_games:
        ref = art_style.reference_games[0]
        enhancements.append(f"in the style of {ref}")

    if not enhancements:
        return prompt

    enhancement_str = ", ".join(enhancements)
    return f"{prompt}, {enhancement_str}"


def build_negative_prompt(context: GameContext) -> str:
    """
    Build a negative prompt from art style's avoid_styles.

    Args:
        context: Game context with art style preferences

    Returns:
        Comma-separated negative prompt string

    Example:
        >>> context.art_style.avoid_styles = ["horror", "gore"]
        >>> build_negative_prompt(context)
        "horror, scary, creepy, disturbing, gore, bloody, violent, gruesome"
    """
    if not context.art_style:
        return ""

    avoid_styles = context.art_style.avoid_styles
    if not avoid_styles:
        return ""

    # Expand common avoid_styles with related terms
    expansions: dict[str, list[str]] = {
        "horror": ["horror", "scary", "creepy", "disturbing"],
        "gore": ["gore", "bloody", "violent", "gruesome"],
        "realistic": ["photorealistic", "hyperrealistic", "photo"],
        "sci-fi": ["sci-fi", "futuristic", "cyberpunk", "space"],
        "cartoon": ["cartoon", "comic", "anime style"],
        "dark": ["dark", "gloomy", "depressing", "morbid"],
        "pixelated": ["pixelated", "pixel art", "8-bit", "retro"],
    }

    negative_terms: list[str] = []
    for style in avoid_styles:
        style_lower = style.lower()
        if style_lower in expansions:
            negative_terms.extend(expansions[style_lower])
        else:
            negative_terms.append(style)

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique_terms: list[str] = []
    for term in negative_terms:
        if term.lower() not in seen:
            seen.add(term.lower())
            unique_terms.append(term)

    return ", ".join(unique_terms)
