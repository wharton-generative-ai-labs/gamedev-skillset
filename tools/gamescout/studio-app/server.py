"""GameScout Studio — Backend server with Claude AI integration."""

import os
import json
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from anthropic import Anthropic

app = FastAPI(title="GameScout Studio", version="1.0.0")

# Claude client — reads ANTHROPIC_API_KEY from env
client = Anthropic()

SYSTEM_PROMPT = """You are a creative game designer AI. You help users design video games by suggesting creative, coherent, and FUN game concepts.

RULES:
- Always respond with valid JSON matching the requested schema exactly
- Be creative and specific — avoid generic suggestions
- All choices should reinforce each other (art style matches genre, audio matches aesthetic, scope is achievable)
- When filling in a single field, consider the existing context to make a coherent choice
- For game descriptions, write 1-2 vivid sentences that capture the core fantasy
- For aesthetic keywords, pick 4-5 evocative words
- Never repeat the same suggestion twice in a session"""


@app.post("/api/ai-decide-all")
async def ai_decide_all():
    """Generate a complete, creative game concept from scratch."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": """Generate a complete, creative, FUN game concept. Be imaginative — don't just pick safe defaults.

Return JSON with EXACTLY these fields:
{
  "description": "1-2 vivid sentences describing the game",
  "genre": ["primary genre", "optional secondary"],
  "dimension": "2D" or "3D" or "2.5D",
  "camera": "Side-scrolling" or "Top-down" or "Third-person" or "First-person" or "Isometric",
  "mechanics": "mechanic 1, mechanic 2, mechanic 3",
  "winCondition": "Reach end of level" or "Survive as long as possible" or "Defeat final boss" or "Score-based" or "Puzzle completion",
  "artStyle": "pixel-art" or "low-poly" or "stylized-3d" or "realistic" or "hand-drawn" or "voxel" or "minimalist" or "anime",
  "palette": "vibrant" or "dark" or "pastel" or "neon" or "warm" or "cool",
  "aestheticKeywords": "keyword1, keyword2, keyword3, keyword4, keyword5",
  "referenceGames": "Game1, Game2, Game3",
  "avoidStyles": "style1, style2",
  "musicGenre": ["genre1", "genre2"],
  "musicMood": ["mood1", "mood2"],
  "sfxStyle": "Realistic" or "Retro" or "Cartoony" or "Minimal" or "Crunchy",
  "pipeline": "URP",
  "platform": "PC",
  "perfTarget": "Low" or "Medium" or "High",
  "scope": "Minimal" or "Small" or "Medium"
}

Valid genre values: Platformer, RPG, Shooter, Puzzle, Racing, Strategy, Tower Defense, Roguelike, Sandbox, Simulation
Valid musicGenre values: Orchestral, Chiptune, Electronic, Ambient, Rock, Jazz, Lo-fi, Acoustic, Cinematic
Valid musicMood values: Epic, Calm, Tense, Happy, Mysterious, Melancholic, Energetic

