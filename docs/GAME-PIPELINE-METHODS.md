# Game-Making Methods Compared — field notes across projects

Written 2026-07-27 after **NEON BREACH** (`ai-unity-24-07`), the first project built with
**pure Unity CLI batch mode** — no unity-bridge, no make-game pipelines. Placed at this
level so any future project session finds it when scanning siblings. Detailed evidence:
`ai-unity-24-07/POST-MORTEM.md`. Bridge-era pain is documented in
`ai-unity-17-06/POST-MORTEM.md` and `ai-unity-10-7/.claude/PIPELINE_ANALYSIS.md`.

---

## Method A — Pure Unity CLI batch (`-batchmode -executeMethod`)  ← NEON BREACH

**Shape:** write ALL source up front → one setup launch (packages, URP, TMP, audio bake,
material templates, scene) → build player → the built exe *plays itself* (`-autotest`
bot through a static InputRouter seam, screenshots + results.json + exit code) → read
the PNGs as vision → iterate.

**Proven advantages**
- The bridge era's #1 time sink (editor domain-reload focus stall) structurally cannot
  happen. Never occurred across 11 launches.
- Tests the actual deliverable (player build), which bridge workflows never exercised —
  caught player-class issues (shader stripping defended via template .mat assets in
  Resources with keywords pre-enabled).
- Code as single source of truth: content-free scene + runtime Bootstrap; no scene
  serialization drift; everything diffable; setup idempotent; each run grep-diagnosable
  (own -logFile + `[Step] OK` markers, exit codes).
- Coexists with the user's own open editor (lock-check must be per-projectPath, not
  "any Unity.exe").
- Result: 1 compile error in ~4.5k lines, 0 runtime exceptions ever, ~2 h active build.

**Shortcomings**
- Iteration latency ~4–6 min per visual tweak (launch + build + autotest) vs seconds on
  the bridge.
- Sensory blind spots: autotest measures function (waves/kills/FPS/exceptions), not
  FEEL; audio verified only structurally (ffprobe/spectrograms). A human must gate feel.
- 5-still visual QA is coarse; animation/timing bugs can hide between frames.
- Screenshots-as-vision is the load-bearing QA channel — the worst bug (white-flood)
  had perfect logs and telemetry; only the PNG showed it.

**Batch-mode traps (verified 6000.3.10f1 / URP 17.3.0)**
- `TMP_PackageResourceImporter.ImportResources` is async in batch → copy
  `Assets\TextMesh Pro` (+.metas) from any sibling instead.
- `UniversalRenderPipelineGlobalSettings` is internal (type AND `Ensure()`) → reflection
  via `Type.GetType(..., Unity.RenderPipelines.Universal.Runtime)`.
- `UniversalRendererData.postProcessData` must be assigned manually or bloom/vignette
  silently never render (`UniversalRenderPipelineAsset.Create` doesn't set it).
- **URP/Lit samples `_EmissionMap` with the `_BaseMap` ST** — set both tilings.
- Unity.exe is GUI-subsystem: PowerShell must `Start-Process -PassThru` + `WaitForExit`.
- `-createProject` requires an empty dir (log outside, move in after).
- Player self-test needs `PlayerSettings.runInBackground = true`.
- Visual rule: large emissive AREAS (plates/discs) + bloom flood the frame — keep
  emissives to strips/trims, bloom scatter ≤ 0.5.

**Art-direction dependency:** "professional with zero downloads" worked because the
concept (synthwave neon) is procedurally achievable — primitives + emissive + bloom +
synthesized audio IS the aesthetic. Does not generalize to realistic/organic styles.

---

## Method B — unity-bridge CLI (editor daemon; ~10 prior projects)

**Advantages over A:** seconds-level inner loop (exec snippets, live GameView captures,
play-mode control); live scene inspection is a real debugging superpower; instant visual
nudging.

**Shortcomings vs A:** the focus-stall time sink (needs SetForegroundWindow pokes);
daemon state; exec-compiler limits (CS0433, no local functions) push toward compiled
editor scripts anyway; scene-serialization silent-revert traps; effectively never tested
player builds; owns the editor window (fights the user for focus).

**Best hybrid:** A as backbone and gate (setup/build/player-autotest), bridge-style live
capture only for fast visual tuning between gates.

---

## Method C — make-game v1 (full pipeline: GDD, gamescout, downloads, agent team)

**Advantages over A:** real downloaded assets → higher visual ceiling for non-procedural
styles; parallel asset discovery; specialist passes (tech-artist, visual-qa severity
reports); durable artifacts (GDD, ASSET_REGISTRY) + pipeline-cop enforcement.

**Shortcomings vs A:** heavy orchestration/hand-off overhead; asset downloading is the
flakiest stage (auth walls, Chrome, licenses); runs on the bridge → inherits its failure
modes; multi-agent authorship dilutes coherence (in A, one mind held design+code+art;
`GameConfig.cs` was effectively the GDD); gates can pass while the game isn't fun.

## Method D — make-game v2 (graybox-first, user feel gates)

**Advantage over A — the one real gap in A:** a human plays the graybox and locks FEEL
before visuals. A's bot cannot report "the dash feels mushy" or "the mix is harsh."

**Shortcomings vs A:** needs the user synchronously; slower wall-clock; bridge-based.

**Best synthesis:** A's pipeline as the build/verify engine inside D's loop structure —
graybox exe → human feel gate → visuals → juice, each gated by autotest + user.

---

## Agents/skills usage in the pure-CLI run (what was actually needed)

**Used:** `Explore` ×1 (sibling recon → architecture + risk register), generic `Plan` ×2
in parallel (technical plan source-verified URP APIs from the local package cache and
pre-found the postProcessData/stripping traps; design plan produced the numeric feel spec
→ GameConfig nearly verbatim). Non-agent: ffmpeg/ffprobe (audio verification),
Read-PNGs-as-vision (the de facto visual-qa agent), PowerShell runners.

**Not needed (and why):** Blender MCP / 3d-modelling / uv-unwrapping / texturing skills
(no DCC assets — procedural art direction); texture-generator (C# textures); gamescout /
preproduction / asset-downloader / asset-verifier (zero downloads); persona design agents
(two generic Plan agents sufficed); game-developer / ui-builder / tech-artist agents
(single-author coherence); qa / adversarial-tester / visual-qa / playtester agents
(replaced by in-build AutoTestDriver + vision review); Skill-tool invocations: zero.

## Default recommendation for the next game

1. Pick concept with art direction matched to the asset strategy (procedural style → A
   alone; asset-heavy style → A + v1's sourcing stage only).
2. Plan with 1 Explore + 2 parallel Plan agents (technical + design-numbers). Verify
   APIs against the local package cache at plan time.
3. Build with Method A verbatim (reuse `ai-unity-24-07/Tools/*.ps1` + Setup/Builder/
   AutoTest patterns; copy TMP from a sibling immediately).
4. Insert ONE human feel gate on the first playable exe (v2's insight, minus its
   ceremony) before the visual/juice passes.
5. Screenshot-vision review after every build; never trust logs alone for visuals.
