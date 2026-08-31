---
name: texturing
description: Texturing game meshes via AI image generation (image_gen_tool with --ref) and/or Blender procedural shaders. Use when generating PBR maps (albedo/roughness/normal/AO/metallic) for a mesh after it's been unwrapped. Covers per-map-type rules learned the hard way, the island-ID + multi-ref pipeline that actually aligns to UVs, and when to skip AI for solid-color parts.
---

# Texturing

For game meshes after UV unwrapping. Uses `image_gen_tool` (Gemini nano-banana-pro) for AI-generated maps and Blender shader nodes for procedural/hand-built materials.

## When to use

- A mesh has been UV-unwrapped and needs PBR maps (albedo / roughness / normal / AO / metallic).
- You are deciding between AI-generated, procedural, or plain-color materials for a part.
- A generated texture needs verifying against its island layout before wiring into a material.

Comes last in the art chain: 3d-modelling -> uv-unwrapping -> **texturing**. If the mesh has no UVs yet, run the uv-unwrapping skill first.
## Pick the right path per part

Decide first — don't generate AI for everything by reflex:

- **Solid-color or simple-pattern part** (sprinkles, bumpers, headlight lens, simple stick): just hand-build a Principled BSDF with a color + roughness. Cheaper, faster, identical quality. No AI needed.
- **Mesh with patterned content that follows the UV** (vehicle body with stripes/decals, candy wheel with swirl cap, lollipop ball): use the full AI pipeline below.
- **Tileable surface material** (wood, metal, dirt): use `image_gen_tool texture` with NO refs and a "seamless tileable" prompt. The UV doesn't matter — you'll set the material UV scale on the BSDF side.

## The AI pipeline (validated on multiple parts of a stylized truck)

Per target mesh:

### 1. Prep reference assets

Build these BEFORE generating any texture. See `uv-unwrapping` skill for island detection + classification.

- **Island-ID texture** at the target resolution (1024² is fine): rasterize all faces with per-island color (golden-angle hue: `h = (i * 0.6180339887) % 1.0`, vary S/V by parity) via GPU offscreen + `SMOOTH_COLOR` shader. Background outside islands = dark gray `#1A1A1A`. Add small `blf` text labels with island ID + 1-2 word descriptor (`cab L`, `box R`, `top`, etc.), adaptive font sizing — fit inside island bbox at 85%; skip text on islands too small.
- **Reference renders of the mesh** with that island-ID texture applied via an unlit Emission shader (so colors render exactly as the texture, no shading). Hide all other meshes; `film_transparent=True`; 1024×1024. Render a mix of perspective + ortho — typical good set: 1 hero 3/4 perspective + 1 opposite 3/4 + 1 ortho side + 1 ortho top. Don't render all 6 orthographic axes — overkill.

These two artifacts are what give the AI a clue about which UV island ends up where on the mesh.

### 2. Generate the albedo

```
python -m image_gen_tool texture "<prompt>" \
  --ref <island_id.png> \
  --ref <hero_3q.png> \
  --ref <opposite_3q.png> \
  --ref <side_ortho.png> \
  --ref <top_ortho.png> \
  -o <out_dir> --no-enhance -s 1024x1024
```

Default model: `nano-banana-pro`. Cost ~$0.06 per generation.

**The prompt must include three non-negotiables:**

1. "The colors and labels in Reference 1 are markers ONLY. Do NOT include them in output."
2. "Preserve island silhouettes pixel-exact. Areas outside islands stay solid dark gray (`#1A1A1A`)."
3. **"FLAT-LIT with NO baked-in lighting, NO highlights, NO white specular glints, NO drop shadows, NO airbrush gradients within color regions. Solid flat colors with crisp hard edges. Roughness and normals are separate maps — do NOT bake shine into this one."**

Skip rule 3 and the model paints glossy highlights into the albedo that double-up with PBR lighting and look wrong. **This is the most common failure mode** — say "no highlights" loudly in every albedo prompt.

If the result is good visually but signs/decals landed on the wrong islands, see "Surgical composite fix" below.

### 3. Generate the roughness

```
python -m image_gen_tool texture "<prompt>" \
  --ref <new_albedo.png> \
  --ref <island_id.png> \
  -o <out_dir> --no-enhance -s 1024x1024
```

Two refs: the new albedo (for alignment) + the island ID texture (for boundaries).

Prompt is straightforward: "Grayscale roughness aligned pixel-perfect with this albedo. Painted body ~0.6, smooth panels ~0.4, worn edges darker. Outside islands ~0.5. Grayscale R=G=B, no color, no text."

### 4. Generate the normal map — SINGLE REF

```
python -m image_gen_tool texture "<short_prompt>" \
  --ref <new_albedo.png> \
  -o <out_dir> --no-enhance -s 1024x1024
```

**Use ONE ref, just the albedo. Counter-intuitive but consistent.** Prompt template:

> Convert this albedo to a tangent-space normal map. Preserve silhouettes pixel-exact. Output is dominantly RGB(128,128,255) — neutral blue-purple — with thin teal-green and pink edge highlights only along feature borders (island silhouettes, color region boundaries). Output 1024×1024. No text, no labels.

Detailed PBR jargon prompts FAIL — the model pattern-matches "this is what a normal map looks like" and invents a clean fresh panel layout instead of preserving spatial structure. Keep the prompt short and concrete.

If the model still invents a fresh layout (it happens), try again with the same single-ref + short prompt; the failure rate is roughly 1 in 3.