Return ONLY the JSON object, no markdown formatting."""
        }]
    )

    try:
        text = response.content[0].text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        data = json.loads(text)
        return JSONResponse(data)
    except (json.JSONDecodeError, IndexError) as e:
        return JSONResponse({"error": f"Failed to parse AI response: {str(e)}", "raw": response.content[0].text}, status_code=500)


@app.post("/api/ai-decide-field")
async def ai_decide_field(request: Request):
    """Generate a contextual suggestion for a single field based on existing context."""
    body = await request.json()
    field = body.get("field", "")
    context = body.get("context", {})

    # Build context description from what user has filled
    context_parts = []
    if context.get("description"):
        context_parts.append(f"Game description: {context['description']}")
    if context.get("genre"):
        context_parts.append(f"Genre: {', '.join(context['genre']) if isinstance(context['genre'], list) else context['genre']}")
    if context.get("dimension"):
        context_parts.append(f"Dimension: {context['dimension']}")
    if context.get("camera"):
        context_parts.append(f"Camera: {context['camera']}")
    if context.get("mechanics"):
        context_parts.append(f"Core mechanics: {context['mechanics']}")
    if context.get("winCondition"):
        context_parts.append(f"Win condition: {context['winCondition']}")
    if context.get("artStyle"):
        context_parts.append(f"Art style: {context['artStyle']}")
    if context.get("palette"):
        context_parts.append(f"Color palette: {context['palette']}")
    if context.get("aestheticKeywords"):
        context_parts.append(f"Aesthetic: {context['aestheticKeywords']}")
    if context.get("referenceGames"):
        context_parts.append(f"Reference games: {context['referenceGames']}")
    if context.get("musicGenre"):
        genres = context['musicGenre']
        if isinstance(genres, list):
            context_parts.append(f"Music genre: {', '.join(genres)}")
    if context.get("musicMood"):
        moods = context['musicMood']
        if isinstance(moods, list):
            context_parts.append(f"Music mood: {', '.join(moods)}")

    context_str = "\n".join(context_parts) if context_parts else "No context yet — be creative!"

    field_instructions = {
        "description": 'Write a 1-2 sentence game description. Return JSON: {"value": "your description"}',
        "genre": 'Pick 1-2 genres from: Platformer, RPG, Shooter, Puzzle, Racing, Strategy, Tower Defense, Roguelike, Sandbox, Simulation. You may also suggest a custom genre. Return JSON: {"value": ["genre1", "genre2"]}',
        "dimension": 'Pick one: "2D", "3D", or "2.5D". Return JSON: {"value": "your pick"}',
        "camera": 'Pick one: "Side-scrolling", "Top-down", "Third-person", "First-person", "Isometric". Return JSON: {"value": "your pick"}',
        "mechanics": 'Suggest 2-3 core gameplay mechanics as a comma-separated string. Return JSON: {"value": "mechanic1, mechanic2, mechanic3"}',
        "winCondition": 'Pick one: "Reach end of level", "Survive as long as possible", "Defeat final boss", "Score-based", "Puzzle completion". Return JSON: {"value": "your pick"}',
        "artStyle": 'Pick one: "pixel-art", "low-poly", "stylized-3d", "realistic", "hand-drawn", "voxel", "minimalist", "anime". You may also suggest a custom style. Return JSON: {"value": "your pick"}',
        "palette": 'Pick one: "vibrant", "dark", "pastel", "neon", "warm", "cool". You may also suggest a custom palette. Return JSON: {"value": "your pick"}',
        "aestheticKeywords": 'Suggest 4-5 aesthetic/vibe keywords as a comma-separated string. Return JSON: {"value": "keyword1, keyword2, keyword3, keyword4, keyword5"}',
        "referenceGames": 'Suggest 2-3 reference games with a similar feel. Return JSON: {"value": "Game1, Game2, Game3"}',
        "avoidStyles": 'Suggest 2-3 visual styles to avoid for coherence. Return JSON: {"value": "style1, style2, style3"}',
        "musicGenre": 'Pick 1-2 from: Orchestral, Chiptune, Electronic, Ambient, Rock, Jazz, Lo-fi, Acoustic, Cinematic. Return JSON: {"value": ["genre1", "genre2"]}',
        "musicMood": 'Pick 1-2 from: Epic, Calm, Tense, Happy, Mysterious, Melancholic, Energetic. Return JSON: {"value": ["mood1", "mood2"]}',
        "sfxStyle": 'Pick one: "Realistic", "Retro", "Cartoony", "Minimal", "Crunchy". Return JSON: {"value": "your pick"}',
    }

    instruction = field_instructions.get(field, f'Suggest a value for the field "{field}". Return JSON: {{"value": "your suggestion"}}')

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"""Given this game context:
{context_str}

{instruction}

Make your suggestion coherent with the existing context. Return ONLY the JSON object, no markdown."""
        }]
    )

    try:
        text = response.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]
        data = json.loads(text)
        return JSONResponse(data)
    except (json.JSONDecodeError, IndexError) as e:
        return JSONResponse({"error": f"Failed to parse AI response: {str(e)}", "raw": response.content[0].text}, status_code=500)


# Serve static files
app.mount("/", StaticFiles(directory=".", html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 60)
    print("  GameScout Studio")
    print("=" * 60)
    print(f"\n  Open: http://localhost:8421\n")
    print("=" * 60 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8421)
