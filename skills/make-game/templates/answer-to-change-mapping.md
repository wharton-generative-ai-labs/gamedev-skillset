# Answer → Change Mapping

When the user answers a questionnaire, the agent translates each answer to a concrete, ranked change-request. This file documents common mappings.

**General principle:** every answer at a non-"right" position maps to a specific parameter, asset, or feature change. Never write a vague "improve X" — always cite a constant, a file, or an asset to modify.

---

## Loop 2 — Feel mappings

### Movement input feel

| Answer | Likely cause | Change |
|---|---|---|
| Numb (1) | Acceleration too low | Bump `accel` 1.3-1.5x |
| Sluggish (2) | Acceleration or top speed too low | Bump `accel` 1.2x AND/OR `maxSpeed` 1.15x |
| Right (3) | — | No change |
| Twitchy (4) | Acceleration too high OR no input smoothing | Reduce `accel` 0.85x OR add small input smoothing constant |
| Unstable (5) | Acceleration way too high, or no drag | Reduce `accel` 0.7x AND raise `linearDamping` 1.5x |

### Top speed

| Answer | Change |
|---|---|
| Too slow | `maxSpeed` 1.3x |
| A bit slow | `maxSpeed` 1.15x |
| Right | — |
| A bit fast | `maxSpeed` 0.9x |
| Unmanageable | `maxSpeed` 0.75x + maybe raise `linearDamping` |

### Jump weight

| Answer | Change |
|---|---|
| Anchor (1) | Increase `jumpImpulse` 1.3x AND/OR reduce `gravityScale` 0.85x |
| Heavy (2) | Increase `jumpImpulse` 1.15x |
| Right (3) | — |
| Light (4) | Reduce `jumpImpulse` 0.9x OR increase `gravityScale` 1.15x |
| Balloon (5) | Reduce `jumpImpulse` 0.8x AND increase `gravityScale` 1.3x |

### Coyote-time

| Answer | Change |
|---|---|
| Missed fair jumps | Increase `coyoteTime` by 0.03-0.05s (e.g. 0.10 → 0.15) |
| Right | — |
| Jumped from thin air | Reduce `coyoteTime` by 0.03-0.05s |

### Camera distance

| Answer | Change |
|---|---|
| Too close | `cameraFollowDistance` 1.4x |
| A bit close | `cameraFollowDistance` 1.15x |
| Right | — |
| A bit far | `cameraFollowDistance` 0.9x |
| Too far | `cameraFollowDistance` 0.75x |

### Camera response

| Answer | Change |
|---|---|
| Lags and loses player | Reduce damping (Cinemachine `Damping.X/Y/Z` → 70% values), or shrink dead zone |
| Right | — |
| Snaps and jitters | Increase damping (Cinemachine values 1.3x), enable `Interpolate` on Rigidbody if not on |

### Reward satisfaction (graybox)

| Likert | Likely cause | Change |
|---|---|---|
| 1-2 | No feedback at all in graybox | Add MINIMUM feedback: console log or simple text pop "+1". Real polish in Loop 5. |
| 3 | Right for graybox | — |
| 4-5 | User imagining juice that doesn't exist yet | Note as "good baseline" — Loop 5 will build on this |

---

## Loop 3 — Content mappings

### Variety

| Answer | Change |
|---|---|
| Same thing repeated | Add 1-2 new mechanical wrinkles per remaining arena (new hazard type, new movement modifier, new enemy behavior) |
| A little | Add 1 new wrinkle to 1-2 arenas |
| Right | — |
| Overwhelming/chaotic | Cut a mechanic from the busiest arenas |

### Pacing — first minute

| Answer | Change |
|---|---|
| Too slow easing in | Start with denser content; cut the first arena's easy section in half |
| Right | — |
| Thrown in too fast | Add a 30-45s on-ramp at start |

### Pacing — last minute

| Answer | Change |
|---|---|
| Anticlimactic | Boost final arena's intensity — more hazards, faster spawns, narrower margins |
| Right climax | — |
| Overwhelming quit | Reduce final arena's density 0.7x OR add a brief breather before climax |