**HARD RULE (user-corrected, REDROOM 2026-08-14): NEVER generate a normal/roughness/AO map from a standalone prompt with no albedo ref ("seamless tileable normal map of cracked concrete").** Each gen is an independent sample — the pattern will NOT match the albedo, and the maps can't be overlaid as a set. For tileable surfaces, skip AI for downstream maps entirely and derive them deterministically from the approved albedo: luminance → Gaussian blur → wrap-around Sobel → tangent normal (keeps tileability, ~20 lines PIL+numpy — working script at `ai-unity-13-08/Tools/albedo_to_normal.py`). The single-ref AI conversion above is for UV-island layouts only, and its output must be visually verified against the albedo before wiring.

### 5. AO — do NOT use AI

AI-generated AO bakes the albedo's stripes/text/swirls into AO values. Wrong PBR.

Build procedurally in numpy from the albedo's island mask:
```python
lum = 0.2126*alb[...,0] + 0.7152*alb[...,1] + 0.0722*alb[...,2]
island_mask = (lum > 0.15).astype(np.float32)
def erode(m, n):
    for _ in range(n):
        m = np.minimum.reduce([m, np.roll(m,1,0), np.roll(m,-1,0), np.roll(m,1,1), np.roll(m,-1,1)])
    return m
m1 = erode(island_mask, 1); m2 = erode(island_mask, 3); m3 = erode(island_mask, 6)
ao = np.full_like(island_mask, 0.5, dtype=np.float32)
ao = np.where(island_mask>0.5, 0.65, ao)
ao = np.where(m1>0.5, 0.78, ao)
ao = np.where(m2>0.5, 0.90, ao)
ao = np.where(m3>0.5, 1.0, ao)
```

This gives soft inner-edge bands per island. Save as grayscale RGBA.

### 6. Metallic

For painted bodies, candy parts, fabric, plastic: leave metallic at 0 as a value, no map. For mirror chrome bumpers: 0.9 value, low roughness. Almost no game asset benefits from a per-pixel metallic map at hobby-game scale.

## Wiring in Blender

```
ShaderNodeTexImage(albedo)    sRGB        ─┐
ShaderNodeTexImage(ao)        Non-Color  ─├─→ MixRGB MULTIPLY (Fac 0.5) ─→ BSDF Base Color
ShaderNodeTexImage(roughness) Non-Color  ──→ BSDF Roughness
ShaderNodeTexImage(normal)    Non-Color  ──→ NormalMap (Strength 0.6-0.8) ─→ BSDF Normal
BSDF Metallic = 0  (or 0.9 for chrome)
```

Colorspace is the #1 source of "why does my texture look wrong" — albedo MUST be sRGB; everything else MUST be Non-Color. Double-check after loading.

## Run image-gen in parallel

Independent generations should not be sequential. Use the Bash tool with `run_in_background: true` for each, then wait for notifications:
- Albedos for multiple parts → all in parallel.
- Once each albedo is done → roughness + normal for that part in parallel.

For a 4-part truck this brings total wall-time from ~10 min to ~3 min, with the same cost.

## Surgical composite fix (when the model gets 90% right)

Sometimes the AI puts a decal/sign/feature on the right islands AND ALSO on some wrong ones. Don't regenerate from scratch — composite.

1. Identify the "good" islands programmatically (e.g. largest "box L" + largest "box R" islands for side-panel signs on a vehicle).
2. Rasterize their faces into a binary mask in UV pixel space (barycentric edge function over each tri). Dilate 1-2 px for anti-alias edges.
3. Composite: `final = good_v2 * mask + solid_fill * (1 - mask)`, where `good_v2` is the original AI output and `solid_fill` is the base color you want everywhere else.
4. Derive matching roughness/normal/AO from the composited albedo (procedural numpy is fine — you don't need to regenerate via AI).

This trick saved a body texture round-trip on the truck project. The 90%-good-but-leaky regeneration was salvaged by masking the good content onto a known-good base. Cheaper and more reliable than asking the model to try again with stricter instructions.

## Procedural-only parts (no AI)

For meshes that just need a colored gloss/matte material: Principled BSDF with hand-picked Base Color + Roughness + Metallic. That's it. Examples from the truck:

- Glossy candy bumpers: `(0.55, 0.92, 0.78)`, roughness 0.14, metallic 0.
- Cream icing-piping grill: `(1.0, 0.965, 0.898)`, roughness 0.25, metallic 0.
- Sprinkle accent dots: cherry red / lime green, roughness 0.20.
- Chocolate roof topper: `(0.32, 0.20, 0.13)`, roughness 0.20 (glossy candy-brown, not matte plastic).

For a candy-stripe trim that needs to repeat along an axis: procedural Wave Texture + Color Ramp with `CONSTANT` interpolation = perfect alternating stripes:
```
TexCoord.Object → SeparateXYZ → Wave (BANDS, X) → ColorRamp (CONSTANT) → BaseColor
```
Use object-space TexCoord so stripes follow geometry, not UV. Set the Wave Scale to match the count you want.

## Emission for cheap glow

For lights, signs, or candy parts that should glow without a real light source:
- Subtle candy pop: Emission Strength 0.10–0.35 (the part still reads as colored, just slightly luminous).
- Actual emissive lights (headlight lens, sign panel): 1.5–6.0.

For "eye"-style headlights on a vehicle that should read as a face, build a centered radial gradient via shader (Generated TexCoord, center 0.5/0.5, hypot of two axes → ColorRamp with dark-pupil-then-cream-iris). Don't rely on a uniform color — the headlight will read as a flat disc not an eye.

## Costs

- Per `nano-banana-pro` generation: ~$0.06.
- Full 4-map PBR set (albedo + roughness + normal + procedural-AO) per mesh: ~$0.18.
- A vehicle with body + wheels + lollipop-ball as 3 textured parts + 8 procedurally-shaded parts: ~$0.54 total.

Keep this in mind when iterating — 3 rounds of regeneration is $0.54 per round. Surgical composite fixes (described above) are free.
