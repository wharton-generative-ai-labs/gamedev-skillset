# Loop 3 — Core Content + Game Shell

**Goal:** 5-15 minutes of playable content using the locked-feel mechanics, wrapped in a complete (still-unthemed) game shell. Still graybox — no visuals yet.

**Exit gate:** User answers "Yes, move on to visuals" after a full playthrough that starts at the MAIN MENU: boots to menu → select level/mode → play → results → progression persists across a full quit+relaunch.

**Why the shell lives here (Op Rule 18):** level select needs the levels (content), progression needs win states (content), settings need the tunables (locked in Loop 2). Content and shell are one deliverable — "the game" — and Loop 4 needs the shell to exist so it can theme it. Every earlier project that deferred the shell (Brick Breaker, DUSKDRIFT, GUSTHOLM, HITOFUDE) shipped without one.

---

## Forbidden in Loop 3

Same as Loop 2 — shaders, particles, post, SFX, music, animation polish. Plus:

- **Changing the core verb / controller.** Feel was locked in Loop 2. If you start re-tuning physics in Loop 3, you've broken the contract. If the user wants a feel change, drop back to Loop 2.
- **Adding net-new mechanics.** Variations on the core verb (different enemy types, different hazards, different power-ups, different rules per arena) are fine. A whole new verb is not.

---

## What gets built

**For handcrafted content:**
- 3-5 additional arenas/levels (depending on level length)
- Difficulty curve: each new arena introduces ONE new wrinkle on the core verb
- Level transitions / progression flow
- Persistence between levels (score, lives, unlocks) if applicable
- A "campaign complete" or "you survived N waves" end state

**For procedural content:**
- The proc-gen rules / parameters
- Difficulty ramp (waves get harder, levels get longer, hazards multiply)
- A 5-7 minute session arc (clear early-mid-late beats)
- A score / death state that loops back to a "run again" prompt

**The game shell (MANDATORY unless Loop 1 scope contract = bare-prototype):**

Builds on Loop 2's flow skeleton. Still UNTHEMED — default TMP + flat panels; Loop 4 Step 8 themes it.

