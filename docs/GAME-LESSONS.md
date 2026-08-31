# Game Lessons — every project in this folder, and what to do about it

Written 2026-08-06 after HITOFUDE (`ai-unity-05-08`) shipped all six make-game-v2 loops
"done" and the user's first real playtest verdict was **"Very very broken … this isn't a
game, this is just a prototype."** That verdict prompted a survey of every game project in
this folder to answer one question: **what does direct building (fable, no pipeline) do
well that the pipeline doesn't, and vice-versa — and how should make-game-v2 change?**

Companion doc: `GAME-PIPELINE-METHODS.md` (build-engine comparison: CLI batch vs bridge vs
v1 vs v2). This doc is about *game outcomes* per project.

---

## Per-project lessons (13 games, 4 methods)

### Direct / freeform (no pipeline skill)

**NEON BREACH** (`ai-unity-24-07`) — FP wave shooter, pure CLI batch, ~2h autonomous.
- Shipped a real shell unprompted: menu, pause, settings sliders, game-over, best-score
  persistence. *Direct building's instinct is "a game has menus."*
- Zero runtime exceptions; single-author coherence (GameConfig.cs = the GDD).
- BUT feel was never human-gated: sensitivity/recoil/mix shipped unverified. Bugs were
  caught only by *reading the PNGs* (white-flood, slider overlap) — screenshots-as-vision
  is load-bearing.

**SPRUNG** (`ai-unity-10-7`) — no-jump physics platformer, freeform, one 6.5h session.
- Freeform re-derived v2's loop *order* for free (graybox → art → juice → QA) but
  reinvented **none of its gates** — its own analysis: 5 of 6 loop-exit gates absent, QA
  "would have been BLOCKED by v1's evidence standards."
- **No human ever played it.** The feel gate was offered once, declined, silently dropped.
  A WHIPLASH-class comprehension failure would have shipped undetected.
- Win: numeric feel gates (FeelConfig + test API asserting apex height to ±0.15m) —
  verify feel with numbers, not vibes.

**HITOFUDE full-game phase** (`ai-unity-05-08`, this week) — after v2 produced a
prototype, direct fable work added in ~1 day what six loops never scheduled: GameFlow FSM,
main menu, level select + unlock progression, settings (sensitivity slider/volume/invert-Y),
pause, results + medals, 6 data-driven courses, ghost replay, best-time persistence.
- The **cursor was never locked** through six signed-off loops — mouse-look was broken for
  a human and no gate noticed, because the bot writes look-direction directly.
- Every "feel" signoff was bot-grounded. The bot cannot experience cursor, sensitivity,
  menu clicks, orientation, or recovery-after-mistake.

### make-game v1 (heavyweight gated pipeline)

**Bridge Builder Academy** (`ai-unity-02-04`) — educational physics puzzle.
- Near-complete shell (menu, level select, stars, progression) — v1's GDD-first shape
  naturally schedules shell screens.
- Headline failure: **the win condition never coupled to the lesson** — a road-only bridge
  3-starred every level; the education was decorative. Gates all passed. → Trivial-solution
  probes must run EARLY, and "code that compiles is not code that works."

**Bridge Lab** (`ai-unity-04-14`) — Poly-Bridge-like, fullest shell of the v1 set.
- Iteration 3 declared READY_TO_SHIP with invisible art (orphaned texture, no scene Volume
  so post never applied) because the mandated visual-QA phase was **silently skipped**.
  → "Deliverable produced" ≠ "specialist review ran." Gates only work if enforced.

**Jelly Haul** (`ai-unity-29-04`) — wobbly-truck physics comedy, v1 team mode.
- First human contact: *"This game sucks. Too slow. Cant restart."* R-restart respawned
  cargo but **left the truck in place** — QA passed it by checking state variables, never
  the truck's world position. → **Assert world state, not state vars.**
- topSpeed silently walked 12→4.5 m/s across tuning rounds, killing the design pillar.
  → Pillar metrics need a floor; tuning must not erode the fantasy.

**Lantern Garden** (`ai-unity-14-05`) — marble roller, v1 full mode.
- Full shell (menu/level-select/settings/pause/skins/stats) BUT live menu buttons threw
  scene-load exceptions on click, and the final independent validator returned HOLD: no
  build binaries existed and a black screenshot had been "approved" as evidence.
  → Fresh-eyes validation catches confirmation bias; test the buttons, not their existence.