### Difficulty curve

| Answer | Change |
|---|---|
| Flat too easy | Increase hazard density / enemy speed / window strictness across arenas 2-N |
| Flat too hard | Reduce same parameters across arenas 1-N |
| Smooth ramp | — |
| Spiky uneven | Identify the spikes; smooth them by either softening the spike arena or boosting the surrounding ones |

### Session length

| Answer | Change |
|---|---|
| Too short | Add 1-2 more arenas OR extend proc-gen wave count |
| A bit short | Add 1 more arena OR slow proc-gen ramp |
| Right | — |
| A bit long | Cut weakest arena OR tighten proc-gen ramp |
| Too long | Cut 2 arenas OR add a "you've cleared act 1, end run?" choice |

---

## Loop 4 — Visual mappings

### Moodboard alignment

| Answer | Change |
|---|---|
| Nothing alike (1) | Major reset — regenerate key textures with moodboard `--ref`, swap shader style, restart hero shot |
| Some elements (2) | Identify which 1-2 elements work, propagate them; replace rest |
| Recognizable (3) | Push palette and lighting closer to moodboard mood |
| Close (4) | Tune the specific gap (often: palette saturation or lighting drama) |
| Matches (5) | — |

### Lighting drama

| Answer | Change |
|---|---|
| Flat | Raise directional light intensity 1.3x; tighten shadow contrast; increase post-processing Bloom intensity |
| Functional | Add rim lighting (fresnel or back-light); bump Bloom 1.15x |
| Dramatic | — |
| Over-lit | Reduce directional intensity 0.85x; reduce Bloom 0.7x |

### Palette cohesion

| Answer | Change |
|---|---|
| Clashing | Identify the worst-clashing surface; regenerate its texture with moodboard `--ref`, OR shift hue in tex import settings |
| Okay | Pick one drift surface per round, regenerate |
| Cohesive | — |
| Very cohesive | — |

### Shader read

| Answer | Change |
|---|---|
| Stock PBR | Replace materials with a stylized shader (toon, gradient, painterly) |
| Inconsistent stylized | Identify the one prop using a different shader; unify |
| Consistent stylized | — |
| Illegible over | Soften shader contrast (e.g. raise toon `_BandSharpness`) |

### Outlines

| Answer | Change |
|---|---|
| None and missing | Add screen-space outline RendererFeature (Sobel on depth + normal) |
| Present and too thick | Lower outline thickness uniform |
| Present and too thin | Raise outline thickness |
| None and fine | — |

### Hero-shot quality

| Answer | Change |
|---|---|
| No | Add focal subject (something in foreground close to camera); raise rim light on it; consider depth-of-field |
| Kind of | Tune composition: camera angle, framing of subject, background read |
| Yes one of them | — |
| Yes most | — |

---

## Loop 5 — Juice mappings

### Screen shake

| Answer | Change |
|---|---|
| None / too subtle | Raise CinemachineImpulse amplitude 1.5-2x |
| Right | — |
| Too much | Reduce 0.6x |
| Nauseating | Reduce 0.4x AND shorten duration |

### Particles

| Answer | Change |
|---|---|
| None visible | Increase emission rate 2-3x AND/OR particle size 1.5x AND/OR enable HDR color |
| Sparse | Increase emission rate 1.5x |
| Right | — |
| Busy | Reduce emission rate 0.7x |
| Overwhelming | Reduce 0.4x AND shorten lifetime |

### SFX

| Answer | Change |
|---|---|
| Missing | Find / generate appropriate clip |
| Wrong character | Find a different-character clip (heavier, lighter, more metallic, etc. — ask user which direction) |
| Quiet | Raise per-clip volume 1.3x OR raise mixer SFX bus |
| Loud | Lower 0.7x |
| Repetitive | Add 2-3 variations to a list; pick at random per trigger |

### BGM

| Answer | Change |
|---|---|
| Clashes | Replace track (different genre/mood matching art and feel) |
| Okay | Tune EQ / volume; consider replacing if it stays "okay" through 2 rounds |
| Fits | — |
| Nails it | — |
| Too quiet | Mixer Music bus +3-6dB |
| Too loud | Mixer Music bus -3-6dB |

