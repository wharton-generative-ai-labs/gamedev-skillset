# Texture prompt templates (image_gen_tool)

Canonical prompt shapes for Loop 4 texture gen. Don't re-derive per session — the brick breaker AbyssalOcean retrospective converged on these after multiple failed attempts. See memory entry `feedback_uv_baked_albedo_template.md` for the back-story.

**Hard rule before launching ANY of these:** pipe the prompt body through `~/.claude/tools/prompt-linter.ps1` first. Internal double-quotes break PowerShell native-exe arg escaping. Switch to single quotes or backtick-escapes.

**Hard rule when iterating on these templates:** test on the HARDEST asset first (highest UV-island count, most heterogeneous regions). Simplest-first gives false-positives.

---

## UV-baked albedo (per-kind brick / prop with custom UV layout)

References passed to image-gen in order:
1. Locked palette swatch (k-means'd from moodboard)
2. UV combined layout (the canonical island reference)
3. View hero (rendered 3/4 view of the mesh)
4. View top (rendered top-down view of the mesh)

Prompt body shape:

```
Albedo texture for <KIND_NAME>. Reference 1 = locked palette swatch — use ONLY these colors. Reference 2 = UV combined layout — MUST MATCH THE UV LAYOUT exactly. References 3-4 = mesh views for context.

Aesthetic identity: <one-sentence persona from per-kind aesthetic memory: "armored", "fragile", "explosive", etc.>

Per-island appearance:
- Island 1 (<role>): <color + surface description>
- Island 2 (<role>): <color + surface description>
- ...

Style notes from moodboard: <2-3 sentences of style — surface treatment, weathering, level of detail>.

Output: <RES> px albedo PNG. UV layout MUST MATCH reference 2. No 3D rendering, no lighting, no shadows baked in.

MUST MATCH THE UV LAYOUT.
```

Key features:
- "MUST MATCH THE UV LAYOUT" appears twice (once early, once as closer) — the model retains the constraint better with double anchoring.
- Per-island enumeration forces the model to think about layout rather than blob colors.
- Style notes come from the moodboard summary, not invented per gen.

The shouty `CRITICAL!/STRICTLY!` pattern from the original Awadh session was REPLACED by this cleaner version after user pushback. The cleaner version landed first-try on Iron (22 islands) and ChainPair (heterogeneous islands). Don't revert to the shouty pattern.

---

## Surface albedo (simpler — floor, wall, sky, ball, paddle)

References:
1. Locked palette swatch
2. Moodboard

Prompt body:

```
Albedo texture for <SURFACE_NAME>. Reference 1 = locked palette. Reference 2 = moodboard for style anchor.

<SURFACE-SPECIFIC PROMPT FROM LLM SPEC> — typically 1-2 sentences from the theme spec.

Style: <surface treatment — e.g., "brushed steel with subtle cyan-edge LED strips", "neon-octagon arena tile">.

Output: <RES> px seamless tileable albedo PNG. Palette-locked.
```

Shorter than per-kind brick because:
- No UV layout to honor (surfaces typically use tiling, not UV-unwrapped projection)
- Less heterogeneity per surface

---

## Downstream maps (normal / roughness / metallic / emission)

References: ONE ref = the surface's own albedo. Optionally + moodboard for roughness only.

Prompt bodies — DELIBERATELY TERSE (the retro found long prompts produce noisier output):

### Normal (1 ref = albedo)
```
Tangent-space normal map for <SURFACE>. Reference = the albedo. Blue-dominant (RGB ~ 0.5/0.5/1.0). Encode surface detail visible in the albedo as height variation. No color, no lighting.
```

### Roughness (1-2 refs = albedo + moodboard)
```
Roughness map for <SURFACE>. Grayscale. Bright = rough/matte (0.7-0.95), dark = smooth/glossy (0.1-0.3). Reference = the albedo. <SURFACE-SPECIFIC ROUGHNESS NOTES — e.g., "metal panels glossy, rust patches rough, LED strips smooth">.
```

### Metallic (1 ref = albedo)
```
Metallic mask for <SURFACE>. Grayscale. Bright = metal (~1.0), dark = non-metal (~0.0). <PER-SURFACE: "Metal plates: white. LED strips, glass, rubber, fabric: black."> No grays except at material transitions.
```

### Emission (1 ref = albedo)
```
Emission map for <SURFACE>. Black background. Bright = self-illuminating (LED strips, glowing fuses, neon edges). Black = inert. <PER-KIND: "Bomb fuse tip glows hot orange." / "Iron rivets glow faint red.">. Intensity controlled separately via HDR tint multiplier (~<INTENSITY>×).
```

Cost note: simplified downstream prompts (1-ref, terse) cut per-brick cost from ~$0.30 (5 gens) to ~$0.24 (4 gens) in the AbyssalOcean session. ~20% savings.

---

## Fallback per-kind aesthetic prompts (when LLM omits texturePrompt)

If the LLM theme spec doesn't emit a per-kind `texturePrompt`, synthesize from the kind's theme-independent identity (memory: `feedback_per_kind_gameplay_aesthetic.md`):

| Kind | Fallback identity |
|---|---|
| Iron | armored heavy plates, dense visible rivets, hint of red warning glow |
| Glass | translucent thin panel, fracture-line hints, fragile read |
| Bomb | dark explosive core, glowing fuse, dangerous-looking surface |
| Rubber | soft matte pillow-like surface, slight glossy highlights, wobbly read |
| Anchor | inert stone surface, weathered/rough silhouette, NO emission |
| ChainPair | linked-pair magenta/purple connection, paired read, identity from chain hardware |

Then layer the active theme's palette + style notes on top via the standard UV-baked albedo template.

---

## When a template fails — promote to memory

If you find a new template shape that works first-try on a hard asset:

1. Save the template as a memory entry IMMEDIATELY (Op Rule 17).
2. Update this file with the new template.
3. Note in PLAN under `## Loop 4 Decisions` that the template iteration converged.

If a template starts failing on new themes, add a new section here — don't replace the existing template, additive only. Old themes may rely on the old template's quirks.