**TOPPLE** (`ai-unity-14-07`) — physics demolition, v1 prototype-loop variant.
- Cleanest v1 outcome: full shell, 12/12 ATs after one adversarial round.
- Its two real bugs were both *human-reachable state leaks* (victory screen bleeding
  through with live orphaned buttons; R-during-collapse leaking stale score). Same family
  as Jelly Haul: reset/transition paths need world-state assertions.

**WOBBLEWOOD** (`ai-unity-29-07`) — cozy physics builder, v1 + Blender MCP.
- Decent shell + real art pass. The one HIGH defect: the *taught* cottage collapsed under
  the weakest gust in 1-of-2 identical runs — physics survivability is non-deterministic;
  the tutorial structure must be robust by construction (settle-bonding fixed it).

### make-game v2 (graybox-first, feel-gated)

**Physics Brick Breaker** (`ai-unity-1-6`) — v2 human-interview, the reference v2 run.
- **Strongest juice of all 13 games**: cinematic kill-cams, hit-stop, style meter, synth
  SFX, themes — the dedicated Loop 5 + forbidden lists + per-effect questionnaires work.
- Shell: **none by design** (no menu/pause/settings). v2 called that in-scope-correct.
- Source of Op Rules 10/11/15 (timeScale single-writer, scaled-vs-unscaled, tunables-first).

**DUSKDRIFT** (`ai-unity-27-07`) — FP momentum skiing, v2 + ai-review (Gemini + panels).
- Human verdict stuck at "**still prototype-y**" for three consecutive visual rounds.
  Explicitly scoped out settings/level-select/meta-progression — per v2's own defaults.
- Gemini hallucinates (phantom audio, wrong numbers); the panel-arbitrates-Gemini layer is
  load-bearing. Telemetry can pass while player-experience fails.

**GUSTHOLM** (`ai-unity-31-07`) — cozy sky-islet stacking, v2 + ai-review, editor never opened.
- All 6 loops unanimous, both ship gates green, gorgeous dusk ceremony — and still
  "prototype-plus" shell (no settings menu, no level select, by scope).
- Physics lesson: rigid stacks have a stick/slip knife-edge — pre-authorized soft-settle
  beats fighting raw physics. QA bounds need chaos headroom (flaky gates were re-bumped 5×).

**WHIPLASH** (`ai-unity-17-06`) — one-verb arcade, v2 × 3 full cycles, tape-checkpoint protocol.
- The marquee lesson: a lethal threat **read as a power-up** while every acceptance test
  passed — "ATs verify plumbing, not comprehension." Legibility is a GATE, not polish.
- Only v2 game with a real shell (pause, settings, cursor confinement) — but it took three
  full cycles and an unusually engaged user to get there.
- The played tape is the only binding feel gate.

**HITOFUDE v2 phase** (`ai-unity-05-08`) — FP grapple platformer, v2 pure-autonomous.
- All six loops signed off; user verdict: "very very broken … just a prototype."
- Three compounding causes: (1) v2 never schedules a shell — Loop 2 *forbids* menus, Loop 6
  puts settings *out of scope*; (2) autonomous mode's bot never exercises the human path
  (cursor, sensitivity, markers, recovery); (3) bot-grounded signoffs were treated as final.

---

## The verdict: fable-direct vs the pipeline

**The hypothesis "fable knows to build a complete game, the pipeline doesn't" is right —
with one refinement: it's specifically make-game-v2 that produces shell-less prototypes,
and it does so BY DESIGN, not by accident.**

| Dimension | Direct fable (no pipeline) | make-game v1 | make-game v2 |
|---|---|---|---|
| Game shell (menu/settings/pause/progression) | ✅ builds it unprompted (NEON BREACH, SPRUNG, HITOFUDE-full) | ✅ scheduled by GDD shape | ❌ **structurally excluded** — Loop 2 forbids menus, Loop 1 suggests cutting settings, Loop 6 scopes them out |
| Juice / polish discipline | ⚠️ ad-hoc, decent (evidence-driven at best) | ⚠️ present, uneven | ✅ **best in class** — dedicated Loop 5, Op Rules 10/11/15, per-effect questionnaires, forbidden lists stop polish leak |
| Feel iteration before art | ⚠️ sometimes (numeric gates in SPRUNG) | ❌ tends to build past feel | ✅ graybox-first is the core idea and it works (WHIPLASH fiero with zero art) |
| Human-facing correctness (cursor, sensitivity, readability, recovery) | ❌ unverified unless human plays | ❌ state-var QA misses it (Jelly Haul) | ❌ **worst in autonomous mode** — bot bypasses the entire human path (HITOFUDE) |
| Evidence discipline / anti-rubber-stamping | ❌ none (SPRUNG: 5 of 6 gates absent) | ✅ strongest (fresh-eyes validator, Writer≠Validator) | ✅ good (broken-check, panels) |
| Coherence & speed | ✅ single author, fastest | ❌ multi-agent dilution, heaviest | ⚠️ medium |
| Comprehension / legibility of game signals | ❌ untested | ❌ untested (Bridge Builder lesson decorative) | ⚠️ only via tape checkpoints (WHIPLASH invented it) |