---

## Loop 4 — Per-kind silhouette readability (from brick breaker)

| Answer | Change |
|---|---|
| Clearly distinct | — |
| Mostly distinct | One outlier kind — modify its mesh / scale / silhouette |
| Confused | Multiple kinds share mesh — bind `/3d-modelling` skill, build distinct meshes per kind |
| Identical shapes different colors | Custom 3D was skipped at Loop 1 / never built — revisit Asset-Decision Statement; build kind-specific meshes now |

## Loop 4 — Emission policy adherence

| Answer | Change |
|---|---|
| Policy followed | — |
| One violation noted | Identify the surface, set its `_EmissionColor` to black or disable `_EMISSION` keyword |
| Many flat surfaces glow | Audit every material — only LED strips / accents / interactive elements should emit |
| Nothing glows | Set `material.globalIlluminationFlags = RealtimeEmissive` on emissive materials (URP gotcha) AND verify `_EMISSION` keyword is ON on shared material (MPB color override won't help without keyword) |

## Loop 4 — Font policy / TMP

| Answer | Change |
|---|---|
| Yes and readable | — |
| Yes but cramped | Bump TMP font size or character spacing; check anchor presets |
| Wrong font | Swap TMP font asset; confirm against art bible font policy |
| Legacy Text leaking | **PIPELINE VIOLATION** — Loop 2 was supposed to forbid this. Migrate immediately, then audit who wrote the legacy `Text` call |

## Loop 5 — Cinematic effects (from brick breaker)

### "Doesn't feel like slow-mo'd" (objects appear to teleport during slow-mo)

The slow-mo window is real, but the physics force during it is too strong. The fix is reducing forces, not increasing slow-mo:
- Halve `bombForce` / `explosionForce` / equivalent magnitudes
- Reduce `radius` for sphere casts that apply force (more selective, more readable)
- Add upward-kick reduction (lateral force is more readable than vertical chaos)

### "Chain reaction is soup, can't see individual events"

Events all firing in one frame, even during slow-mo, blur together. Stagger them:
- Schedule each chain detonation / hit with a distance-proportional delay (0.10–0.40s in scaled time)
- Now the chain pops sequentially during slow-mo, like fireworks

### "Effect blinks too fast during slow-mo and I miss it"

The effect is using `Time.unscaledTime` but is part of the cinematic moment — flip to scaled time:
- Bomb flash light fader → `Time.deltaTime` (scaled), not `Time.unscaledDeltaTime`
- Particle burst lifetime → scaled
- Hit-stop ripple → scaled

### "UI freezes during slow-mo"

The opposite problem — the UI is using scaled time but should keep running:
- Rank-up scale pop animation → `Time.unscaledDeltaTime`
- Powerup countdown ring → `Time.unscaledTime`
- Button hover animations → unscaled

### "Slow-mo gets stuck on / permanent slow-mo lock"

Classic shared-global-write bug. Multiple coroutines write `Time.timeScale` directly and stomp each other's restoration values:
- Refactor to single-source-of-truth pattern (Op Rule 10)
- Each system exposes a factor (HitStop.factor, SlowMo.factor, Cinematic.factor)
- `GameManager.Update` computes `Time.timeScale = min(all factors)` per frame
- No system writes `Time.timeScale` directly

### "Cinematic camera drifts after multiple triggers"

Reading `transform.position` at coroutine entry as "home" — gets the mid-zoom position when re-entering. Cache home at Start:
- `_camHome = transform.position` in `Start()`
- Restore from `_camHome`, never from current transform

## When a user answer has NO mapping in this file

The questionnaire agent should:
1. Identify the gap (e.g. user mentions a specific issue in the open-ended answer).
2. Propose a specific change anyway, citing the file or parameter.
3. Mark the new mapping as a candidate to add to this file (in a "## Mappings to add" section of the PLAN doc).

This file is meant to grow over time — add new mappings as projects discover them.
