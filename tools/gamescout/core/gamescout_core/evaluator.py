"""AI-powered asset evaluation using GPT-4o-mini or Gemini with vision."""

import base64
import json
import sys
from typing import Any

import httpx
from openai import AsyncOpenAI

from .config import get_api_key
from .types import GameContext, SearchResult

# Default models
DEFAULT_MODEL = "gpt-4o-mini"
GEMINI_MODEL = "gemini-2.0-flash"


def _build_evaluation_prompt(result: SearchResult, context: GameContext | None, with_image: bool = False, query: str | None = None) -> str:
    """
    Build the evaluation prompt for the AI model.

    Args:
        result: The asset to evaluate
        context: Game context with preferences (optional)
        with_image: Whether an image will be included
        query: The original search query (critical for relevance scoring)

    Returns:
        Formatted prompt string
    """
    # Build asset description
    asset_parts = [
        f"Title: {result.title}",
        f"Description: {result.description or 'No description'}",
        f"Tags: {', '.join(result.tags) if result.tags else 'No tags'}",
        f"License: {result.license}",
        f"Format: {result.format or 'Unknown'}",
        f"Source: {result.source}",
        f"Author: {result.author}",
    ]

    if not result.is_free and result.price:
        asset_parts.append(f"Price: ${result.price}")

    asset_str = "\n".join(asset_parts)

    # Build image instruction
    image_instruction = ""
    if with_image:
        image_instruction = """
IMPORTANT: I have attached a thumbnail image of this 3D asset. Please analyze the image to assess:
- Visual style (realistic, stylized, low-poly, pixel art, etc.)
- Color palette and mood
- Quality and detail level
- Overall visual appeal and professional quality

Use the image as the PRIMARY source for visual assessment."""

    # Build query relevance section (CRITICAL for filtering irrelevant results)
    query_section = ""
    if query:
        query_section = f"""
## CRITICAL: Search Query Relevance
The user searched for: "{query}"

FIRST AND MOST IMPORTANT: Determine if this asset matches what the user searched for.
- Look at the image carefully - is this actually a "{query}"?
- Look at the title and tags - does this represent a "{query}"?

STRICT SCORING RULES FOR RELEVANCE:
- If this asset is NOT what the user searched for → Score 0-20 MAXIMUM
- A "coffee cart" is NOT a "race car" → Score below 15
- A "cardboard box" is NOT a "sword" → Score below 15
- A "drone" is NOT a "race car" → Score below 15
- Only score above 50 if the asset ACTUALLY IS what was searched for
- Partial matches (e.g., "car" when searching "race car") → Score 30-45 at most

THIS IS THE MOST IMPORTANT FACTOR. An irrelevant asset should NEVER score above 20, regardless of quality.
"""

    # If no context, use a generic vision-only prompt
    if context is None:
        prompt = f"""You are an expert game developer evaluating 3D assets.
{query_section}
## Asset to Evaluate
{asset_str}
{image_instruction}

## Evaluation Task
Analyze this 3D asset and score it from 0-100 based on:
1. **RELEVANCE TO SEARCH QUERY** (most important - if not relevant, max score is 20)
2. Visual quality and appeal
3. Professional craftsmanship
4. Technical quality indicators

Respond with ONLY a JSON object in this exact format:
{{"score": <0-100>, "reasoning": "<brief 1-2 sentence explanation - MUST mention if asset doesn't match search query>"}}

Scoring guide:
- 90-100: Excellent match for search query AND exceptional quality
- 70-89: Good match for search query AND good quality
- 50-69: Matches search query but average quality
- 30-49: Partial match or poor quality
- 0-20: Does NOT match what user searched for (regardless of quality)"""
        return prompt

    # Build context description when context is provided
    context_parts = [
        f"Game: {context.game.name}",
        f"Genre: {', '.join(context.game.genre) if context.game.genre else 'Not specified'}",
        f"Engine: {context.game.engine}",
    ]

    if context.art_style:
        if context.art_style.visual_style:
            context_parts.append(f"Visual Style: {context.art_style.visual_style}")
        if context.art_style.aesthetic_keywords:
            context_parts.append(f"Aesthetic Keywords: {', '.join(context.art_style.aesthetic_keywords)}")
        if context.art_style.reference_games:
            context_parts.append(f"Reference Games: {', '.join(context.art_style.reference_games)}")
        if context.art_style.avoid_styles:
            context_parts.append(f"Styles to AVOID: {', '.join(context.art_style.avoid_styles)}")
        # Add extra instruction for image analysis when there are style preferences
        if with_image:
            image_instruction += """
- Whether it matches or conflicts with the game's aesthetic keywords
- Whether it matches or conflicts with any avoid_styles"""

    if context.technical_requirements:
        if context.technical_requirements.max_poly_count:
            context_parts.append(f"Max Poly Count: {context.technical_requirements.max_poly_count}")
        if context.technical_requirements.preferred_3d_formats:
            context_parts.append(f"Preferred Formats: {', '.join(context.technical_requirements.preferred_3d_formats)}")

    if context.licensing:
        context_parts.append(f"Allowed Licenses: {', '.join(context.licensing.allowed_licenses)}")
        if context.licensing.require_commercial_use:
            context_parts.append("Requires: Commercial use allowed")

    context_str = "\n".join(context_parts)

    prompt = f"""You are an expert game developer evaluating whether a 3D asset is suitable for a specific game project.
{query_section}
## Game Project Context
{context_str}

## Asset to Evaluate
{asset_str}
{image_instruction}

## Evaluation Task
Score this asset from 0-100 based on how well it fits the game project. Consider IN THIS ORDER:
1. **RELEVANCE TO SEARCH QUERY** (MOST IMPORTANT - if not relevant, max score is 20!)
2. Visual style match (Does it fit the aesthetic keywords and avoid the avoid_styles?)
3. Technical compatibility (Format, engine compatibility)
4. License compatibility (Is the license allowed?)
5. Genre fit (Does it match the game's genre?)

Respond with ONLY a JSON object in this exact format:
{{"score": <0-100>, "reasoning": "<brief 1-2 sentence explanation - MUST mention if asset doesn't match search query>"}}

STRICT SCORING RULES:
- If asset does NOT match search query → Score 0-20 MAX (regardless of quality!)
- If asset shows or mentions any avoid_styles → Score below 30
- If the license is not in allowed_licenses → Score below 40
- 90-100: Perfect match for BOTH search query AND project style
- 70-89: Good match for search query with minor style issues
- 50-69: Matches search query but style not ideal
- 30-49: Partial match or significant issues
- 0-20: Does NOT match what user searched for"""

    return prompt


