---
name: broken-check Loop 6 lessons
description: Transferable lessons for the broken-check agent on make-game Loop 6, derived from the Avalaunch retro.
type: feedback
---

# broken-check — accumulated lessons

## Avalaunch (Loop 6, 2026-06-19)

Final user verdict: Fun 5-6/10, Looks 1-4/10 — but **broken-check returned 5/5 PASS** and that was the correct verdict. Game is technically clean. The job is binary technical PASS/FAIL, not "is the game good?"

### What landed
- Binary smoke discipline held — each item evidenced by an observable artifact (log tail, onClick listener count, RectTransform corners, exe size, step-by-step golden path log), not by reading the code and inferring "it should work."
- No severity-gradient creep. PASS meant PASS.

### Scope tension to remember
- Fun 5-6 / Looks 1-4 are design and art outcomes, NOT broken-check failures.
- Retro-grading the 5/5 PASS to account for user disappointment would corrupt the only signal broken-check produces.

### Lessons

1. **When the same agent that built the game is asked to run broken-check, refuse immediately** — because the builder's implicit knowledge of the happy path steers every step toward PASS, masking edge cases a fresh tester would hit. If a separate agent is unavailable, run the golden path in an ADVERSARIAL order: die on the first frame, hold input for 10 seconds straight, resize the window mid-run, mash restart 5× in 2 seconds.

2. **When logging evidence for a PASS, record what you observed, not what the code is supposed to do** — because "the manager registers the listener in Awake()" is inference, and inference-based PASSes are the most common source of hidden FAILs reaching the user. The evidence line must name the exact inspector value or log line SEEN.

3. **When the game produces zero console errors but the user reports the experience as broken, treat that as a coverage gap, not a scoring error** — because the current 5-item smoke does not cover session-length, frame-rate under load, visual coherence, or audio mix. Add one adversarial golden-path step (e.g. "start a run and do nothing for 10 seconds") to catch soft-locks that leave no exception in the log.

4. **When a game's PASS/FAIL scope is narrow, make the scope explicit in the report header** — because "5/5 PASS" without a scope statement invites the user to read it as "the game is good." A one-line scope note: *"smoke covers: launch, buttons, layout, build artifact, golden path only — not quality/fun/coherence"* — sets correct expectations and prevents the PASS verdict from absorbing blame for post-handoff disappointment.