**Cross-cutting laws (every retro converges on these independently):**
1. **Eyes-on/video verification is the only trustworthy visual QA channel.** Logs and
   state vars pass while the screen is wrong (Bridge Lab invisible art, NEON BREACH
   white-flood, Bridge Builder non-collapsing demo).
2. **Assert world state, not state variables** — especially restart/reset/transition paths
   (Jelly Haul truck, TOPPLE stale score, HITOFUDE instant re-win).
3. **The bot/AI panel cannot validate the human path.** Cursor lock, sensitivity, menu
   clicks, signal legibility, recovery, difficulty-as-felt — only a human. Every
   bot-grounded signoff on these is provisional.
4. **Comprehension is a gate:** does the player READ the game correctly? (WHIPLASH
   power-up-that-kills, brick kinds identical, HITOFUDE "red dots make no sense".)
5. **Shell is structure, not polish.** Games that scheduled it early shipped it; games
   that deferred it never got it.
6. Pure CLI batch (Method A) is the right build engine; unity-bridge's focus-stall was the
   #1 wall-clock villain in three separate projects.

---

## The update applied to make-game-v2 (2026-08-06)

Design principle: **keep v2's gates and juice discipline (its proven strength), adopt
direct-building's definition of "done" (a complete game), and close the human-path hole.**

1. **Scope contract at Loop 1.** New mandatory question: "Complete small game (default) or
   bare prototype?" A shell-less result must now be an explicit, recorded user choice —
   never a silent default. The "out of scope" example list no longer seeds "settings menu"
   as a suggested cut.
2. **Loop 2 builds a flow skeleton** (allowed, and required): GameFlow FSM
   (Menu→Play→Pause→Results), cursor lock/free policy, gameplay-input gating, restart that
   provably resets world state. Unthemed placeholder screens. Rationale: cursor/pause/restart
   ARE feel — HITOFUDE's "sensitivity" complaint was actually an unlocked cursor.
3. **Loop 3 becomes "Core Content + Game Shell."** After content exists: main menu, level
   select + unlock progression, settings (sensitivity/volume/invert where relevant),
   results/win screen with progression hooks, persistence. Exit gate now includes "boots to
   menu, fully navigable, progression persists across restart." Loop 4 Step 8 themes these
   screens; Loop 5 juices them (both already existed — they finally have something to theme).
4. **Human-Path Gate** (new checklist `checklists/human-path-gate.md`): mandatory at first
   playable (Loop 2 exit) and at Loop 6, IN ALL MODES. In ai-review/autonomous modes the
   pipeline hands the user a build and a 10-item checklist instead of self-certifying; the
   affected signoffs are marked `provisional (bot-grounded)` in PLAN until a human confirms.
5. **Broken-check expanded 5→8 items:** + boots-to-menu-and-navigable, + settings-apply-
   and-persist, + restart-does-not-instantly-rewin (world-state assertion). Loop 6's
   "NOT in scope" list no longer excludes the settings menu (it's Loop 3 scope now).
6. **New Op Rules:** #18 shell-is-not-polish; #19 human-path-items-need-a-human (bot
   signoffs provisional); #20 assert-world-state-not-state-vars.
7. **Shell crib sheet** added to Loop 3: runtime uGUI gotchas from HITOFUDE (EventSystem +
   `InputSystemUIInputModule.AssignDefaultActions()` or clicks silently fail in builds;
   `DefaultControls.CreateSlider` then reskin; custom toggle over DefaultControls' toggle;
   TMP default font has no CJK; cull gameplay-gizmo layers behind menus; goal triggers
   guarded by flow-state + min-run-time; `RebindCourse()` after world rebuilds; data-driven
   CourseDef catalog so "add a course = add data").
