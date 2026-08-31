# Build: <project name>

> PLAN doc for a make-game prototype. This file is the single source of truth — there is no `pipeline-state.json`.

## Status

| Loop | Status | User signoff date |
|---|---|---|
| 1 Vision | not-started | — |
| 2 Graybox Feel (+ flow skeleton) | not-started | — |
| 3 Core Content + Game Shell | not-started | — |
| 4 Visuals | not-started | — |
| 5 Juice + Audio | not-started | — |
| 6 Broken-Check + Handoff | not-started | — |

Status values: `not-started`, `in-progress (iter N)`, `done`, `done (provisional — bot-grounded)`, `in-progress (re-opened)`.

`done (provisional — bot-grounded)` = the loop's gates passed but human-path items (cursor, sensitivity, real-input feel, legibility, difficulty) were validated only by the bot/panel (Op Rule 19). Upgrade to `done` after the Human-Path Gate (`checklists/human-path-gate.md`) passes with a real human.

---

## Vision (Loop 1)

> Filled at end of Loop 1.

- **Working title:**
- **Core verb:**
- **Must-feel-like pitch:**
- **Reference games:**
  -
  -
- **Platform:**
- **Playability target:**
- **Scope contract:** <complete-game (DEFAULT: menu, level select + progression, settings, pause, results, persistence) | bare-prototype (explicit user opt-out — record their words)>
- **Out of scope:**

### Asset-Decision Statement (Loop 1)

> Drives which skills load at Loop 4-5 entry. Don't skip — the brick breaker session shipped "textured cubes" because this question was never asked.

- **Custom 3D models needed?** <yes / probably / probably-not / no>
  - If yes/probably → load `/3d-modelling` + `/uv-unwrapping` at Loop 4 entry; Blender MCP on lead thread
- **Custom textures needed?** <yes / probably / probably-not / procedural-only>
  - If yes/probably → load `/texturing` at Loop 4 entry; gen-image pipeline planned
- **Audio approach?** <procedural-synth / curated-free-SFX / mix / no-audio>
  - Drives Loop 5 audio path
- **UI font?** <custom-TMP-asset / TMP-default / let-Claude-decide / text-light>
  - Loop 4 wires accordingly. **TMP is mandatory regardless** — this question is only about whether to install a custom font asset.

### Tooling Preferences (Loop 1)

- **Git workflow:** <commit-at-signoff / git-but-no-auto-commit / no-git / init-git-now-and-commit>
  - If `commit-at-signoff` or `init-git-now-and-commit`: every loop's signoff runs `git add . && git commit -m "<loop name> — signoff"`. Six commits over the project.
  - If `no-git`: skip all commit commands silently.
- **Interview mode:** <human-only / ai-review / shadow / pure-autonomous>
  - `human-only` (default): questionnaire agent calls `AskUserQuestion` directly; user's answers drive iteration.
  - `ai-review` (primary AI mode): user plays AND records video; user answers questionnaire as ground truth; `playtest-reviewer` panel watches recording via `video_prep.py` and the AI verdict drives iteration. See `~/.claude/agents/playtest-reviewer.md`.
  - `shadow`: same as `ai-review` BUT the user's answers drive iteration; AI verdict logged for divergence analysis. Used to calibrate the panel before trusting `ai-review`.
  - `pure-autonomous`: no human input at all; lead uses `simulated-player` (blind, no video). Rare stress-test mode; biased toward rubber-stamping. See `~/.claude/agents/simulated-player.md`.

---

## Graybox Feel (Loop 2)

### Iteration 1
- **Build slice:** initial controller + camera + 1 test arena + minimal UI + win/lose
- **Questionnaire answers:**
- **Proposed changes:**
- **Applied:**

### Iteration 2
- **Build slice:**
- **Questionnaire answers:**
- **Proposed changes:**
- **Applied:**

<!-- Add more iterations as needed -->

### Locked-feel constants (at signoff)
Record the final controller / camera / physics values so Loops 3-5 don't drift.

- `accel = `
- `maxSpeed = `
- `jumpImpulse = `
- `gravityScale = `
- `coyoteTime = `
- `cameraFollowDistance = `
- `cameraDampingPos = `
- `cameraDampingRot = `
- (etc.)

