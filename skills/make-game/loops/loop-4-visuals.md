# Loop 4 — Visuals

**Goal:** Replace graybox with art — shaders, lighting, post-processing, models, textures, skybox, themed UI. The game looks how the user wants.

**Exit gate:** User answers "Yes, move on to juice" after seeing the final-look screenshots and playing.

---

## Forbidden in Loop 4

- Particles (Loop 5)
- SFX or music (Loop 5)
- Screen shake / hit-stop (Loop 5)
- New mechanics or arenas (Loop 3 was locked)
- Re-tuning controller / camera physics (Loop 2 was locked)

---

## What gets built

**The "hero shot" approach:**

1. **Pick ONE area** — typically the player's first 30 seconds of view. That's the area you art-pass first.
2. **Full visual pass on that area** — shader work, lighting, post-processing, models replacing primitives, textured surfaces, skybox.
3. **User questionnaire on the hero shot.** Iterate until user signs off on the area's look.
4. **Clone the technique to remaining areas** — apply the same shaders, materials, lighting recipe to other content.
5. **Themed UI** — restyle the minimal UI from Loop 2 to match the established look.
6. **Final questionnaire on the whole game** — user plays through, judges cohesion.

This stops you from polishing 5 arenas and then realizing the lighting recipe is wrong in all 5.

---

## Procedure (full sequence — read before starting Loop 4)

This is the canonical Loop 4 flow distilled from the brick breaker retrospectives. Each step has a specific value-add; skipping any step is a known failure mode.

### Step 0 — Pre-flight (mandatory, ~5 min)

Run these BEFORE any visual work. Skipping any of them produces invisible bugs that consume iterations to find:

1. **Set `PlayerSettings.runInBackground = true`** via editor script or unity-bridge exec.
   - Why: unity-bridge screenshots return black PNGs when Unity loses foreground without this. Lost self-verification capability across the entire loop.

2. **Read PLAN's `## Asset-Decision Statement` (from Loop 1).** Lazy-load skills based on the answers:
   - If "Custom 3D models needed" == Yes/Probably → invoke `Skill` with `/3d-modelling` AND `/uv-unwrapping`
   - If "Custom textures needed" == Yes/Probably → invoke `Skill` with `/texturing`
   - If neither → do not load (saves context)

3. **Read `~/.claude/skills/make-game/checklists/urp-gotchas.md`** (if Unity URP).
   - Why: the eight common URP bugs (RealtimeEmissive flag, Image.Type.Filled sprite, MPB+keyword interaction, slot tiling, etc.) consume real iterations otherwise.

4. **Read `~/.claude/skills/make-game/checklists/blender-fbx-export.md`** (if custom 3D).
   - Why: the FBX scale convention bug (0.0125× import without `apply_unit_scale=False`) bit hard in the brick breaker session.

### Step 1 — Art Bible (mandatory, ~30 min, before ANY asset gen)

This is the visual contract. Skip it and assets come out individually-okay but don't read as one piece.

1. **Generate moodboard image** via `image_gen_tool`. One image that shows the target style for the whole game. Save to `Assets/Textures/_moodboard.png` (Unity) or `assets/moodboard.png` (web).
   - Use the must-feel-like pitch + reference games from Vision as the prompt seed.
   - **This image becomes `--ref` for every subsequent texture gen.** Cohesion lives or dies on this anchor.

2. **Pull a 6-color palette** from the moodboard (manually picking hex codes from the image, or via a small PIL script). Record in PLAN.

3. **Write a 1-paragraph art bible** in PLAN under `## Art Bible (Loop 4)`:
   - **Palette:** 6 hex codes + 1-word role per color
   - **Emission policy:** which surfaces glow (LED strips, accents, interactive elements) and which don't (flat surfaces, walls)
   - **Font policy:** TMP font asset name + which UI element uses which weight
   - **Material rendering modes:** which kinds use Opaque vs Transparent vs Emissive — these are a visual LANGUAGE (Op Rule 12). Document the language.
   - **No-go list:** explicit cuts (no chrome highlights baked into albedo, no rainbow color stacking, no default Unity skybox, etc.)

### Step 2 — Asset Manifest (mandatory)