- **Main menu** — Play, Settings, Quit. (Play routes to level select when one exists.)
- **Level/mode select** — one card per level/course: name, locked/unlocked state, best score/time, medal if earned. Finish level N → unlock N+1.
- **Settings screen** — input sensitivity slider (sharing the same persisted value as Loop 2's live adjust), master volume, invert-Y where relevant. Apply immediately; persist in PlayerPrefs.
- **Results screen** — outcome, score/time, best-so-far + "NEW BEST", then Retry / Next / Menu.
- **Persistence** — best scores/times, unlock state, settings. PlayerPrefs is enough.
- **Progression hook matched to the core fantasy** — pick the cheapest one that reinforces the verb: medals per level (time/score tiers), a ghost replay of your best run (record positions at ~0.08s intervals → replay as a marker), or an escalating unlock chain.

### Shell implementation crib (Unity runtime-built UI — every item below has bitten a real project)

- **EventSystem + `InputSystemUIInputModule` with `module.AssignDefaultActions()`** — without AssignDefaultActions, buttons silently don't click in built players under the Input System. Canvas needs a `GraphicRaycaster`.
- **`DefaultControls.CreateSlider(new DefaultControls.Resources())`** gives a fully-wired runtime slider; reskin via `transform.Find("Fill Area/Fill")` etc. Its `CreateToggle` is fiddly — build a simple ON/OFF Button toggle instead.
- **TMP's default font has NO CJK glyphs** — kanji/hanzi render as tofu boxes. Latin wordmark or import a CJK TMP font asset.
- **Menus draw over the live frozen world** — bright gameplay gizmos (targets, pickups) bleed through the dim veil. Cull their layers from the camera while in menus (`cam.cullingMask &= ~mask`), restore on Playing.
- **GameFlow owns everything global** (Op Rule 10): cursor, `Time.timeScale`, input gate, gizmo culling — all set in its state transitions, nowhere else.
- **Freezing the player:** `Rb.isKinematic = true` in menus; guard velocity writes with `if (!rb.isKinematic)` or you spam "Setting linear velocity of a kinematic body" warnings.
- **World rebuild for level switching:** build each level + its scenery under ONE destroyable root; switching = `Destroy(root)` + rebuild + a `RebindCourse()`-style re-acquire on any manager that cached scene objects in `Start()`. Data-drive levels via a `CourseDef[]`/`LevelDef[]` catalog so "add a level = add data."
- **Win-trigger guards** (Op Rule 20): goal fires only while flow-state == Playing AND run-time ≥ 0.25s. HITOFUDE's finish→Retry instantly re-won at 0.00s without these.
- **Headless shell verification:** add a `-menushot` autotest flag — a driver that cycles each menu screen and `ScreenCapture.CaptureScreenshot`s it in the windowed built player. Lets the lead eyeball every screen from the CLI without a human. Also add a `-course N` / `-level N` flag so the bot can verify every level is completable.

---

## The questionnaire pattern in Loop 3

Loop 3 questionnaires focus on **content variety, pacing, difficulty curve, and the 5-7 min target.**

### Standard content-questionnaire structure (all via `AskUserQuestion`)

**Variety:**
- "Across the arenas/waves, did you encounter enough mechanical variety?" Likert (same-thing-repeated / a little variety / right / overwhelming / chaotic)
- "Which arena/wave did you enjoy MOST? Why?" — single-select + open follow-up
- "Which arena/wave did you enjoy LEAST? Why?" — single-select + open follow-up

**Pacing:**
- "How did the first minute feel?" multi-choice (too-slow-easing-in / right / thrown-in-too-fast)
- "How did the last minute feel?" multi-choice (anticlimactic / right-climax / overwhelming-quit)
- "Was there a point where you got bored or wanted to skip?" Y/N + which moment

**Difficulty curve:**
- "How did difficulty progress?" multi-choice (flat-too-easy / flat-too-hard / smooth-ramp / spiky-uneven)
- "Did you die / fail at expected points or unexpected ones?" multi-choice (expected-fair / unexpected-cheap / didn't-die)

**Duration:**
- "How long did the session feel? (Target is 5-7 min)" Likert (too-short / a-bit-short / right / a-bit-long / too-long)
- "Would you want to play another session right now?" multi-choice (yes-eagerly / yes-out-of-curiosity / maybe-later / no)

**Open:**
- "What's one mechanic or arena variation you wish existed?" — open

**Shell (ask once the shell exists):**
- "Menu → play → results → next flow: any friction?" multi-choice (smooth / a-click-too-many / confusing / broken-somewhere)
- "Settings: does the sensitivity range cover your comfortable value with room to spare?" multi-choice (yes / pinned-at-an-extreme / didn't-try)
- "Does progression (unlocks / best times / medals) make you want one more run?" Likert 1-5

**Signoff (always last):**
- "Are you ready to move on from content+shell to visuals?"
  - "Yes — content and shell are locked, let's polish the look"
  - "Almost — add 1-2 more arena variations first"
  - "No — content needs more work / restructuring"

---

## Procedure

1. **Read PLAN doc.** Confirm Loop 2 `done`. Reference the locked feel constants and the Loop 1 scope contract.

2. **Build content slice 1** — 1-2 new arenas OR proc-gen v1. Then **build the shell around the content** (see "The game shell" above) — shell before more content: it changes how every subsequent slice is playtested (from the menu, like a player).

3. **User plays through.** Run content questionnaire.

4. **Apply iterations** based on answers — typically: re-balance difficulty curve, swap arena order, add/remove a wrinkle, retune proc-gen parameters.

5. **Append iteration log to PLAN under `## Core Content (Loop 3)`:**
   ```
   ### Iteration N
   - Built: <arenas/proc rules added>
   - Questionnaire answers: <summary>
   - Proposed changes: <list>
   - Applied: <list>
   ```

6. **Repeat until full 5-7 min playthrough + user signoff.**

7. **On signoff:** mark Loop 3 `done`. Read `loops/loop-4-visuals.md`.

---

## When the user wants to change feel during Loop 3

This will happen. The user plays through 4 arenas and says "actually the jump feels off in the tight arena." Two options:

1. **Minor tweak, no regression risk:** apply it, note it in Loop 3 log, continue. (e.g. `coyoteTime` 0.12 → 0.15.)
2. **Significant change:** drop back to Loop 2. Mark Loop 2 status `in-progress (re-opened)` in the Status table. Run a Loop 2 questionnaire. When the user re-signs-off Loop 2, return to Loop 3 where you left off.

Don't pretend Loop 2 is locked when it isn't. Honest pipeline state > shipping speed.

---

## Common pitfalls

- **Building 5 arenas before showing the user anything.** Build 1-2, show, iterate. Then 1-2 more. Never batch all content.
- **Designing levels for visuals you don't have yet.** "This room will look great with a stained glass window" — irrelevant in Loop 3. Design for mechanics. Visuals come Loop 4.
- **Letting proc-gen complexity creep.** A working proc-gen v1 with 3 rules is better than a clever v2 with 12 rules. Iterate from the simple version.
- **Deferring the shell to "after visuals."** Then Loop 4 has nothing to theme, Loop 5's UI-juice pass has nothing to juice, and the shell either never ships or ships unpolished.
- **Trusting bot difficulty stats.** High bot death counts on special mechanics (fading/moving/timed elements) are usually bot artifacts (it re-targets things that vanished), not human difficulty. Never tune difficulty from bot deaths without a human check (Op Rule 19).
- **No trivial-solution probe.** Before signoff, actively try to cheese each level (spam one action, skip the mechanic, exploit geometry). Bridge Builder Academy's whole lesson layer was decorative because a road-only bridge 3-starred every level and nobody probed for it until post-ship.