---

## Core Content + Game Shell (Loop 3)

### Iteration 1
- **Built:**
- **Questionnaire answers:**
- **Proposed changes:**
- **Applied:**

### Final content inventory (at signoff)
- Arenas / levels: <count + brief description each>
- Proc-gen rules (if applicable):
- Total playable duration:

### Shell inventory (at signoff — all mandatory unless scope contract = bare-prototype)
- Main menu: <built | n/a>
- Level/mode select + unlock progression: <built | n/a>
- Settings (sensitivity / volume / invert): <built | n/a>
- Results screen (+ Retry / Next / Menu): <built | n/a>
- Persistence (bests, unlocks, settings survive quit+relaunch): <verified | n/a>
- Progression hook (medals / ghost / unlock chain): <which one>
- Every level bot-completable (`-level N` runs): <N/N pass>
- `-menushot` captures reviewed: <date>

---

## Visuals (Loop 4)

### Art Bible (Loop 4)

> Generated at Step 1 of Loop 4 procedure, BEFORE any asset gen. Locks the visual contract.

- **Moodboard image path:** `Assets/Textures/_moodboard.png`
- **Palette (6 hex codes):**
  - Color 1 — `#______` — role:
  - Color 2 — `#______` — role:
  - Color 3 — `#______` — role:
  - Color 4 — `#______` — role:
  - Color 5 — `#______` — role:
  - Color 6 — `#______` — role:
- **Emission policy:** <which surfaces glow vs catch light>
- **Font policy:** <TMP font asset name + per-element weights>
- **Material rendering modes (visual language):**
  - Opaque = ...
  - Transparent = ...
  - Emissive = ...
- **No-go list:** <explicit cuts>

### Asset Manifest (Loop 4)

| Asset | Kind | Path | Status |
|---|---|---|---|
| <name> | texture / mesh / font / shader | <path> | planned / generated / imported / wired |

### Loop 4 Verification Log

> Mandatory per Step 4.5 of `loops/loop-4-visuals.md`. After every albedo gen, write one PASS/FAIL line BEFORE running any downstream (normal/roughness/emission) gen for that surface. FAILed surfaces re-gen the albedo with stricter prompt — downstream gens are blocked until PASS.

```
<YYYY-MM-DD HH:MM> floor albedo: <N expected> vs <N visible> — PASS|FAIL — <note>
<YYYY-MM-DD HH:MM> wall albedo: ...
<YYYY-MM-DD HH:MM> Iron albedo: ...
```

### Loop 4 Decisions

> Record any opt-outs from the recommended agent delegation here, with reasoning.

- Tech-artist agent at Step 5: <used / opted-out, reason>
- Visual-qa agent at Step 9: <used / opted-out, reason>

### Hero area
- **Selected hero area:** <description>
- **Why this area:** <typically: player's first 30s of view>

### Iteration 1 (hero shot)
- **Built:**
- **Screenshots:**
- **Questionnaire answers:**
- **Proposed changes:**
- **Applied:**

### Iteration N (full game)
- **Cloned technique to:** <other areas>
- **Cohesion questionnaire answers:**
- **Proposed changes:**
- **Applied:**

### Visual style snapshot (at signoff)
- Shader: <name + key knobs>
- Lighting recipe: <dir light angle/color/intensity + ambient>
- Post-processing volume:
- Skybox:
- Models (counts by category):

---

## Juice + Audio (Loop 5)

### Iteration 1 — <effect category>
- **Built:**
- **Questionnaire answers:**
- **Proposed changes:**
- **Applied:**

<!-- One iteration per effect category, typically -->

### Audio inventory (at signoff)
- BGM clip(s):
- SFX clips by event:
- Volume mix (Master / SFX / Music):

### Juice inventory (at signoff)
- Particle systems by event:
- Screen-shake intensities:
- Hit-stop durations:
- Animation polish list:

---

## Broken-Check + Handoff (Loop 6)

### Broken-check results

```
1. Console errors:        PASS | FAIL
2. Buttons clickable:     PASS | FAIL
3. UI layout sane:        PASS | FAIL
4. Build runs:            PASS | FAIL
5. Golden path playable:  PASS | FAIL
```

Iterations until all 5 PASS: N