In PLAN under `## Asset Manifest (Loop 4)`, list every texture/model/font that Loop 4 will produce. Status column: `planned | generated | imported | wired`. Update as you go. This prevents the `T_Paddle_v1.png` lingering on disk after regeneration (brick breaker issue #19).

Example shape:

```
| Asset | Kind | Path | Status |
|---|---|---|---|
| T_Floor | texture | Assets/Textures/T_Floor.png | planned |
| Brick_Iron.fbx | mesh | Assets/Models/Brick_Iron.fbx | planned |
| LiberationSans SDF | font | (TMP default) | wired |
```

### Step 3 — Custom 3D meshes (lead only, Blender MCP)

If asset-decision said "3D yes":

- **Blender MCP runs on the lead thread only.** Subagents do not inherit MCP. Do not delegate this step.
- Follow `/3d-modelling` and `/uv-unwrapping` skills (loaded in Step 0).
- **Export with `apply_unit_scale=False, global_scale=1.0`** — see `checklists/blender-fbx-export.md`. Don't ship the runtime ×100 scale hack.
- Save FBX files to `Assets/Models/`. Update Asset Manifest.

If asset-decision said "3D no" — skip this step entirely, use primitives + materials.

### Step 4 — Texture generation (lead OR `texture-generator` subagent)

If asset-decision said "Custom textures yes":

- For every texture in the manifest, use `image_gen_tool` with `--ref _moodboard.png` so the system reads cohesive.
- The `texture-generator` subagent can be delegated for parallel gen; pass it the moodboard path + asset list.
- For normal/roughness/emission maps: use `--ref` of the base albedo + a short neutral prompt.
- Update Asset Manifest as files land.
- **Use the canonical prompt templates from `~/.claude/skills/make-game/templates/texture-prompts.md`** — the UV-baked albedo template, the terse 1-ref downstream templates, and the fallback synthesizer. Don't re-derive prompt shapes per session.
- **Test new prompt templates on the HARDEST asset first** (highest UV-island count, most heterogeneous regions). Testing on the simplest asset gives false-positives and burns gens proving nothing. Brick breaker session: simplest-first gave a false-positive read; Iron (22 islands) was where the breakthrough confirmed.
- **Run every prompt through the linter before launching** `image_gen_tool`. **Use stdin pipe** so the shell doesn't strip internal quotes before the linter sees them:
  ```powershell
  $prompt = @'
  Your full prompt body here, with whatever internal "quoted" substrings.
  '@
  $prompt | powershell.exe -ExecutionPolicy Bypass -File ~/.claude/tools/prompt-linter.ps1
  # exit 0 = OK, exit 1 = REJECTED (re-author prompt)
  ```
  Blocks prompts with internal double-quotes (recurring PowerShell native-exe arg-escaping bug from prior retros).

### Step 4.5 — Albedo verification GATE (mandatory, hard rule)

**After EVERY albedo gen and BEFORE any downstream (normal/roughness/emission) gen for that surface**:

1. Read the generated PNG into context via the `Read` tool: `Read("Assets/Textures/.../<surf>_albedo.png")`.
2. Read the reference UV layout: `Read("Assets/Textures/References/<surf>_uv_combined.png")`.
3. Run the verification script: `python ~/.claude/tools/verify_albedo.py <albedo> <uv_ref>` — returns `PASS: <N> islands matched` OR `FAIL: <n> in albedo vs <N> in UV ref`.
4. Write one line to PLAN's `## Loop 4 Verification Log`:
   ```
   <YYYY-MM-DD HH:MM> <surf> albedo: <N expected> vs <N visible> — PASS|FAIL — <one-sentence note>
   ```
5. **PASS → downstream gens allowed for this surface.**
6. **FAIL → STOP. Re-gen the albedo with a stricter prompt or different ref order. Do NOT run downstream gens.** Launching downstream on a FAILed albedo is a pipeline violation.

This gate exists because two consecutive retrospectives (Awadh + AbyssalOcean) caught the lead rubber-stamping "all three verified ✓" on albedos whose island layouts had silently collapsed. The vibe-check approval is the failure mode; the file gate is the fix. See `~/.claude/tools/verify_albedo.py` for the script and anti-pattern #8 in SKILL.md.

### Step 5 — Tech-artist subagent (recommended; opt-out allowed) — Unity integration

**Default:** launch the `tech-artist` subagent at this point. They own: FBX import config, material creation with the right URP keywords, post-processing volume, lighting setup, TMP migration, themed UI panels. They read `checklists/urp-gotchas.md` so they don't recreate the bugs from the prior retrospective.

**Opt-out allowed if:** the lead is highly confident and the visual scope is small. If opting out, record reasoning in PLAN under `## Loop 4 Decisions`: e.g. "Inline tech-artist work — only 3 materials, no custom shaders. Risk acknowledged: URP gotchas checklist still applies, lead will run through it." This is the lead's call but bias toward delegating — the brick breaker session lost 3+ iterations by inlining what the agent caught in one pass.

### Step 6 — Hero-shot iteration via questionnaire agent

1. Take 2-3 screenshots of the hero area (and 1-2 of the moodboard for comparison if useful).
2. Launch `questionnaire` agent with: PLAN path, screenshot paths, art bible reference.
3. Questionnaire agent runs the visual questionnaire from `templates/questionnaire-bank.md` (Loop 4 section), **anchored to the art bible fields** (palette match, emission policy, font policy, no-go list).
4. Lead applies the user-confirmed top changes.
5. Re-screenshot, re-questionnaire. Typically 2-4 rounds to reach signoff on the hero area.

### Step 7 — Clone to remaining areas

Once the hero area is signed off:
- Apply the same shader/material recipe to other content
- Same lighting recipe (directional intensity, ambient, post-volume values)
- Same texture style (cohesion guaranteed because of the moodboard `--ref`)

This is mechanical work; the user shouldn't be questioned per-area unless something diverges.

### Step 8 — Themed UI pass (HUD + the ENTIRE Loop-3 shell)

Restyle the Loop 2 minimal UI AND every Loop-3 shell screen to match the established look. Per the brick breaker retrospective, this is the lossiest step to skip (the UI shipped as default white sans-serif, dragged the whole visual score down).

- Themed background panels behind HUD blocks (translucent + neon outline matching the palette)
- TMP outlines / drop shadows on headline text
- Fade-in on banners instead of hard cut
- **Main menu as a hero shot** — wordmark + palette accent over a staged view of the game world (cull gameplay gizmo layers so markers don't bleed through the veil); this screen is the game's first impression
- **Level select cards, settings, pause, results** — same palette, same font, medal/lock states readable at a glance
- Verify with the `-menushot` headless capture (Loop 3 crib): one screenshot per screen, read them as vision

### Step 9 — Visual-qa subagent (recommended; opt-out allowed) — Independent audit

**Default:** launch the `visual-qa` subagent at this point. They take 6-angle screenshots, compare against the moodboard, produce a ranked list of quantitative tweaks (e.g. "Iron emission ×0.35 → ×0.70", "Glass switch to Transparent", "Anchor base 0.32 → 0.55"). The brick breaker re-run showed this is the difference between "iter 7 thinks it's done" and "iter 8 actually IS done."

**Opt-out allowed if:** the user has already played the build extensively and given specific tweaks. If opting out, record reasoning in PLAN under `## Loop 4 Decisions`. Bias toward delegating — independence catches what the lead can't see.

### Step 10 — Apply audit fixes, final user questionnaire, signoff

1. Lead applies the visual-qa fixes directly (surgical patches, no need to re-delegate).
2. Final whole-game playthrough by the user.
3. Final cohesion questionnaire via questionnaire agent.
4. On signoff: mark Loop 4 `done` with today's date. If git-with-commits is enabled (from Loop 1 Tooling Preferences), run `git add . && git commit -m "Loop 4 — Visuals signoff"`.
5. Read `loops/loop-5-juice.md`.

---

## The questionnaire pattern in Loop 4

**Always attach 2-3 in-game screenshots** to the questionnaire round so the user doesn't need to relaunch.

If the unity-bridge / browser screenshot path is unreliable for in-Play screenshots, fall back to: user takes a screenshot manually (Windows Snipping Tool / browser screenshot), pastes the path, agent reads it for context, then questionnaire proceeds.

### Standard visual-questionnaire structure (all via `AskUserQuestion`)

**Vision alignment:**
- "Compared to your moodboard / reference games, how close is this look?" Likert (nothing-alike / some-elements / recognizable / close / matches)
- "What feels off vs the references?" multi-choice (palette / lighting / shader-style / props / composition / nothing-it's-good)

**Lighting:**
- "Lighting drama:" multi-choice (flat-everything-same-brightness / functional-but-uninteresting / dramatic-and-readable / over-lit-blown-out)
- "Shadows:" multi-choice (no-shadows-readable / soft-shadows-grounding / harsh-shadows-stylized / shadows-too-dark-unreadable)

**Palette:**
- "Color palette cohesion:" Likert (clashing / okay / cohesive / very-cohesive-strong-mood)
- "Specific surface that feels off in color?" multi-choice listing visible surfaces + "nothing"

**Shader read:**
- "Surface shading style:" multi-choice (stock-PBR-realistic / stylized-but-inconsistent / consistent-stylized / over-stylized-illegible)
- "Outlines:" multi-choice (none-and-fine / none-and-missing / present-and-good / present-and-too-thick)
- "Material variety read:" multi-choice (everything-same-material / clear-material-distinction / too-many-materials-noisy)

**Composition / hero shot:**
- "Does any single screenshot look like a marketing image you'd post?" Likert (no / kind-of / yes-one-of-them / yes-most)
- "What's missing from the composition?" multi-choice (focal-subject / depth-layers / color-contrast / atmospheric-perspective / nothing)

**Cohesion (final-pass only):**
- "Across the whole game, does it feel like one piece?" Likert
- "Any area that doesn't fit?" multi-choice (list of areas) + "nothing"

**Open:**
- "Anything specific that looks broken (clipping, missing texture, wrong rotation)?" — open

**Signoff (always last):**
- "Are you ready to move on from visuals to juice/audio?"
  - "Yes — visuals are locked"
  - "Almost — fix 1-2 specific things"
  - "No — needs more work / re-think"

---

## Iteration log format (record in PLAN after every round)

```
### Iteration N
- Step (per the procedure above): <e.g. "Step 5 tech-artist agent" / "Step 6 hero-shot iter 2" / "Step 9 visual-qa audit fixes">
- Built / changed: <list>
- Screenshots: <paths>
- Questionnaire answers (if applicable): <summary>
- Proposed changes: <list>
- Applied: <list>
```

---

## Common pitfalls

- **Configuring shaders without iterating.** "I set HDR emission to 5.0, done." — no, ask the user how it looks. Default values + zero iteration is exactly the M10 marble failure mode.
- **Polishing every area before user feedback.** Hero shot first. Show. Iterate. THEN scale.
- **Forgetting screenshots.** If the user can't see what you built, the questionnaire is guessing. Always attach.
- **Ignoring "doesn't match moodboard" answers.** If the user says palette is off, regenerate textures with the moodboard as `--ref`. Don't just nudge sliders.
- **Letting feel changes sneak in.** "While I was tweaking the camera FOV for the screenshot, I changed the follow distance" — STOP. Loop 2 was locked. If you actually need to change camera, re-open Loop 2 explicitly.
- **Skipping the art bible step.** Generating textures with vibes-prompts produces individually-okay but system-incoherent results. The 30-min art-bible up-front saves hours of "regenerate, doesn't match" cycles. Brick breaker session #1 shipped without this; session #2 added it; the visual leap was immediate.
- **Identical mesh + tinted color per gameplay kind.** If you have 7 brick kinds and they're all the same cube with different LED tints, players can't read them at a glance. Custom meshes per kind (Step 3) is the highest-leverage visual lever in Loop 4. Skipping it locks the project at "decent" instead of "real game" looks.
- **Inlining tech-artist + visual-qa work because "I know URP."** Even when the lead knows URP, the agents catch what the lead can't see (emission GI flags, empty post profiles, slot tiling mismatches, MPB stealth-overrides). The cost of delegating is small; the cost of NOT delegating is iterations.
- **Deriving collider sizes from `mesh.bounds` at non-trivial transform scale.** Bomb's fuse offsets `mesh.bounds.center` → ×100 transform scale → collider 15 units off from visual. Author colliders from gameplay dimensions, not mesh geometry. See `checklists/blender-fbx-export.md`.
- **MaterialPropertyBlock stealth-overriding baked materials.** If you switch from MPB-driven coloring to per-kind baked materials, AUDIT every MPB writer in the codebase for redundant `_BaseColor` overrides. MPB is a higher layer in the override stack and silently wins. Brick breaker session #2 hit this — grey-washed every baked kind color until the MPB `_BaseColor` writer was found and deleted.
