# Loop 6 — Broken-Check + Handoff

**Goal:** Catch the embarrassing breaks before hand-off. Build the final artifact. Hand to the user.

**Exit gate:** User has the build in hand and has played a complete session.

---

## What gets checked — the 8-item smoke (+ 1 user-facing question)

Run via the `broken-check` agent (writer ≠ validator — if game-developer wrote the latest changes, broken-check must NOT be game-developer). The agent writes `.claude/broken-check.md`:

```
1. Console errors:        PASS | FAIL  (evidence: <frame count> of error-free play, e.g. "30s play / ~1800 frames / 0 errors" — not just "log looks clean", per the brick breaker stuttering-error pattern)
2. Buttons clickable:     PASS | FAIL  (evidence: per-scene list of Button components + visible Rects + EventSystem WITH InputSystemUIInputModule.AssignDefaultActions() + GraphicRaycaster; onClick listeners wired. Lantern Garden shipped live menu buttons that threw on click — existence is not wiring.)
3. UI layout sane:        PASS | FAIL  (evidence: screenshots per SCREEN — main menu, level select, settings, pause, results, HUD — no off-screen elements, no overlap, no tofu glyphs)
4. Build runs:            PASS | FAIL  (evidence: build output path exists + launches without immediate crash)
5. Golden path playable:  PASS | FAIL  (evidence: MENU → select → play → core mechanic exercised → win/end → results — the full player path, not a mid-scene boot; 30s clip OR step-by-step log. If multiple levels exist: every level completable, via -level N bot runs.)
6. Boots to menu + navigable: PASS | FAIL  (evidence: fresh launch lands on main menu; every screen reachable AND escapable by mouse alone)
7. Settings apply + persist:  PASS | FAIL  (evidence: change sensitivity/volume → verify live effect → quit + relaunch → values retained)
8. Restart is a real reset:   PASS | FAIL  (evidence: WORLD-STATE assertions per Op Rule 20 — player position returns to spawn, score/timer visibly re-zeroed, finish→retry does NOT instantly re-win. Jelly Haul's restart "passed" on state vars while the truck never moved.)
```

Items 6-8 are N/A only if the Loop 1 scope contract says `bare-prototype` (recorded in PLAN).

Binary PASS / FAIL only. No CRITICAL / HIGH / MEDIUM. No DC schema. Lead applies fixes directly between rounds.

**Plus a user-facing question (recommended, ask only if N+ visually-distinct gameplay kinds exist in the game):**

> "Can you identify each <kind type> at a glance from the playthrough screenshots? (e.g., tell Iron from Glass from Bomb without reading any label.)" — Yes / Mostly / No — confused / N/A — only one kind

This is the silhouette-readability check the brick breaker session caught at Loop 4 iter 1 (where all 7 brick kinds rendered as identical colored cubes). Not a hard PASS/FAIL — but if the answer is "No — confused," re-open Loop 4 for a silhouette pass before shipping.

---

## Procedure

1. **Read PLAN doc.** Confirm Loops 1-5 `done`.

2. **Build the final artifact.**
   - Unity: `BuildPipeline.BuildPlayer` for the target platform(s) — Windows, WebGL, etc.
   - Web: bundle / minify if needed, verify `index.html` opens cleanly.
   - Output a path the user can run / share.

3. **Launch the `broken-check` agent** with the build path. Receive the 8-item report.

4. **For each FAIL: lead applies fix directly.** Don't open a sub-loop ceremony — the broken-check fixes are surgical (typo in scene name, button onClick unwired, UI element off-screen, build target missing scene, etc.).

5. **Re-run broken-check** after fixes. Repeat until all items PASS.

6. **Hand off to user — WITH the Human-Path Gate (Op Rule 19).**
   - Give the user the build path / URL
   - Run `checklists/human-path-gate.md` — the 10-item checklist the bot cannot self-certify (cursor, sensitivity, real-input feel, recovery, legibility, difficulty-as-felt, shell navigation). MANDATORY in all interview modes; this is where any `provisional (bot-grounded)` signoffs from earlier loops get upgraded or bounced.
   - Use `AskUserQuestion`: "Build is ready. Play one full session, then we'll do a final feedback round."

7. **After user plays, run a final feedback questionnaire via `AskUserQuestion`:**
   - "Overall fun rating:" Likert 1-10
   - "Overall looks rating:" Likert 1-10
   - "Did the prototype hit its 5-7 min playability target?" Y/N
   - "Anything that BROKE during play that we didn't catch?" — open
   - "Anything you'd build next if we continued?" — open

8. **Append to PLAN under `## Broken-Check + Handoff (Loop 6)`:**
   ```
   ### Broken-check results
   <5-item report>

   ### Final user feedback
   - Fun: X/10
   - Looks: X/10
   - 5-7 min target: Y/N
   - Issues during play: <list>
   - Continuation ideas: <list>
   ```

9. **Mark Loop 6 status `done`.** Project complete.

---

## What's NOT in scope at Loop 6

- New features
- New polish iterations on already-signed-off loops
- Performance optimization beyond "build runs without crashing"
- Localization
- NEW settings options beyond Loop 3's set (the settings menu itself is Loop 3 scope and must already exist unless scope contract = bare-prototype)
- Achievements / leaderboards / save systems beyond the Loop 3 persistence

If the user wants any of those, that's a new project / new milestone — note it in the "Continuation ideas" section but don't build it in Loop 6.

---

## When broken-check finds something Loop-deep

Occasionally broken-check finds something that's actually a Loop-2 or Loop-4 problem (e.g. the marble's controller breaks at high speeds, or a shader fails to compile on the WebGL target). In that case:

1. **Document honestly in the PLAN.** Don't paper over it.
2. **Decide with the user:** fix here (small surgical patch) OR re-open the earlier loop (significant rework)?
3. **If re-opening,** mark the earlier loop `in-progress (re-opened)` in Status table.

The PLAN doc reflects reality, not a fiction of linear progress.
