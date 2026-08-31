# Loop 2 — Graybox Feel

**Goal:** The core verb FEELS GOOD before any visuals or content scaling.

**Exit gate:** User answers "Yes, move on to content" to the final `AskUserQuestion` signoff.

**This is the most important loop in the pipeline.** A great-feeling graybox prototype can survive late-loop changes. A bad-feeling graybox prototype cannot be saved by polish.

---

## Forbidden in Loop 2

- Shaders beyond default (URP/Lit, Unlit, or web rectangles + lines)
- Particle systems
- Post-processing
- SFX or music
- Animation polish (idle bobs, win flourishes, etc.)
- Multiple levels or arenas (one is enough — make it varied enough to test the core verb under load)
- UI polish / theming of any kind (the flow skeleton's screens stay UGLY placeholder panels)
- Level select, settings CONTENT beyond a sensitivity control, progression — those are Loop 3
- Models — primitives only (Cube, Sphere, Capsule, Plane). For web, rects and circles.
- Textures beyond solid colors
- **Legacy `UnityEngine.UI.Text` — HARD FORBIDDEN. Use TextMeshPro from the very first text component you create.** Even in graybox. The font asset setup is one extra minute; the visual return (outline, drop shadow, gradient, kerning, no aliasing on big glyphs) is permanent. Shipping a build with legacy `Text` looks amateur-hour regardless of how polished Loop 4 is. Use `TMPro.TMP_Text` / `TextMeshProUGUI`. The default `LiberationSans SDF` asset is acceptable in graybox; the custom font asset (if any) comes from the Loop 1 asset-decision answer and is wired in Loop 4.

If the user asks for any of these, gently push back: "Those go in Loop 4 or 5. Right now we're locking the feel — keeping it ugly so we can iterate fast." For the TMP rule specifically: don't push back — just use TMP, even if the user says "legacy Text is fine for graybox." It isn't.

---

## What gets built in Loop 2

1. **Player controller** — input → motion. Whatever the core verb requires (move + jump, move + shoot, single-button reflex, etc.).
2. **Camera** — follow camera or fixed, whichever the genre wants. Tunable distance, height, damping.
3. **One test arena** — a SINGLE space that exercises the core verb under multiple conditions:
   - Open area (test base feel)
   - Tight area (test precision)
   - At least one obstacle or hazard the verb must overcome
   - At least one "reward moment" (collectible, enemy, goal) to test the satisfaction loop
4. **Minimal UI** — score / timer / health (whichever applies), start button, restart button.
5. **Win/lose conditions** — even if simple, the loop must close. Player can win or lose, then restart.
6. **Flow skeleton (MANDATORY unless Loop 1 scope contract = bare-prototype; Op Rule 18).** Not themed menus — the STRUCTURE the game will live in, because parts of it ARE feel:
   - **GameFlow FSM** — one component owning `MainMenu → Playing → Paused → Results` state. It is the single writer for `Time.timeScale` pause, cursor state, and a gameplay-input gate (`InputRouter.Enabled`-style flag the controller respects). (Op Rule 10: one owner, or these globals get stomped later.)
   - **Cursor policy** — for any mouse-look game: locked+hidden in Playing, free in menus, re-capture on click (alt-tab recovery). An unlocked cursor makes mouse-look feel broken and gets misdiagnosed as bad sensitivity — HITOFUDE cleared six loops this way.
   - **Sensitivity control** — expose look/aim sensitivity as a live-adjustable value (scroll wheel or debug key is fine here; the settings slider comes in Loop 3), persisted to PlayerPrefs.
   - **Pause (Esc) + restart + placeholder results** — ugly gray panels with default TMP text. Restart must provably reset WORLD state (player position, score, timer), and win triggers must be guarded by flow-state + minimum run-time so finish→retry can't instantly re-win (Op Rule 20).
   - Keep the in-build bot able to bypass the menu (boot straight to Playing under `-autotest`).

That's it. ~300-500 lines of code typically. Should build in 1-2 hours of dev work.

---

## The questionnaire pattern in Loop 2

After each build slice, run a Feel Questionnaire via `AskUserQuestion`. Tailor questions to what was just built or last changed.

### Standard feel-questionnaire structure

Adapt these questions to the specific game. **All via `AskUserQuestion`** — one tool call per question OR a multiQuestion call for the batch.

**Movement/control:**
- "How does the primary input feel?" — Likert 1-5 (numb / sluggish / right / twitchy / unstable)
- "How is top speed / response magnitude?" — Likert 1-5 (too slow / a bit slow / right / a bit fast / unmanageable)

**Verb-specific (pick what applies):**
- For platformers: "Jump weight" Likert (anchor / heavy / right / light / balloon); "Coyote time" multi-choice (missed fair jumps / right / jumped from thin air)
- For shooters: "Recoil/kickback" Likert; "Time-to-kill" Likert (instant / too fast / right / too slow / sponges); "Aim assist" multi-choice (none-needed / would-help / on-and-too-strong)
- For 1-button reflex: "Input window leniency" Likert; "Failure feels" multi-choice (cheap / fair / forgiving)
- For physics-based: "Weight/mass read" Likert (feather / light / right / heavy / lead); "Momentum retention" Likert (skating / right / sticky)

**Camera:**
- "Camera distance" Likert (too close / close / right / far / too far)
- "Camera responsiveness when player accelerates" multi-choice (lags-and-loses-player / right / snaps-and-jitters)

**Reward/feedback:**
- "When you triggered <reward action>, did it feel satisfying?" Likert 1-5
- "What about <reward action> would improve it?" multi-choice (more impact / clearer audio cue — wait that's juice, skip / faster response / more numeric reward / nothing)

**Open:**
- "Did anything feel unfair, cheap, or unsatisfying?" — open
- "What's the ONE thing you'd change first?" — open

**Signoff (always last):**
- "Are you ready to move on from feel to content/levels?"
  - "Yes — feel is locked, build more content"
  - "Almost — one or two more tweaks"
  - "No — keep iterating feel"

### Translating answers to changes

After every questionnaire, write a `### Iteration N — Proposed changes` section in the PLAN doc:

```markdown
### Iteration 3 — Proposed changes

Driven by Q1 (input feel: 2/sluggish) and Q3 (jump weight: 4/light):
1. Bump `accel` from 18 to 24 (responsiveness Q1)
2. Bump `gravityScale` from 1.0 to 1.4 (jump weight Q3)
3. Lower `jumpImpulse` from 7 to 6.2 (compensate jump arc for higher gravity)

Driven by Q9 (open: "the rebound off walls is mushy"):
4. Add wall-impact bumper logic — small reflect with min outgoing speed

Priority order: 1 > 2 > 3 > 4 (Q9 is a stretch, others are blockers).
```

Then use `AskUserQuestion` ONE more time:
- "Apply these changes? In what order?"
  - "All 4, in proposed order"
  - "Top 3 only — skip wall bumper"
  - "Just #1 and #2 first, let me retest"
  - "Different priorities (describe)"

Then apply, rebuild, re-questionnaire.

---

## Procedure

1. **Read PLAN doc.** Confirm Loop 1 is `done` and Vision section exists.

2. **Build the initial graybox** — controller + camera + 1 arena + minimal UI + win/lose. Use primitives only. Default lit material. ~1-2 hours.

3. **Run iteration 1 questionnaire** via `AskUserQuestion`. Use the questionnaire agent OR generate questions inline following the structure above.

4. **Process answers** → propose changes → confirm with user → apply.

5. **Append to PLAN under `## Graybox Feel (Loop 2)`:**
   ```
   ### Iteration N
   - Build slice: <what was added/changed>
   - Questionnaire answers: <summary>
   - Proposed changes: <list>
   - Applied: <list>
   ```

6. **Re-run questionnaire** after applying. The next questionnaire focuses on the changed areas + signoff question.

7. **Repeat until user signs off.** No iteration cap.

8. **Human-Path Gate (MANDATORY, all interview modes — Op Rule 19).** Before marking Loop 2 done, hand the user a real build + the checklist in `checklists/human-path-gate.md`. In ai-review/pure-autonomous modes this is the ONE human touchpoint the bot cannot substitute for: cursor, sensitivity, real-input feel, restart/recovery. If the user is unavailable, mark the signoff `provisional (bot-grounded)` in PLAN and continue — but the gate must run before final handoff.

9. **On signoff:** mark Loop 2 status `done` with today's date. Read `loops/loop-3-content.md`.

---

## Common pitfalls

- **Asking generic questions.** "Is the game fun?" is too broad — the user can't answer actionably. Always ask about specific moments, mechanics, or numeric scales.
- **Batching too many changes per iteration.** If you apply 7 changes between rounds, you lose the ability to know which change moved which dial. Apply 1-3 per round.
- **Skipping the questionnaire because "I know what's wrong."** Even if you know, the user's priority order might not match yours. Always ask.
- **Letting polish leak in.** "While I'm at it, I'll add a particle effect for jump." NO. Graybox.
- **Moving on prematurely.** If the user says "feel is okay but not great," that's NOT a Yes. Re-question.
