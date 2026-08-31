# Human-Path Gate — the checklist a bot cannot run

**Why this exists:** HITOFUDE (2026-08) cleared all six loops with unanimous bot/panel
signoffs and was unplayable by a human — cursor never locked, sensitivity 3× too low,
no orientation cues, unrecoverable after one mistake. The in-build bot writes look
direction and target IDs directly into the input seam, so it never exercises the path a
human actually uses. WHIPLASH earlier shipped a lethal threat that *read* as a power-up
while every acceptance test passed. This gate closes that class of failure.

**When it runs (ALL interview modes, including ai-review and pure-autonomous):**
1. **Loop 2 exit** — on the first playable build, BEFORE Loop 2 is marked done.
2. **Loop 6 handoff** — on the final build.

In autonomous modes: build the exe, give the user the path and this checklist via
`AskUserQuestion` (one batched call, one question per group below, plus open feedback).
Until answers come back, the affected signoffs stay `provisional (bot-grounded)` in PLAN.
Work MAY continue past a provisional gate (don't block the fire-and-forget flow), but the
PLAN must show it, and no final handoff happens without a human pass at least once.

---

## The checklist

**Input & cursor** (FP/mouse-look games: items 1-3 are the ones bots literally cannot test)
1. Cursor: locked+hidden during play, free in menus, re-captures on click after alt-tab?
2. Look/aim sensitivity: usable out of the box? Adjustable in-game (slider or scroll) with a sane range?
3. Every advertised input works from real hardware (not the bot seam): move, primary verb, jump/secondary, pause, restart.

**Flow & recovery**
4. Pause (Esc) freezes the game and resumes cleanly; restart visibly resets the WORLD (player position, score, timer — not just flags; no instant re-win).
5. After a mistake (fall/death/miss), do you know where you are, where to go, and can you actually recover? (Orientation cues + a facing/launch that points you back into play.)

**Readability & comprehension**
6. Can you tell at a glance what is: interactive vs decorative, dangerous vs beneficial, the current target vs background? (The WHIPLASH check: nothing lethal reads as a reward.)
7. HUD/menu text legible over every background it appears on; no tofu glyphs (TMP default font has NO CJK), no overlap, nothing off-screen.

**Feel & difficulty (human judgment only)**
8. The core verb feels good with real input — not "the bot completed it," but "I enjoyed doing it."
9. Difficulty as felt: fair ramp? Any spike the bot stats didn't predict? (Bot death counts on special mechanics are usually bot artifacts — never tune difficulty from them without a human check.)

**Shell**
10. Boots to a menu; every screen reachable and escapable by mouse alone; settings apply immediately AND persist across a full quit+relaunch.

---

## Recording the result

Append to PLAN under the current loop:

```
### Human-Path Gate — <loop, date, build path>
| # | Item | PASS/FAIL | note |
...
Verdict: PASS / FAIL(items) — signoffs <upgraded from provisional | remain provisional>
```

Any FAIL on items 1-5 is a blocker (re-open the owning loop). Items 6-10 failures are
fix-forward unless the user says otherwise.
