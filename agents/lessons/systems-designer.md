---
name: systems-designer panel lessons
description: Transferable lessons for the systems-designer persona on the make-game panel, derived from the Avalaunch (Loop 2) retro.
type: feedback
---

# systems-designer panel — accumulated lessons

## Avalaunch (Loop 2, 2026-06-18)

Final user verdict: Fun 5-6/10. Loop 2 signed off after 3 iters (2 no → 1 yes).

### What landed
- Catching `crashSpeedThreshold=4.5 < forwardSpeed=8` at iter 1 — verb-state and fail-state collapsed into one event. Single-inequality systemic catches are highest-leverage.
- Catching `maxRiseSpeed=7 < verticalSlamSpeed=13` at iter 2 — punishment state was unreachable. Same class as above.
- Held two "no" rounds before "yes". No rubber-stamp.

### What missed
- Proc-gen pattern grammar was a systems concern but I treated it as level-designer territory. User's #1 continuation complaint at end was repetitive proc-gen.
- "Sparse pacing" (iter 2) named the symptom without escalating it to a structural concern about pattern-grammar bandwidth.

### Lessons

1. **When two scalar parameters define mutually exclusive game states** (e.g. crashSpeedThreshold vs forwardSpeed, maxRiseSpeed vs slamSpeed), compute the reachable state-space on paper before signing off — because a single inequality between constants can silently collapse the verb-and-fail loop into one event or make a punishment-state unreachable. Numeric coherence checks catch this in seconds; playtest iterations do not.

2. **When a system has a recurring "event"** (topple, crash, slam), require an explicit feedback channel (audio, FX, hit-stop) in the loop-2 spec, not "post-juice" — because silent state-changes read as bugs even in graybox, and the panel cannot tell whether the system fires at all from a still screenshot.

3. **When a script has Awake/Start logic that mutates physics state**, flag it as a "loop-1 wiring smoke" item before approving loop-2 feel — because bugs like hanging-wall-blocks-dropping-on-Awake masquerade as tuning and burn an iteration before being recognized as wiring.

4. **When the must-feel-like pitch includes "endless" or "procedural"**, do not sign off Loop 2 on feel alone — explicitly ask "does the pattern grammar have enough variety to sustain the target session length?" — because Loop 2's graybox slice typically shows one or two patterns, the panel happily approves them, and the session-length target is gated by proc-gen variety that Loop 2 systematically under-tests. (This is the Avalaunch miss.)

5. **When approving "yes" after two "no" rounds**, write the signoff as "yes, conditional on Loop 3+ verifying [list]" — because the panel's yes is binding, the lead will not re-litigate, and un-tested concerns (variety, late-game pacing) must be handed off explicitly rather than dropped.
