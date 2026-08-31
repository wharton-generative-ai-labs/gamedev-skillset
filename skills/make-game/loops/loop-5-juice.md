# Loop 5 — Juice + Audio

**Goal:** Particles, SFX, music, screen shake, hit-stop, animation polish. The game feels alive.

**Exit gate:** User answers "Yes, run the final broken-check" after a playthrough with all juice in place.

---

## Pre-flight reminders (read before building)

- **Op Rule 15 (expose-tunables-upfront)** is highest leverage in Loop 5. Every cinematic, hit-stop, shake, particle emitter MUST ship with all magic constants as `[SerializeField]` fields. Brick breaker cinematic-cam tuning cost 3 iterations because knobs were hardcoded. Don't repeat that.
- **Op Rule 10 (shared global single-source-of-truth)** matters most here: `Time.timeScale`, `RenderSettings.fog`, `AudioListener.volume`. Multiple systems writing the same global without a min/max aggregator = wedged state. Brick breaker hit this twice.
- **Op Rule 11 (scaled vs unscaled time)** decides per-effect: cinematic-coupled effects (bomb flash, hit-stop ripple, screen shake) use `Time.deltaTime` (scaled); UI feedback (rank-up pop, button hover, powerup countdown rings) uses `Time.unscaledDeltaTime`. Get this wrong → either invisible-during-slow-mo or frozen-during-slow-mo.
- **Op Rule 16 (reproduce-before-grep)** when user reports a juice bug: play-mode repro first, code search second.

---

## Forbidden in Loop 5

- New mechanics, new arenas, new shaders, new models
- Anything that changes Loop-2 controller feel, Loop-3 content shape, or Loop-4 look
- "Polish that touches gameplay numbers" — if a juice effect requires bumping `accel` or `gravity`, you've re-opened Loop 2. Either don't do it, or re-open Loop 2 explicitly.

---

## What gets built

Per effect, per moment:

1. **Player action feedback** — jump dust, footstep audio, shooting muzzle flash + SFX, marble-trail particles
2. **Reward/hit feedback** — pickup SFX + small particle, enemy hit SFX + flash + hit-stop, goal-reached fanfare + camera zoom-pause
3. **Failure feedback** — death SFX + red flash + camera shake + slow-mo respawn
4. **Ambient layer** — BGM (loop), ambient SFX (wind / crowd / engine hum / etc.)
5. **UI juice** — button hover audio, button click pop, score-tick counter animation, win-banner unroll
6. **Animation polish** — idle bobs, light parallax, fake breathing/rocking on static props

Tackle in roughly this order: action feedback → reward feedback → failure feedback → BGM → ambient → UI juice → animation polish. Each is one or more questionnaire rounds.

---

## Audio approach — read Loop 1 first

Loop 1's Asset-Decision Statement set the audio approach:

- **"Procedural synth at runtime"** → write an `SFX.cs` singleton that generates AudioClips from waveforms (square/saw/triangle stacks + detuned oscillators + simple FM-style modulation). No external audio assets. Patches that worked in the brick breaker session: pluck (detuned saw stack), stab (square+detuned octave), crash (descending square sweep + noise), boom (sub-bass square + crackle), arp (sequential square+triangle with FM mod), chord (layered detuned saws). **Avoid sine+noise** as the only ingredients — that lands non-synth-y and reads "wrong" almost every time. Square/saw stacks are the arcade/Tron read.
- **"Curated free SFX"** → search free SFX libraries (Freesound / OpenGameArt) for the audio category and log the chosen files' paths in PLAN.
- **"Mix"** → use procedural for action/reward feedback (where latency matters and variety helps), curated for BGM and signature one-shots (fanfare, game-over sting).
- **"No audio in scope"** → skip Loop 5 audio entirely; do visual juice only.

---

## Cinematic effects — read these rules before building them

Cinematic moments (slow-mo on big hits, hit-stop on impacts, kill-cam zooms) are high-leverage but easy to get wrong. Three concrete rules from the brick breaker retrospective:

### Rule A — Shared global state has a single source of truth

If you have HitStop AND SlowMo AND a Cinematic system all writing `Time.timeScale` directly, they will stomp on each other. The classic shape: HitStop captures `prev = Time.timeScale` (= the SlowMo value, say 0.55), sets timeScale to 0.02, runs duration, restores to `prev` (= 0.55) — except SlowMo's restoration check `Time.time > _slowMoUntil` uses scaled time, so it takes 50× longer to fire. Permanent slow-mo lock.

**Fix:** no system writes `Time.timeScale` directly. Each exposes a factor flag (HitStop.factor, SlowMo.factor, Cinematic.factor). `GameManager.Update` computes `Time.timeScale = min(hitstop, slowMo, cinematic)` every frame. One source of truth. All powerup duration timers switch to `Time.unscaledTime`.

This is Op Rule 10. Apply it to any shared global (Time.timeScale, RenderSettings.fog, AudioListener.volume, etc.).

### Rule B — Scaled vs unscaled time is part of design

For every ephemeral effect, decide explicitly: does this exist BECAUSE of a cinematic moment (it should stretch with slow-mo) or DESPITE one (it should keep running in real time)?

- **Scaled** (Time.deltaTime, Time.time): bomb flash fader, particle bursts on big hits, hit-stop ripples, screen-shake on impact, kill-cam zoom transition
- **Unscaled** (Time.unscaledDeltaTime, Time.unscaledTime): UI rank-up scale pop, button hover/click animations, HUD score-tick counter, powerup countdown ring, real-time meters

Get this wrong and either (a) the flash blinks too fast to see during a slow-mo cinematic, or (b) the UI freezes during slow-mo and feels broken. Brick breaker session 2 hit both.