### Final user feedback
- Fun: X/10
- Looks: X/10
- 5-7 min target met: Y/N
- Issues during play:
- Continuation ideas (for future projects):

### Build artifacts
- Windows: `<path>`
- WebGL: `<path or URL>`
- Other:

---

## Playtest Recordings (only filled if Loop 1 Interview mode = ai-review or shadow)

> One row per Loop 2-5 iteration. Required for AI-review / shadow modes — the AI panel review depends on these.

| Loop | Iter | Video path | Pre-processed dir | Frame count | Transcript? | Notes |
|---|---|---|---|---|---|---|
| 2 | 1 | <path/to/video.mp4> | .playtests/loop2-iter1/ | 60 | yes | 90s playthrough |
| 2 | 2 | <path> | .playtests/loop2-iter2/ | 40 | no | 45s — paddle-feel iteration |
| 3 | 1 | <path> | .playtests/loop3-iter1/ | 80 | yes | 4 min full content pass |

The lead runs `python ~/.claude/tools/video_prep.py <video> <out_dir>` to produce each row's pre-processed dir. The AI panel reads the dir's `manifest.json`, then `Read`s each frame.

---

## Autonomous Mode Log (only filled if Loop 1 Interview mode != human-only)

> Per loop, per iteration. Tracks the AI panel verdict + (in ai-review/shadow modes) the per-question divergence vs the human's self-report. Drives both change-apply and future panel calibration.

### Loop 2 — Iteration 1
- **Mode:** ai-review / shadow / pure-autonomous
- **Panel:** systems-designer + player-advocate + game-designer-panel (game-designer-panel mandatory at L2/L3)
- **Video:** `.playtests/loop2-iter1/manifest.json` (60 frames, transcript yes)
- **Human self-report (ground truth — for divergence only):**
  - Q1 movement: right
  - Q2 top-speed: a-bit-slow
  - Q3 jump-weight: right
  - Signoff: almost
- **AI panel verdict (drives change-apply in ai-review / pure-autonomous; advisory in shadow):**
  - Q1 movement: right (cite t=4s, t=22s — paddle tracks input cleanly; game-designer: Flow theory — clear goal + immediate feedback satisfied)
  - Q2 top-speed: a-bit-slow (cite t=11s, t=28s — ball overshoots margin by 2× the visible width; game-designer: Schell #22 Lens of Control — player control feel degraded at speed)
  - Q3 jump-weight: right (cite t=33s — recovery feels controlled; game-designer: Game Feel/Swink — weight reads as intentional)
  - Signoff: no (cite t=48s — visible hesitation before each launch suggests onboarding gap)
  - **`decision_for_lead` (aggregated per-persona):** iterate (3× iterate from panel; no advance, no stall)
- **Per-question divergence (vs human ground truth):**
  - Q1: MATCH
  - Q2: MATCH
  - Q3: MATCH
  - Signoff: DIVERGENCE (human=almost, AI=no) — AI surfaced an onboarding observation the human didn't flag
- **Cost:** $X.XX
- **Cumulative loop cost:** $X.XX / cap $5.00
- **Stall (if any):** —
- **Auto-apply outcome (ai-review):** Step 4's ranked changes auto-applied (no human confirmation). Iteration 2 video gate fires at next questionnaire invocation.

### Loop 2 — Iteration 2
- **Mode:**
- **Panel:**
- **Video:**
- **Human self-report:**
- **AI panel verdict:**
- **Divergence:**
- **Cost:**

<!-- Repeat per iteration. Loops 3, 4, 5 mirror this shape. -->

### Loop 6 — adversarial passes (ai-review / pure-autonomous only)
- **Pass 1 verdict:** PASS / FAIL — <bugs found, with frame timestamps>
- **Pass 2 verdict (if needed):**
- **Final ship status:** AI-shipped / AI-shipped human-review-recommended / autonomous-stall

### Panel calibration summary (shadow mode rolling)
- **Iterations logged:** N
- **Per-question MATCH rate:** XX%
- **Trust verdict:** high / low (per `config.yaml > shadow_mode.trust_threshold_pct`)
- **Notes:** <patterns observed — e.g., "panel consistently flags onboarding issues the user doesn't self-report; trust the panel for player-advocate questions">


