---
name: make-game
description: User-driven game-making pipeline that ships a COMPLETE small game by default (menus, settings, pause, progression — not a bare arena). Builds in graybox first, locks FEEL via user questionnaire iteration before any visuals, then adds the game shell with the content, then visuals, then juice. Every quality decision is gated on user signoff via AskUserQuestion; human-facing items (cursor, sensitivity, readability) are NEVER self-certified by bots.
---

# Make-Game — User-Driven Complete-Game Pipeline

A game-making pipeline designed around three principles (the third added 2026-08-06 after the HITOFUDE retro — see `GAME-LESSONS.md`, bundled in the skill repo's `docs/`):

1. **FEEL comes first, in graybox.** No visuals, no particles, no audio polish until the core verb is fun.
2. **The user is the only quality authority.** The agent builds slices and asks the user specific questions via `AskUserQuestion`. The user's answers drive iteration. Phase/loop transitions require explicit user signoff — never agent self-judgment.
3. **The deliverable is a GAME, not an arena.** A complete game shell — main menu, level/mode select with progression, settings (input sensitivity, volume), pause, results screens, persistence — is scheduled work (Loops 2-3), not polish and not out-of-scope-by-default. Shipping without a shell must be an explicit Loop-1 user choice. (Every direct no-pipeline build in this workspace shipped a shell unprompted; every pipeline build before this rule shipped a shell-less prototype the user then rejected.)

The goal is a complete, small (5–15 minute) game that is fun and looks good, ideally in 3–5 working sessions.

---

# WHEN TO USE

Activate when the user says "make me a game" / "create a game" / "make me a game prototype" or similar.

---

# RESUME PROTOCOL

State lives entirely in the project's `PLAN.md` (or the named plan file in `~/.claude/plans/`). At the top of that file is a `## Status` table:

```
| Loop | Status | User signoff |
|---|---|---|
| 1 Vision | done | YYYY-MM-DD |
| 2 Graybox Feel | in-progress (iter N) | — |
| 3 Core Content + Game Shell | not-started | — |
| 4 Visuals | not-started | — |
| 5 Juice + Audio | not-started | — |
| 6 Broken-Check + Handoff | not-started | — |
```

(Older projects' PLAN files may show Loop 3 as just "Core Content" — same loop, shell scope added 2026-08-06. When resuming such a project past Loop 3, check whether a shell exists; if not, treat the shell as unfinished Loop-3 work.)

On every session start: read this table. The next loop to work is the first one whose status ≠ done. Within an in-progress loop, the iteration log shows where you are.

There is no `pipeline-state.json`. The PLAN doc IS the state.

---

# THE SIX LOOPS

| Loop | Goal | What's ALLOWED | What's FORBIDDEN |
|---|---|---|---|
| 1 Vision | Concept + 3 reference games + 1-sentence core verb + 1-sentence "must-feel-like" pitch | Interview, references, concept doc | Any code, any assets |
| 2 Graybox Feel | Controller, camera, 1 test arena, primitives, default lit, **flow skeleton**. Iterate physics/camera until USER says "feels good." | Player controller, camera, core verb mechanics, primitive geometry, default Unity Lit / web `<canvas>` rectangles, **flow skeleton (GameFlow FSM, cursor lock policy, input gating, pause/restart/results as UNTHEMED placeholders)** | Shaders, post, particles, SFX, music, animation polish, multiple levels, UI theming/styling |
| 3 Core Content + Game Shell | More arenas / proc-gen tuning, still graybox. Difficulty curve, 5–15 min target playable. **Complete the shell:** main menu, level select + unlock progression, settings, results, persistence. | Additional arenas/levels, proc-gen rules, scoring, win/lose conditions, level transitions, **menu screens, settings (sensitivity/volume/invert), progression + persistence** | Visual polish, juice, audio |
| 4 Visuals | Replace graybox with art. Shaders, lighting, post, models, textures, skybox, themed UI **including all shell screens**. | Shaders, materials, lighting, post-processing, models, textures, skybox, themed UI styling | Particles, SFX, music, screen shake, hit-stop |
| 5 Juice + Audio | Particles, SFX, music, screen shake, hit-stop, animation polish, **UI/menu juice**. | Particles, screen shake, hit-stop, SFX, music, micro-animations | New mechanics, new levels, new shaders |
| 6 Broken-Check + Handoff | 8-item binary smoke + **Human-Path Gate** + user playtest hand-off. | Bug fixes, build outputs | New features |

The forbidden lists are the rule. If at any point you think "I should add X" and X is forbidden in the current loop, STOP. Either finish the current loop or push X to its proper loop. Polish leaking into early loops is the #1 way prototypes become unmaintainable.

Loops are sequential. You cannot enter Loop N+1 until Loop N has explicit user signoff (recorded in the Status table).

---

# BUILD ENGINE — direct authorship inside the gates

The loops are the QUALITY structure; the BUILD style inside them is direct single-author work (this is what the no-pipeline builds got right — see `GAME-LESSONS.md` and `GAME-PIPELINE-METHODS.md` in the skill repo's `docs/`):

- **The lead writes the gameplay code.** One mind holds design + code + art direction (`GameConfig.cs` as the numeric GDD). Subagents review, verify, and audit (broken-check, visual-qa, panels) — they don't take over authorship of the core game. Multi-agent authorship dilutes coherence.
- **Unity: default to pure CLI batch (Method A)** — `-batchmode -executeMethod`, content-free scene + runtime Bootstrap, in-build bot via an InputRouter seam, per-run logfiles + exit codes, screenshots read as vision. The unity-bridge focus-stall was the #1 wall-clock villain across three separate projects. Bridge-style live capture is an optional accelerator between gates, never the backbone.
- **Screenshots/video are the only trustworthy visual channel.** Logs and state variables pass while the screen is wrong (invisible-art ship, white-flood, non-collapsing physics demo). Read the PNGs after every build; extract frames from the bot video for anything temporal.

---

# THE QUESTIONNAIRE PATTERN — CORE OF V2

After **every** meaningful build slice in Loops 2-5, run the questionnaire pattern:

1. **Build a slice** — small, focused changes the user can perceive.
2. **Generate a context-aware questionnaire** — questions about WHAT JUST CHANGED, not generic "is it good?"
3. **Ask the user** — every question goes through `AskUserQuestion`. Closed-form answers (multiple choice, Likert scales). Max one open-ended question per round.
4. **Translate answers to ranked change-requests** — each answer maps to a specific parameter or feature.
5. **Show proposed changes to the user** — via `AskUserQuestion` again ("apply all 5? top 3 only? defer #2?").
6. **Apply, rebuild, re-questionnaire** OR exit the loop if the user signs off.

**The signoff question** is always the last question of every questionnaire:
> "Are you ready to move on from <current loop> to <next loop>? — Yes / Not yet / Some specific tweaks first"

Only "Yes" exits the loop.

See `agents/questionnaire.md` for the agent definition. See `templates/questionnaire-bank.md` for example questionnaires per loop. See `templates/answer-to-change-mapping.md` for translation patterns.

---

# AGENTS

The pipeline uses a minimal agent roster:

- **`questionnaire`** (primary, defined in `~/.claude/agents/questionnaire.md`) — generates contextual questionnaires via `AskUserQuestion`, maps answers to concrete change-requests, presents proposed changes for user confirmation. Used in Loops 2-5.
- **`game-developer`** — implements code changes when the lead doesn't apply directly.
- **`web-game-developer`** — same, for web games.
- **`tech-artist`** — Loop 4 visual implementation (shaders, materials, post).
- **`level-designer`** — Loop 3 content (more arenas, proc-gen rules).
- **`broken-check`** (defined in `~/.claude/agents/broken-check.md`) — 5-item binary smoke at Loop 6.

Legacy agents from the retired heavyweight pipeline, NOT used here:
- `visual-qa` (replaced by user questionnaire in Loop 4)
- `playtester` (replaced by user playtest)
- `adversarial-tester` temporal-burst protocol (replaced by user playtest + Loop 6 broken-check)
- `pipeline-cop` (no required-steps manifest to police; loops self-gate on user signoff)
- `creative-director`, `systems-designer`, `player-advocate`, `narrative-evaluator`, `education-designer` — lead may invoke for advice ad-hoc, but not as gates.

---

# OPERATIONAL RULES

## 1. Direct-fix when known
When a fix is well-understood (specific file, specific line, known solution), the lead applies it directly. Don't delegate surgical patches to subagents — the round-trip cost outweighs the benefit.

## 2. AskUserQuestion for ALL questionnaire questions
Closed-form, multi-select, even open-ended — everything goes through `AskUserQuestion`. No `.md` fill-in-the-blank surveys. The tool's structured-answer surface is the contract.

## 3. Forbidden lists are hard
If you find yourself adding a particle effect during Loop 2 because "it's just one little thing," stop. Push it to Loop 5. The whole point of graybox-first is preserving the option to overhaul mechanics without throwing away polish.

## 4. User signoff is the only loop-exit gate
There is no agent verdict that exits a loop. Only the user, via the final `AskUserQuestion` "ready to move on?" question, exits a loop.

## 5. Iteration is uncapped
Inside a loop, iterations are uncapped. If the user wants 8 rounds tuning jump weight, that's 8 rounds. The cost of an extra iteration is small; the cost of moving on prematurely is large.

## 6. Asset gen runs in parallel to code
gen-image, Blender modeling, audio generation — these run outside Unity and don't trigger recompiles. Front-load them when possible.

## 7. Recompile batching
When multiple scripts need changes, batch them into one save → one recompile → one bridge focus-poke (Unity).

## 8. Screenshots attached to visual questionnaires
In Loop 4 (visuals) and Loop 5 (juice), every questionnaire round includes 2-3 in-game screenshots inline so the user doesn't need to re-launch to answer.

## 9. Writer ≠ Validator only at Loop 6
The broken-check agent must be a different agent than whoever wrote the code being checked. Inside Loops 2-5, the writer ↔ user feedback loop is the validator — independence is preserved by the user, not by a second agent.

## 10. Shared global state has a single source of truth
Never let multiple systems write a shared global directly (`Time.timeScale`, `RenderSettings.fog`, `AudioListener.volume`, etc.). The classic failure mode: System A captures the global as `prev`, sets a temporary value, restores `prev` — System B fired during A's window with a different temporary, and now A's restoration stomps B's, leaving the global wedged at A's stale value.

**Fix pattern:** each system exposes a factor or flag. One central update loop reads all factors and computes the global value once per frame (typically `min()` or `max()` depending on semantics). No system writes the global directly.

**Cache "home" state at boot, not at moment-of-op.** For cinematic-camera-style "snap back to default" operations, cache the default position/value in `Start()`. Reading current state at coroutine entry causes drift when the coroutine re-enters mid-transition.

Brick breaker session hit both flavors (Time.timeScale stomp from HitStop / SlowMo / Cinematic; cinematic camera drift on rapid re-entry). Loop 5 doc has the worked examples.

## 11. Scaled vs unscaled time is part of design
For every ephemeral effect, decide explicitly: does this exist BECAUSE of a cinematic moment (it should stretch with slow-mo) or DESPITE one (it should keep running in real time)?

- **Scaled** (`Time.deltaTime` / `Time.time`): cinematic-coupled effects — bomb flash fader, hit-stop ripples, screen-shake on impact
- **Unscaled** (`Time.unscaledDeltaTime` / `Time.unscaledTime`): UI feedback — rank-up scale pop, button animations, HUD counters, powerup countdown rings

Get this wrong and either (a) the flash blinks too fast to see during slow-mo, or (b) the UI freezes during slow-mo and feels broken.

## 12. Material rendering mode is visual language
Opaque, Transparent, Emissive — these aren't cosmetic flags, they're a visual LANGUAGE players read instantly. Use deliberately, document in Loop 4's art bible:

- **Opaque** = solid, stable, inert
- **Transparent** = fragile, breakable (Glass!)
- **Emissive** = dangerous, interactive, "do something with this"
- **Dim / non-emissive** = decorative, ignore

Brick breaker session: switching Glass from Opaque to `Surface = Transparent, alpha 0.45` communicated "this thing breaks easy" more effectively than any icon or label. One setting carrying that much meaning is worth using deliberately.

## 13. Git commit at every loop signoff (CONDITIONAL on Loop 1 answer)
Loop 1 asks the user whether the project is git-tracked and whether they want auto-commits at signoff. Behavior:

- **"Commit at signoff" selected** (either with existing repo or with `git init` requested): every loop's signoff procedure runs `git add . && git commit -m "<loop name> — signoff"`. Six commits per project. Free rollback safety net.
- **"Git-tracked but manual commits" selected**: agent does not commit. User commits when they want.
- **"No git" selected**: skip all commit commands silently. Do NOT run `git init`. Do NOT commit.

This rule is conditional. Don't apply it without checking Loop 1's `## Tooling Preferences` answer.

## 14. AskUserQuestion has a 4-option cap — design upfront
The `AskUserQuestion` tool allows max 4 options per question. Design every question to fit. If a domain truly needs 5+ options, design a two-stage drill-down ("is the issue in category A or B?" → "within A, is it...?") rather than splitting the question mid-flow. Splitting mid-flow forces the user to track context across questions, which is awkward UX. Brick breaker session hit this twice and lost flow both times.

## 15. Expose tunable parameters upfront — never recompile-per-knob
When you ship a tunable system (camera cinematic, screen shake, particle emission, light intensity, hit-stop duration, etc.), expose EVERY plausibly-tunable parameter as a public `[SerializeField]` inspector field in the FIRST iteration. The cost of an extra serialized field is zero; the cost of a recompile-per-knob is one full iteration cycle.

**Concrete trigger:** any `MonoBehaviour` you write with 2+ magic constants in `Awake`/`Start`/`Update` bodies must move them to inspector fields before the first user playtest. If you think "this won't need tuning," you are wrong — make it tunable anyway. Brick breaker cinematic-cam tuning cost 3 full iterations because the knobs were hardcoded until iter 7b.

## 16. Reproduce-before-grep when the user reports a bug
When the user reports a bug:

1. **First action = launch play-mode + reproduce the conditions.** Capture a screenshot or short recording.
2. If reproduction succeeds → read code.
3. If reproduction FAILS → don't grep yet. Ask the user for exact repro steps via `AskUserQuestion` before reading code.

Brick breaker session: user reported "multi-ball powerup not working." Lead grepped code first (~5 min lost). Force-trigger + screenshot would have shown the feature working in 30 seconds. The multi-ball was fine; the user's perception was based on missed visual feedback. Code-search-first wastes time on hallucinated bugs.

## 17. Save memory at "this worked" moments, not session end
When a non-obvious technique works (a prompt template, a Unity gotcha workaround, a fix recipe for a recurring URP bug, a pattern that lands first-try after multiple failed approaches), save it as a memory entry IMMEDIATELY — not at session end.

**Trigger phrase:** any time the agent thinks "ok that worked, moving on" — write the memory entry before moving on. The save is ~10 minutes; the payback in the same session is typically ~3× (each subsequent re-use saves ~20 minutes of re-deriving). "Save at the end" is "save never" in practice — by end-of-session you've forgotten which patterns were non-obvious vs. obvious.

The brick breaker UV-baked albedo template memory entry was used 5+ times within the same session it was written. Counterfactual: written at session end → used zero times that session.

## 18. The shell is structure, not polish
Main menu, level/mode select, settings (input sensitivity, volume, invert where relevant), pause, results/progression screens, and persistence are SCHEDULED deliverables: flow skeleton in Loop 2, completed in Loop 3, themed in Loop 4, juiced in Loop 5. They are never "out of scope by default" and never deferred to "if there's time." A shell-less deliverable requires the user to have explicitly chosen "bare prototype" at Loop 1's scope-contract question, recorded in PLAN. History: every pipeline project before this rule (Brick Breaker, DUSKDRIFT, GUSTHOLM, HITOFUDE) shipped shell-less and HITOFUDE's user verdict was "this isn't a game, this is just a prototype."

## 19. Human-path items can only be validated by a human
An in-build bot or AI panel structurally cannot experience: cursor lock/capture, mouse sensitivity, menu navigation by real input, signal legibility/comprehension ("does the lethal thing READ as lethal?" — WHIPLASH shipped a threat that read as a power-up while all ATs passed), spatial orientation, recovery-after-mistake, and difficulty-as-felt. In ai-review/shadow/pure-autonomous modes, any signoff touching these items is recorded in PLAN as `provisional (bot-grounded)` and the loop is NOT fully done until the Human-Path Gate (`checklists/human-path-gate.md`) runs: hand the user a build + the checklist at Loop 2 exit and at Loop 6. HITOFUDE cleared six bot-signed loops with an unlocked cursor and 3×-too-low sensitivity; the bot literally could not notice.

## 20. Assert world state, not state variables
Tests of restart/reset/transition paths must assert POSITIONS AND VISIBLE OUTCOMES, not flags. Jelly Haul's restart "passed" QA (state vars reset) while the truck stayed put — first human contact: "Cant restart." TOPPLE's victory screen leaked live buttons from a previous state. HITOFUDE's finish→Retry instantly re-won at 0.00s because the goal trigger re-fired after reset. Standard guards: goal/win triggers only fire while the flow FSM is in Playing AND run-time ≥ 0.25s; restart tests assert the player's world position moved to spawn and score/timer visibly re-zeroed.

---

# ANTI-PATTERNS

1. **"I'll just add a quick particle effect in Loop 2."** No. Loop 2 forbids particles. The user is judging FEEL. Particles distract from feel judgment.
2. **"The user said it feels okay-ish, that's good enough, let's move on."** No. "Okay-ish" is not Yes. Re-question. Maybe the user is tired and you should pause, not advance.
3. **"I know what's wrong, I don't need to ask."** Even when you know the fix, ASK what the user wants prioritized. Their priority order often surprises you.
4. **"The questionnaire is too long, let me skip a few questions."** Don't. If 7 questions feel like too many, your slice is too big — make a smaller slice next time.
5. **"Let me write a `.md` survey for the user to fill in."** No. Use `AskUserQuestion`. Always.
6. **"This is a prototype, I don't need to broken-check."** Yes you do. The 5-item smoke takes 30 minutes and catches the embarrassing breaks (no console errors, buttons clickable, layout sane, build runs, golden path completes).
7. **"I'll batch all questionnaire feedback into one big edit at the end of the loop."** No. Apply changes between questionnaire rounds. The user needs to feel the previous change before judging the next.
8. **"The albedo looks fine, moving on to normal/roughness gens."** No. Loop 4 requires a verification line in the `## Loop 4 Verification Log` for every albedo — count the UV islands and compare. Vibe-check approval has been caught rubber-stamping critical layout breaks twice across retrospectives. See `loops/loop-4-visuals.md` Step 4.5.
9. **"Menus and settings are polish — we'll add them if there's time."** No. They're Loop 2/3 structure (Op Rule 18). A game that boots straight into an arena with no menu, no pause, and no way to adjust sensitivity is a prototype, and the user will call it one.
10. **"The bot completed the course, so the feel signoff stands."** No. The bot bypasses mouse-look, cursor, menus, and recovery (Op Rule 19). Bot-grounded signoffs on human-path items are provisional until the Human-Path Gate runs. Six green loops with an unlocked cursor is the canonical failure.

---

# INTERVIEW MODE (human / ai-review / shadow / pure-autonomous)

Loop 1 asks the user which interview mode the pipeline should run in. The questionnaire agent branches on the answer:

- **"Human only"** (default) — existing flow. Every questionnaire goes to the actual user via `AskUserQuestion`. The user's answers drive iteration.
- **"AI review"** (PRIMARY AI MODE) — the user STILL plays the game and STILL answers the questionnaire, but **the AI panel reviews the user's playtest video and the panel's verdict drives iteration**. The user's self-report becomes a divergence comparator (ground truth). This mirrors how real game studios run playtests: designers and UX researchers watch the tape, not the player's after-the-fact summary. Frame-grounded review catches what players can't articulate ("I noticed you hesitated 0.5s before every jump at t=12s, t=28s, t=44s — onboarding gap on the jump affordance").
- **"Shadow"** — both. Same recording + dual-questionnaire as ai-review, but the user's answers drive change-apply and the AI verdict is purely advisory + logged. Use to calibrate panels before trusting ai-review on similar projects.
- **"Pure autonomous"** — no human at all. Rare stress-test mode. Lead uses the older `simulated-player` agent (blind persona answering — no video, no human input). Biased toward rubber-stamping; only useful for pipeline regression tests.

## How ai-review (and shadow) actually work

1. User plays this iteration's build AND records a screen+audio capture. Recording length scales with loop:
   - Loops 2-3 (mechanics / content): 30s–3min per iteration is plenty
   - Loops 4 (visuals): 30s–1min showing the hero shot + arenas
   - Loop 5 (juice + audio): 60s–2min showing the moments that have juice on them
   - Loop 6 (handoff): the golden-path session (3–7min)
2. Lead pre-processes via `python ~/.claude/tools/video_prep.py <video> <out_dir>`. **Hybrid pipeline**:
   - **Primary (when `GEMINI_API_KEY` is set + `config.yaml > video_prep.gemini_enabled`):** Gemini ingests the video natively → produces `gemini_analysis.json` (event timeline + audio cues + question-specific observations + key_frame_timestamps). video_prep then extracts only ~5-10 key frames at the flagged timestamps. Manifest's `gemini_mode = true`.
   - **Fallback (no key, or call fails):** ffmpeg adaptive 30-100 frame extraction + optional Whisper transcript. Manifest's `gemini_mode = false`.
   The playtest-reviewer panel branches on `gemini_mode` — it reads the Gemini analysis as primary evidence when present, falls back to all-frames review otherwise.
3. User answers the questionnaire via `AskUserQuestion`. Stored as **ground truth** in PLAN's Autonomous Mode Log.
4. Lead spawns the panel — `playtest-reviewer` agents, one per persona in `config.yaml > panels.loop_<N>`. Each gets the manifest path + the questionnaire + the persona spec. Each reads every frame (Read tool) + the transcript, then answers in-character with frame-timestamp citations.
5. Lead aggregates the panel's answers (majority vote on closed-form, concatenated open-ended, unanimous-yes signoff).
6. **Aggregated AI verdict drives change-apply.** Lead applies changes as usual.
7. Lead computes divergence between AI verdict and human self-report, logs to PLAN. Over time, divergence < `config.yaml > shadow_mode.trust_threshold_pct` indicates "panel trust = high."

## Why this is the right primary AI mode

- **Grounded in observation, not persona-stance-alone.** Panel can't hallucinate; they're reasoning over what actually happened in the recording.
- **Catches blindspots.** Players often can't articulate what felt wrong; designers watching tape can.
- **Cheap.** 60 frames at 1280×720 ≈ 25k tokens vision input + ~5k reasoning per panel member. Two-member panel ≈ $0.30/iteration in Opus 4.7 pricing.
- **Calibration loop.** Side-by-side AI vs human verdict per question reveals where the panel is/isn't aligned, building empirical trust for future projects.
- **Matches the research.** [VLMs hit 89% accuracy on gameplay-bug-frame retrieval over 350 videos](https://arxiv.org/html/2508.04895v1); [Gemini 2.5 sampled 256 frames at 1fps for native video understanding](https://developers.googleblog.com/en/gemini-2-5-video-understanding/); UXAgent's "Agent Interview Interface" mirrors this exact pattern.

Routing happens entirely inside the `questionnaire` agent — the lead and other subagents don't change behavior. Agent roster, panel composition, video-prep settings, and mode safeguards (max 8 iterations per loop, cost cap, signoff bias check) live in `~/.claude/skills/make-game/config.yaml`. See `~/.claude/agents/playtest-reviewer.md` (primary AI mode) and `~/.claude/agents/simulated-player.md` (pure-autonomous fallback).

## Autonomous iteration flow (ai-review specifics)

After Avalaunch validation (2026-06-28), ai-review mode runs as a true closed loop:

1. **Hard video gate at iteration start.** Every Loop 2-5 iteration begins with an `AskUserQuestion` for the playtest recording path. No "if needed" — refusal to provide a path (or explicit "screenshots only" degraded-mode opt-in) blocks the rest of the iteration. See `~/.claude/agents/questionnaire.md` § Mode: ai-review step 1 for the exact prompt shape.
2. **video_prep + Gemini ingest** runs as documented above.
3. **AI panel reviews the tape.** Each persona returns a strict-JSON answer set including a new `decision_for_lead` field (`advance_to_next_loop` / `iterate` / `stall_escalate`). See `~/.claude/agents/playtest-reviewer.md` output schema.
4. **Lead aggregates and acts WITHOUT a human confirm step.**
   - Unanimous `advance_to_next_loop` → mark loop done, signoff git commit if configured, route to next loop.
   - Any `iterate` (within safeguards) → lead auto-applies ALL ranked changes from Step 4. Next iteration's video gate re-fires.
   - Any `stall_escalate` → halt with `## Autonomous Mode Stall — Loop N` block in PLAN, surface to the user.
5. **The Step 5 "Confirm priority with user" check is SKIPPED in ai-review.** It still runs in `shadow` and `human-only`.

## Game-designer-panel agent (formal frameworks lens)

Added to L2/L3 panels mandatorily and L4-L6 panels via `config.yaml > panel_options.include_game_designer_loop{4,5,6}` toggles. Same video-grounded JSON schema as `playtest-reviewer.md` PLUS: explicit framework citations per non-trivial answer (MDA / Flow theory / Schell's Lenses / Game Feel/Swink / Bushnell / Bartle / Kishōtenketsu / Self-Determination Theory) AND for Loop 3 an `interest_curve_observation` field computed from Gemini's `events[]`. See `~/.claude/agents/game-designer-panel.md` for the per-loop lens kits and output schema.

Adds ~$0.20-0.30 per loop iteration when active. Mandatory at L2 ("core verb dynamics") and L3 ("interest curve + pacing"); opt-in at L4-L6 because those loops already have specialist personas (tech-artist / broken-check / etc.) covering their domain.

## Directed Gemini per-persona perception layer

When `config.yaml > directed_gemini.enabled: true` (default), each panel persona spawns a second-stage Gemini call BEFORE reading frames. The same uploaded video is reused via the cached `file_uri` (Gemini Files API holds ~48h), so the marginal cost per persona is small (~$0.05 on Flash). The directive — a persona × loop-specific focused prompt — comes from `~/.claude/skills/make-game/templates/gemini-directives.md`. tech-artist gets "watch for shader artifacts / GI misses / console errors"; creative-director gets "watch for moodboard alignment / hero shots / mood breaks"; level-designer gets "count pattern variety per 10s window / SetPiece distinctness"; etc.

This solves the bottleneck observed in WHIPLASH iter-1: 10 personas all reading the same generic baseline analysis, panel-vs-human MATCH rate at 33%, with the explicit calibration note that the "panel may underweight first-impression friction." With directed analyses, each persona gets a Gemini lens shaped to its own questions — sharper observations, richer per-question evidence, expected MATCH improvement.

Re-firing the same panel against the same video within 48h is essentially free on the upload side — the file URI is still alive, only the new directed calls + Claude reasoning cost. This makes panel re-runs after small code changes cheap.

---

# ROUTING

| Current loop status | Read this file |
|---|---|
| Loop 1 not done | `loops/loop-1-vision.md` |
| Loop 1 done, Loop 2 not done | `loops/loop-2-graybox-feel.md` |
| Loop 2 done, Loop 3 not done | `loops/loop-3-content.md` (Core Content + Game Shell) |
| Loop 3 done, Loop 4 not done | `loops/loop-4-visuals.md` |
| Loop 4 done, Loop 5 not done | `loops/loop-5-juice.md` |
| Loop 5 done, Loop 6 not done | `loops/loop-6-broken-check-handoff.md` |
| Loop 6 done | Project complete. Hand off to user. |

Loop files live at `~/.claude/skills/make-game/loops/`.

---

# TEMPLATES

- `templates/PLAN-template.md` — PLAN doc skeleton with the Status table and per-loop iteration log structure. Copy to project's plan file at Loop 1 entry.
- `templates/questionnaire-bank.md` — example AskUserQuestion call structures per loop type. Use as seeds for the questionnaire agent.
- `templates/answer-to-change-mapping.md` — translation patterns from common user answers to specific parameter changes.