async def _fetch_thumbnail(url: str, timeout: float = 5.0) -> bytes | None:
    """
    Fetch thumbnail image from URL.

    Args:
        url: Image URL
        timeout: Request timeout in seconds

    Returns:
        Image bytes or None if failed
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=timeout, follow_redirects=True)
            if response.status_code == 200:
                content_type = response.headers.get("content-type", "")
                if "image" in content_type:
                    return response.content
    except Exception as e:
        print(f"Failed to fetch thumbnail: {e}", file=sys.stderr)
    return None


async def evaluate_asset_gemini(
    result: SearchResult,
    context: GameContext | None = None,
    model: str = GEMINI_MODEL,
    query: str | None = None,
) -> SearchResult:
    """
    Evaluate an asset using Gemini with vision.

    Args:
        result: The search result to evaluate
        context: Game context with preferences (optional)
        model: Gemini model to use
        query: The original search query (critical for relevance scoring)

    Returns:
        SearchResult with score and reasoning filled in
    """
    api_key = get_api_key("gemini")

    if not api_key:
        # Fall back to OpenAI or quick evaluation
        return await evaluate_asset_openai(result, context, query=query)

    try:
        # Fetch thumbnail if available
        image_data = None
        if result.thumbnail_url:
            image_data = await _fetch_thumbnail(result.thumbnail_url)

        # Build prompt
        has_image = image_data is not None
        prompt = _build_evaluation_prompt(result, context, with_image=has_image, query=query)

        # Build request for Gemini API
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

        # Build content parts
        parts = []

        if image_data:
            # Add image as base64
            image_b64 = base64.b64encode(image_data).decode("utf-8")
            parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": image_b64
                }
            })

        parts.append({"text": prompt})

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 256,
            }
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=30.0)
            response.raise_for_status()
            data = response.json()

        # Parse response
        response_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()

        # Handle markdown code blocks
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            # Remove first and last lines (```json and ```)
            response_text = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])

        result_data = json.loads(response_text)

        score = int(result_data.get("score", 50))
        score = max(0, min(100, score))
        reasoning = result_data.get("reasoning", "No reasoning provided")

        # Add indicator that vision was used
        if has_image:
            reasoning = f"[Vision] {reasoning}"

        return result.model_copy(
            update={
                "score": score,
                "reasoning": reasoning,
            }
        )

    except Exception as e:
        print(f"Gemini evaluation failed: {e}", file=sys.stderr)
        # Fall back to quick evaluation or neutral score
        if context:
            score = quick_evaluate(result, context)
            reasoning = f"Quick evaluation (Gemini error: {str(e)[:50]})"
        else:
            score = 50
            reasoning = f"Neutral score (Gemini error: {str(e)[:50]})"
        return result.model_copy(
            update={
                "score": score,
                "reasoning": reasoning,
            }
        )


async def evaluate_asset_openai(
    result: SearchResult,
    context: GameContext | None = None,
    model: str = DEFAULT_MODEL,
    query: str | None = None,
) -> SearchResult:
    """
    Evaluate an asset using OpenAI (text-only, no vision).

    Args:
        result: The search result to evaluate
        context: Game context with preferences (optional)
        model: OpenAI model to use
        query: The original search query (critical for relevance scoring)

    Returns:
        SearchResult with score and reasoning filled in
    """
    api_key = get_api_key("openai")

    if not api_key:
        # Fall back to quick evaluation or neutral score
        if context:
            score = quick_evaluate(result, context)
            reasoning = "Quick evaluation (no API key configured)"
        else:
            score = 50
            reasoning = "Neutral score (no API key configured)"
        return result.model_copy(
            update={
                "score": score,
                "reasoning": reasoning,
            }
        )

    try:
        client = AsyncOpenAI(api_key=api_key)

        prompt = _build_evaluation_prompt(result, context, with_image=False, query=query)

        response = await client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a game development asset evaluator. Respond only with valid JSON.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=200,
        )

        response_text = response.choices[0].message.content.strip()

        # Handle markdown code blocks
        if response_text.startswith("```"):
            lines = response_text.split("\n")
            response_text = "\n".join(lines[1:-1])

        data = json.loads(response_text)

        score = int(data.get("score", 50))
        score = max(0, min(100, score))  # Clamp to 0-100
        reasoning = data.get("reasoning", "No reasoning provided")

        return result.model_copy(
            update={
                "score": score,
                "reasoning": reasoning,
            }
        )

    except Exception as e:
        print(f"AI evaluation failed: {e}", file=sys.stderr)
        # Fall back to quick evaluation or neutral score
        if context:
            score = quick_evaluate(result, context)
            reasoning = f"Quick evaluation (AI error: {str(e)[:50]})"
        else:
            score = 50
            reasoning = f"Neutral score (AI error: {str(e)[:50]})"
        return result.model_copy(
            update={
                "score": score,
                "reasoning": reasoning,
            }
        )


async def evaluate_asset(
    result: SearchResult,
    context: GameContext | None = None,
    model: str = DEFAULT_MODEL,
    query: str | None = None,
) -> SearchResult:
    """
    Evaluate an asset using AI.

    Prefers Gemini with vision if API key is available, otherwise falls back to OpenAI.

    Args:
        result: The search result to evaluate
        context: Game context with preferences (optional)
        model: OpenAI model to use (ignored if using Gemini)
        query: The original search query (critical for relevance scoring)

    Returns:
        SearchResult with score and reasoning filled in
    """
    # Try Gemini first (has vision)
    gemini_key = get_api_key("gemini")
    if gemini_key:
        return await evaluate_asset_gemini(result, context, query=query)

    # Fall back to OpenAI (no vision)
    return await evaluate_asset_openai(result, context, model, query=query)


def quick_evaluate(result: SearchResult, context: GameContext) -> int:
    """
    Fast local scoring without AI.

    Args:
        result: The search result to evaluate
        context: Game context with preferences

    Returns:
        Score from 0-100
    """
    score = 50  # Start at neutral

    # Combine all text for matching
    result_text = " ".join(
        [
            result.title.lower(),
            result.description.lower(),
            " ".join(result.tags).lower(),
        ]
    )

    # Check art style match
    if context.art_style:
        # Positive: aesthetic keywords
        for keyword in context.art_style.aesthetic_keywords:
            if keyword.lower() in result_text:
                score += 8

        # Positive: visual style match
        if context.art_style.visual_style:
            if context.art_style.visual_style.lower() in result_text:
                score += 10

        # Negative: avoid styles (big penalty)
        for avoid in context.art_style.avoid_styles:
            if avoid.lower() in result_text:
                score -= 25

    # Check genre match
    for genre in context.game.genre:
        if genre.lower() in result_text:
            score += 5

    # Check license compatibility
    if context.licensing:
        license_lower = result.license.lower()
        allowed_lower = [lic.lower() for lic in context.licensing.allowed_licenses]

        license_ok = any(lic in license_lower for lic in allowed_lower)
        if license_ok:
            score += 10
        else:
            score -= 20

        # Check price
        if context.licensing.max_price_usd is not None:
            if result.price and result.price > context.licensing.max_price_usd:
                score -= 15

        # Check commercial use requirement
        if context.licensing.require_commercial_use:
            non_commercial_indicators = ["nc", "non-commercial", "noncommercial"]
            if any(nc in license_lower for nc in non_commercial_indicators):
                score -= 30

    # Check format compatibility
    if context.technical_requirements and result.format:
        format_upper = result.format.upper()
        preferred = [f.upper() for f in context.technical_requirements.preferred_3d_formats]
        if format_upper in preferred:
            score += 10
        else:
            score -= 5

    # Engine-specific bonuses
    engine = context.game.engine.lower()
    if result.format:
        format_upper = result.format.upper()
        if engine in ["unity", "unreal"]:
            if format_upper == "FBX":
                score += 5
        elif engine in ["godot", "custom"]:
            if format_upper in ["GLTF", "GLB"]:
                score += 5

    # Bonus for free assets
    if result.is_free:
        score += 5

    # Clamp score to valid range
    return max(0, min(100, score))


async def evaluate_batch(
    results: list[SearchResult],
    context: GameContext | None = None,
    use_ai: bool = True,
    query: str | None = None,
) -> list[SearchResult]:
    """
    Evaluate a batch of assets.

    Args:
        results: List of search results to evaluate
        context: Game context with preferences (optional)
        use_ai: Whether to use AI evaluation (falls back to quick if False)
        query: The original search query (critical for relevance scoring)

    Returns:
        List of evaluated SearchResults
    """
    import asyncio

    if use_ai:
        tasks = [evaluate_asset(result, context, query=query) for result in results]
        return await asyncio.gather(*tasks)
    else:
        if context:
            return [
                result.model_copy(
                    update={
                        "score": quick_evaluate(result, context),
                        "reasoning": "Quick evaluation",
                    }
                )
                for result in results
            ]
        else:
            return [
                result.model_copy(
                    update={
                        "score": 50,
                        "reasoning": "Neutral score (no context)",
                    }
                )
                for result in results
            ]
