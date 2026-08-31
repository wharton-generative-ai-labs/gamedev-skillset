# GameScout (optional) — found-asset discovery & evaluation

The make-game pipeline defaults to **generated** assets (the `image-gen` tool, procedural shaders, Blender). GameScout is the earlier, complementary system for **finding** free assets online — music, SFX, 3D models, 2D sprites, plugins, repositories — and, critically, for *judging* whether a found asset actually fits your game before you download it. Install it if your project wants curated assets (real music, licensed sound packs, off-the-shelf models) instead of, or alongside, generated ones.

## What's here

### `core/` — evaluation library (`gamescout-core`)

The "see & reason" layer. Given a search result (title, tags, license, thumbnail) and your project's `.gamescout.yaml` context, a vision model scores the asset 0–100:

1. **Query relevance first, and it's a hard cap** — an asset that isn't what you searched for can never score above 20, no matter how beautiful. (A coffee cart is not a race car.)
2. **Style fit** — the thumbnail is analyzed against your `visual_style`, `aesthetic_keywords`, `reference_games`, and `avoid_styles`.
3. **Technical fit** — poly-count limits, preferred formats.
4. **License fit** — scored against your allowed-license list (CC0/CC-BY/MIT/…) and commercial-use requirement.

Also provides the `.gamescout.yaml` loader, API-key config, and a caching async HTTP client.

```bash
pip install -e tools/gamescout/core
```

Uses `gpt-4o-mini` or Gemini for vision scoring — needs `OPENAI_API_KEY` or `GEMINI_API_KEY` (same key setup as the main README).

### `studio-app/` — GameScout Studio (web GUI)

A small FastAPI + browser app for the concept stage: an interview form where every field has an AI-fill option ("AI decide all" generates a complete coherent concept — genre, camera, mechanics, art style, palette, reference games). Writes the `.gamescout.yaml` the rest of the toolchain consumes.

```bash
pip install fastapi uvicorn anthropic
# needs ANTHROPIC_API_KEY in env
cd tools/gamescout/studio-app
python server.py     # → http://localhost:8421
```

### The asset-pipeline agents (in `agents/`)

Four agents in this repo's `agents/` folder drive the found-asset workflow from Claude Code. They're optional — the make-game pipeline never requires them — copy them with the rest of `agents/` and they activate only when a project chooses curated assets:

- **gamescout** — multi-source search (OpenGameArt, Kenney, Freesound, Incompetech, Sketchfab, GitHub, Unity Asset Store) for one asset type at a time.
- **preproduction** — reads the GDD, builds an asset plan, launches gamescout agents in parallel, compiles `ASSET_REGISTRY.md`.
- **asset-verifier** — validates registry URLs, downloaded files, and licenses.
- **asset-downloader** — batch-downloads registry entries (PowerShell/git sources).

## Found vs. generated — when to use which

| | Found (GameScout) | Generated (`image-gen`, procedural) |
|---|---|---|
| Style cohesion | Hit-or-miss; evaluator filters but can't restyle | High — one moodboard drives every texture |
| Music / long audio | **Strong** — real compositions | Weak — procedural synth only |
| Reliability | Downloads are the flakiest pipeline stage | Fully local + API, no scraping |
| Licensing | Must track per-asset | Not an issue |
| 3D models | Good for common props | Needs Blender skills for custom meshes |

The pipeline's history (see `docs/GAME-LESSONS.md`) moved from found → generated for visual assets, while curated audio (Freesound et al.) remains a legitimate Loop-5 choice.
