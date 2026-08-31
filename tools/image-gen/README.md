# image-gen-tool

AI image generation for game development. This is the CLI the `texturing` skill and make-game's Loop 4 (Visuals) call for AI textures, moodboards, character sprites, and sprite sheets. Standalone package — no other dependencies from this repo.

Three subcommands:

- **`texture`** — generic "prompt + zero or more reference images → one image." Textures, PBR maps, concept art, UV-locked repaints, moodboards. What the references *mean* is up to you — encode it in the prompt.
- **`character`** — single transparent-background character sprite.
- **`sheet`** — sprite sheet of an animation from a character image.

## Installation

```bash
pip install -e path/to/claude-gamedev-skills/tools/image-gen
```

Installs the `image-gen` command and the `image_gen_tool` module (`python -m image_gen_tool` also works).

## API keys

```powershell
# Gemini (default provider)
$env:GEMINI_API_KEY = "your-key"
# OpenAI (only needed for --provider gpt-image-2)
$env:OPENAI_API_KEY = "your-key"
```

Or persist keys in `~/.gamescout/config.yaml`:

```yaml
api_keys:
  gemini: your-key
  openai: your-key
```

## Providers

| Key | Model | Supports refs? |
|---|---|---|
| `nano-banana-pro` (default) | `gemini-3-pro-image-preview` | yes |
| `nano-banana` | `gemini-2.5-flash-image` | yes |
| `gpt-image-2` | OpenAI `gpt-image-1` | yes |

All three accept text + reference images via the same `--ref` flag.

## `texture` examples

```powershell
# Plain text-to-image
image-gen texture "wood planks, top-down tileable"

# UV-locked repaint (single reference)
image-gen texture "candy-world repaint of this UV layout, keep islands locked, strip any labels" `
  --ref uv_layout.png

# Multiple references — sent to the model in order, after the prompt.
# The caller decides what each one means (view render, UV layout, style ref, mask):
image-gen texture "PBR diffuse for this truck body, flat colors, no baked shadows" `
  --ref view_front.png --ref view_side.png --ref uv_layout.png

# Pick a provider
image-gen texture "..." --ref uv.png --provider gpt-image-2
```

## CLI options (`texture`)

```
Usage: image-gen texture [OPTIONS] PROMPT

Options:
  --ref FILE                  Reference image (repeatable). Sent to the
                              model after the prompt, in the order given.
  -p, --provider [nano-banana|nano-banana-pro|gpt-image-2]
                              Default: nano-banana-pro
  -c, --context PATH          Path to project with .gamescout.yaml
                              (for art-style enhancement)
  -s, --size TEXT             Image size (default: 1024x1024)
  -o, --output PATH           Output directory (default: ./generated/)
  --no-enhance                Disable art-style enhancement
  --output-format [json|text] Output format (default: text)
```

## Python API

```python
import asyncio
from pathlib import Path
from image_gen_tool import generate

async def main():
    result = await generate(
        prompt="candy-world repaint of this UV layout, keep islands locked",
        ref_images=[Path("uv_layout.png")],
        provider="nano-banana-pro",
        size="1024x1024",
    )
    print(result.file_path)

asyncio.run(main())
```

`ref_images` is optional. Pass `None` or `[]` for plain text-to-image.

## Prompt enhancement

When a `.gamescout.yaml` project-context file is provided via `--context`, the prompt is enhanced with the project's art style (`visual_style`, `aesthetic_keywords`, `color_palette`, `reference_games`) before being sent to the model. Disable with `--no-enhance`. (`.gamescout.yaml` is the game-context format the make-game pipeline writes; the loader is vendored in `image_gen_tool/core/`.)

## License

MIT