This is Op Rule 11.

### Rule C — Re-tune physics force magnitudes FOR the slow-mo window

What looks great at 1.0× timeScale often looks broken at 0.1×. At full force, bricks accelerate so fast that even 10× slow-mo can't show the arc — they appear to teleport.

When adding a slow-mo showcase moment, RE-TUNE the physics that runs during the showcase: lower forces, longer durations, smaller radii. The brick breaker bomb went from force=55 to force=16 + radius 6→4 + 0.10–0.40s staggered chain delays. The chain went from "soup" to "I can SEE the chain."

### Rule D — Events that should READ as discrete moments must not batch into one frame

Chain bombs all detonating in the same frame = visual soup, no matter how good the slow-mo. Schedule chain events with distance-proportional delays (0.1–0.4s) so each pops in sequence during the cinematic window. The user experience is "fireworks" instead of "blur."

### Rule E — Cache "home" state at boot, never read current

For cinematic camera moves: `_camHome = transform.position` set ONCE in `Start()`. The cinematic coroutine reads `_camHome` to restore. NEVER read `transform.position` at coroutine entry — if a new cinematic fires mid-transition, the new one reads the mid-zoom position as "home", compounds drift, and after 3 fast triggers your camera is in space somewhere.

Same pattern applies to any "snap back to default" operation (audio mixer levels, post-processing weights, vfx parameters).

---

## The questionnaire pattern in Loop 5

Loop 5 is the most "per-effect" loop. The standard question per effect is:

**"How is the <effect>? Too much / too little / just right?"** Multi-choice via `AskUserQuestion`.

Plus follow-ups depending on the effect:

### Per-effect questionnaire structure (all via `AskUserQuestion`)

**Screen shake:**
- "Screen shake on <event>:" multi-choice (none-noticed / too-subtle / right / too-much / nauseating)
- "Screen shake duration:" multi-choice (too-quick / right / too-long-lingers)

**Particles:**
- "<Effect> particles:" multi-choice (none-visible / sparse / right / busy / overwhelming)
- "<Effect> particle color:" multi-choice (right / wrong-color / right-color-wrong-saturation)

**SFX:**
- "<Action> SFX:" multi-choice (missing / wrong-character / right-but-too-quiet / right / right-but-too-loud / too-much-repetition)
- "Tone fit:" multi-choice (clashes-with-art / neutral / matches-art-and-mood)

**Music / BGM:**
- "BGM mood match:" Likert (clashes / okay / fits / nails-it)
- "BGM intensity:" multi-choice (too-quiet / right / too-loud / too-busy)
- "Loop noticeable?" multi-choice (very-noticeable-jarring / noticeable-okay / unnoticeable)

**Hit-stop:**
- "On <hit moment> the slight freeze:" multi-choice (didn't-notice / right-emphasizes / too-long-feels-broken)

**Animation polish:**
- "Idle/ambient animations:" multi-choice (none / barely-there-okay / right-alive / distracting-too-much)
- "Win/lose transition feel:" multi-choice (abrupt-no-flourish / right / too-long-flourish)

**Overall:**
- "After all the juice, is the game more fun than the graybox version?" Likert (worse / same / a-bit-better / much-better / transformed)
- "Anything that feels missing or unsatisfying?" — open

**Signoff (always last):**
- "Are you ready to move on to the final broken-check and hand-off?"
  - "Yes — juice is locked"
  - "Almost — 1-2 effects to tune"
  - "No — more juice work needed"

---

## Procedure

1. **Read PLAN doc.** Confirm Loops 2-4 `done`.

2. **Pick one effect category** (typically: jump/move feedback first, since it's the most-felt). Implement.

3. **User plays.** Run that effect's questionnaire via `AskUserQuestion`.

4. **Iterate** (typically 1-3 rounds per effect — juice tuning is fast).

5. **Move to next effect category.** Repeat.

6. **Final overall pass.** Full playthrough. Cross-cutting cohesion questionnaire.

7. **Append iteration log to PLAN under `## Juice + Audio (Loop 5)`:**
   ```
   ### Iteration N — <effect category>
   - Built: <particle systems, SFX clips, animations added>
   - Questionnaire answers: <summary>
   - Proposed changes: <list>
   - Applied: <list>
   ```

8. **On signoff:** mark Loop 5 `done`. Read `loops/loop-6-broken-check-handoff.md`.

---

## Common pitfalls

- **Adding 6 effects before showing the user.** One effect at a time. The user can isolate "this one is too much" only if they're not also processing 5 other new things.
- **"More juice is always better."** Not true. Over-juiced games feel exhausting. The user's "too much" answer is legitimate — respect it.
- **Audio clipping / over-loud SFX.** Always normalize SFX clips and set sensible mixer volumes before asking — a clipping pickup chime will distract from every other question.
- **BGM that loops every 20 seconds.** If you can hear the loop point, the user will too. Either find longer loops or accept the limit and ask early.
- **Skipping the comparison-to-graybox question.** "Is the game more fun than the graybox version?" is the most important Q in Loop 5. If the answer is "same" or "worse," your juice is making things worse, not better — back off.
- **Multiple systems writing `Time.timeScale` directly.** See Rule A above. Single source of truth, computed every frame from independent factors.
- **Cinematic camera reading current position as "home."** See Rule E above. Cache once at boot.
- **Sine+noise as the only synth ingredients.** Reads non-synth, lands wrong. Use square/saw/triangle stacks with detuned oscillators. See "Audio approach" above.
- **Material rendering mode treated as cosmetic.** It isn't — it's visual language (Op Rule 12). Transparent = fragile. Emissive = dangerous/interactive. Use deliberately; document in Loop 4's art bible.
