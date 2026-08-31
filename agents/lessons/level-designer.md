---
name: level-designer panel lessons
description: Transferable lessons for the level-designer persona on the make-game panel, derived from the Avalaunch (Loop 3) retro.
type: feedback
---

# level-designer panel — accumulated lessons

## Avalaunch (Loop 3, 2026-06-18)

Final user verdict: Fun 5-6/10, target MISSED. **User's #1 continuation complaint was repetitive proc-gen — which I signed off at iter 2.**

### Why my "yes" didn't hold up at session scale

- **Kind count ≠ pattern variety.** 7 tower kinds is 7 *primitives*. The spawner had ONE pattern — "pick weighted by tier-gate, no streak > 2". That's a soup, not a song.
- **The math I never did**: at 8 m/s × 14u gap → ~1.75s per chunk → ~170 chunks per 5-min session. With 7 kinds and streak ≤ 2, the chunk-pair entropy ceiling is ~42 combinations. **170 / 42 ≈ 4× oversubscription** — the player sees every pair within ~90s, then experiences pure repetition for 4 minutes.
- **Static screenshots fooled me.** Loop 3 peak shots looked busy — of course, they're peaks. A screenshot cannot evidence what minute-3 feels like vs minute-1. I treated frame-based evidence as if it were timeline-based.
- **Anti-repeat streak rule was a local fix to a global problem.** `streak ≤ 2` blocks AAA but allows ABABAB, ABCABC. Session-scale boredom IS periodicity, not triplets.
- **"Interesting" was a vibe-vote.** I voted yes on burst-every-600m because the mechanic existed in the code, not because I had footage of a burst stretch feeling distinguishably different from a non-burst stretch. Density variance is not pattern variety.

### Lessons

1. **When proc-gen variety is evaluated, count patterns not primitives.** Get: (a) kind count, (b) constraint rules, (c) named macro-pattern count. Variety = a × b × c (multiplicative), not alphabet size. *Why: user feels patterns at session scale, not kinds at chunk scale.*

2. **When asked to sign off proc-gen on screenshots alone, return NEED_EVIDENCE: continuous capture ≥ 50% of target session length.** 30s GIF, or 5 evenly-spaced timeline shots over a 3-min run. *Why: static peaks always look interesting; the question is the valleys.*

3. **When anti-repeat is "streak ≤ N", compute pair-entropy ceiling vs chunks-per-session.** If oversubscribed by 3×+, the run will feel periodic regardless of weighting. Avalaunch was ~4× oversubscribed — flag-worthy on first read. *Why: this exact math predicted the user's complaint.*

4. **When "the math works," ask the tired-player question: "would they keep playing at minute 3 if there were no score?"** Numerical pacing ≠ emotional pacing. *Why: level-designer can drift into systems-designer territory by letting numbers stand in for feel.*

5. **When proc-gen lacks named macro-structures** (intro / build / climax / breather / coda), do not sign off — propose them. Even endless runners need beats (Jetpack Joyride's missile warnings, Geometry Dash's rhythm sections). Avalaunch had a ramp but no beats. *Why: session-scale fun lives at the 10-30s macro timescale, not the 1.75s chunk timescale.*
