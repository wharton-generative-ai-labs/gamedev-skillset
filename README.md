# claude-gamedev-skills

**Version 1.0.0** · [Changelog](CHANGELOG.md)

A set of skills, agents and tools, along with a fully directed game-development pipeline for [Claude Code](https://claude.com/claude-code), made to make game development easier. One skill runs the main pipeline: **make-game**, supported by focused art-pipeline skills, a small agent roster, and video-review tooling. The pipeline, each of its skills and agents, and tools, were constantly improved upon using iterations on multiple games over varying genres. This repo also contains a list of lessons learned from these AI game development sessions for any future use of these skills to be streamlined.

![The make-game pipeline: six gated loops](docs/images/main-pipeline.png)

## Contents

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Review modes](#review-modes)
- [How the skills work together](#how-the-skills-work-together)
- [What's inside](#whats-inside)
  - [Skills](#skills-skills)
  - [Agents](#agents-agents)
  - [Tools](#tools-tools)
  - [Docs](#docs-docs)
- [Optional: GameScout found-asset tools](#optional-gamescout-found-asset-tools)
- [Troubleshooting](#troubleshooting)

## Features

- **Complete games by default** — the pipeline ships menus, settings, pause, progression and persistence, not a bare arena.
- **Feel first** — mechanics are locked in graybox through playtest questionnaires before any art exists.
- **Six gated loops** — Vision → Graybox Feel → Content + Game Shell → Visuals → Juice + Audio → Broken-Check + Handoff; each exits only on explicit signoff.
- **Human or AI playtesting** — you answer questionnaires, or an AI panel watches recorded gameplay and answers them with frame-cited observations.
- **Generated assets** — AI textures aligned to UV layouts (with verification), procedural audio, Blender-built models via dedicated skills.
- **Headless Unity** — builds run through Unity's CLI in batch mode; the editor never needs to be open.
- **Web games too** — vanilla HTML/CSS/JS projects run through the same loops with no extra setup.

## Prerequisites

| Requirement | Needed for | Notes |
|---|---|---|
| [Claude Code](https://claude.com/claude-code) | everything | subagents (the Agent/Task tool) must be available |
| Python 3.11+ | image generation, video tooling | `pip` for installing the bundled CLI |
| Unity | Unity games only | URP projects are what the checklists cover; editor never needs to be open |
| Blender + Blender MCP server | custom 3D assets (optional) | used by the 3d-modelling / uv-unwrapping / texturing skills |
| `ffmpeg` | video review fallback (optional) | only needed when running without a Gemini key |

Everything degrades gracefully: no Gemini key → frame-based review; no Blender → primitives + generated textures; no recording → screenshots-only degraded mode (explicitly opted into).

## Installation

Copy the three folders into your Claude Code home directory (`~/.claude/`):

### 🪟 Windows (PowerShell)

```powershell
Copy-Item skills\*  "$HOME\.claude\skills\"  -Recurse
Copy-Item agents\*  "$HOME\.claude\agents\"  -Recurse
Copy-Item tools\*   "$HOME\.claude\tools\"
```

### 🍎 macOS / 🐧 Linux

```bash
cp -r skills/* ~/.claude/skills/
cp -r agents/* ~/.claude/agents/
cp -r tools/*  ~/.claude/tools/
```

Then install the bundled AI image-generation CLI (used for textures, moodboards, and sprites):

```bash
pip install -e tools/image-gen
```

Verify the install:

```bash
python -m image_gen_tool --help
```

## Configuration

One Gemini key powers both AI features: image generation (`image-gen`'s default provider) and native playtest-video analysis (ai-review mode). Get a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey).

| Variable | Required | Used by | Purpose |
|---|---|---|---|
| `GEMINI_API_KEY` | recommended | image-gen, video analysis | default image provider + native video understanding |
| `OPENAI_API_KEY` | optional | image-gen | only for `--provider gpt-image-2` |
| `ANTHROPIC_API_KEY` | optional | GameScout Studio GUI | the concept-stage web app's AI-fill buttons |

Set the key in your environment:

```powershell
# Windows — persists across sessions (restart the terminal afterwards)
setx GEMINI_API_KEY "your-key"
```

```bash
# macOS / Linux — add to ~/.bashrc or ~/.zshrc to persist
export GEMINI_API_KEY="your-key"
```

Or store keys in a config file instead (checked whenever the env var is unset) — create `~/.gamescout/config.yaml`:

```yaml
api_keys:
  gemini: your-key
  openai: your-key
```

Every tool resolves keys in the same order: environment variable first, then the config file.

## Usage

Open Claude Code in an empty project folder and say:

> **make me a game**

The pipeline interviews you (concept, references, scope, review mode), then works through the six loops. After every build slice it puts the game in front of a judge — you, or an AI panel — translates the answers into ranked changes, and iterates until the loop's gate passes. Human-facing qualities (cursor lock, mouse sensitivity, readability, felt difficulty) are never self-certified by bots: a Human-Path checklist reserves them for you.

### Review modes

Chosen once during Loop 1 (Vision):

| You want… | Mode |
|---|---|
| To playtest each iteration yourself and answer short questionnaires | **human-only** (default) |
| To play while an AI panel reviews your recorded gameplay and drives iteration | **ai-review** |
| Both — your answers drive changes, the panel's verdict is logged for calibration | **shadow** |
| No human in the loop at all; panels sign off provisionally | **pure-autonomous** |

## How the skills work together

The art pipeline is three narrow skills orchestrated by one agent — modeling, unwrapping, and texturing with an internal generate-inspect loop:

![Three skills in tandem: modelling, unwrapping, texturing with verification](docs/images/skills-in-tandem.png)

Every asset in this figure was produced by the pipeline itself: the barrel was modeled in Blender, unwrapped, island-mapped, textured by the image generator against that map, verified, and rendered with the full PBR set.

## What's inside

### Skills (`skills/`)

| Skill | What it does |
|---|---|
| **make-game** | The pipeline. Six loops: Vision → Graybox Feel → Content + Game Shell → Visuals → Juice + Audio → Broken-Check + Handoff. Each loop iterates on a build-slice → playtest questionnaire → ranked-changes cycle and exits only on explicit signoff. Supports four review modes: human-only, ai-review (AI panels watch your playtest video), shadow (both, for calibration), and pure-autonomous. |
| **texturing** | AI-generated PBR maps (albedo/roughness/normal/AO/metallic) that actually align to UVs: per-map-type rules, the island-ID + multi-ref workflow, when to skip AI for solid colors. |
| **uv-unwrapping** | UV island detection/classification, layout export, and rules for proper seam placement and unwrapping. |
| **3d-modelling** | Low-poly game-asset topology in Blender: Box+Mirror over booleans, T-junction/mirror-seam traps, transform_apply gotchas. |
| **unity-dev-principles** | Unity coding rules and project conventions the pipeline assumes. |

### Agents (`agents/`)

- **questionnaire** — the heart of the loop: generates context-aware playtest questionnaires, maps answers to concrete parameter changes, routes between human/AI review modes.
- **playtest-reviewer** / **game-designer-panel** / **simulated-player** — the AI review panel. Persona-conditioned reviewers that watch playtest footage (frame-cited observations; game-designer-panel cites formal frameworks like MDA, Flow, Schell's Lenses, Game Feel).
- **broken-check** — pre-handoff binary smoke check.
- **game-developer / web-game-developer / tech-artist / level-designer** — builders the lead can delegate to.
- **texture-generator** — shells out to the bundled `image-gen` CLI for textures, character sprites, and sprite sheets.
- **creative-director / systems-designer / player-advocate / adversarial-tester** — persona specs used by the review panels (and available for ad-hoc design advice).
- **gamescout / preproduction / asset-verifier / asset-downloader** — *optional* found-asset pipeline (search → evaluate → registry → download → verify); only used when a project chooses curated assets over generated ones. See [tools/gamescout/README.md](tools/gamescout/README.md).
- **lessons/** — retro-derived lessons per persona, baked in from real projects. Keep these; the panels read them.

### Tools (`tools/`)

- **image-gen/** — installable Python package (`pip install -e tools/image-gen`) exposing `image-gen` / `python -m image_gen_tool`: AI texture, character-sprite, and sprite-sheet generation with reference-image support and `.gamescout.yaml` art-style prompt enhancement. This is what the texturing skill and Loop 4 call. See its own README.
- **video_prep.py** — turns a playtest recording into a review manifest: Gemini-native video analysis when `GEMINI_API_KEY` is set (event timeline + key frames), ffmpeg frame extraction + optional Whisper transcript otherwise.
- **gemini_video_analyze.py / gemini_directed_review.py** — the Gemini ingest + per-persona directed-lens layer.
- **verify_albedo.py** — UV-baked albedo verification gate (Loop 4).
- **ThemePostProc.py / prompt-linter.ps1** — theming post-process + texture-prompt lint.
- **gemini_analyzer_gui.py** — optional GUI for browsing Gemini analyses.

### Docs (`docs/`)

- **GAME-LESSONS.md** — the cross-project retrospective that shaped the pipeline's current rules (why the shell is structure not polish, why bots can't validate the human path, why world state beats state variables).
- **GAME-PIPELINE-METHODS.md** — build-engine comparison; why pure Unity CLI batch (`-batchmode -executeMethod` + a self-playing build + screenshots-as-vision) is the recommended backbone.

## Optional: GameScout found-asset tools

The pipeline generates its assets by default, but `tools/gamescout/` ships the earlier found-asset system: a vision-based evaluator library that scores online assets (music, SFX, 3D, 2D, plugins) against your game's declared art direction before downloading, plus the GameScout Studio concept-stage web GUI. Still the right answer when you want real music or curated sound packs.

```bash
pip install -e tools/gamescout/core          # evaluation library
pip install fastapi uvicorn anthropic        # Studio GUI dependencies
python tools/gamescout/studio-app/server.py  # → http://localhost:8421
```

See [tools/gamescout/README.md](tools/gamescout/README.md) for details and for when found assets beat generated ones.

## Troubleshooting

- **`python -m image_gen_tool` says "No module named image_gen_tool"** — the editable install went into a different Python than the one on your PATH (common with multiple Pythons/venvs). Re-run `python -m pip install -e tools/image-gen` using the same `python` you invoke the tool with.
- **Image or video calls fail with an auth error** — no key found. Check `GEMINI_API_KEY` in the current terminal (`echo $env:GEMINI_API_KEY` / `echo $GEMINI_API_KEY`) or add it to `~/.gamescout/config.yaml`. New `setx` values only appear in *new* terminals.
- **Video review silently used frame extraction instead of Gemini** — that's the designed fallback. Check the manifest's `gemini_mode` field; if `false`, the Gemini call failed or no key was set.
- **Unity game shows a black screen in captures** — almost always a script compile error, not a rendering problem. Check the compiler log before touching cameras or lights.
- **GameScout Studio's "AI decide" buttons error** — the Studio GUI calls the Anthropic API; set `ANTHROPIC_API_KEY` before launching `server.py`. The rest of the UI works without it.
- **Blender skills fail with "tool not available"** — the Blender MCP server isn't connected, or Blender isn't running with the addon enabled. The pipeline continues with primitives + generated textures.
