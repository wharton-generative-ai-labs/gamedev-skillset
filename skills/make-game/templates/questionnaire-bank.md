# Questionnaire Bank — example `AskUserQuestion` calls per loop

Seed material. The questionnaire agent (or lead) adapts these to the specific game and the specific build slice.

**Hard rule:** every questionnaire question is delivered via `AskUserQuestion`. No `.md` fill-in-the-blank. No "type your answers below."

Common multi-question shape: one `AskUserQuestion` call with N questions in a single batch, OR several sequential calls. Prefer batched calls of 5-8 questions when the questions are independent. Use sequential calls when later questions depend on earlier answers.

---

## Loop 1 — Vision

Sequential, since each answer informs the next:

```
Q1 — Core verb
"Which best describes the player's primary moment-to-moment action?"
options:
  - "Move + jump (platformer)"
  - "Move + shoot (shooter)"
  - "Move + dodge (bullet-hell / dodge-em-up)"
  - "Single-button reflex (timing-based)"
  - "Drag / drop / place (puzzle)"
  - "Roll / momentum-based (marble, ball, vehicle)"
  - "Other (describe)"

Q2 — Must-feel-like
"Name ONE existing game and ONE specific feeling your prototype must capture."
(open)

Q3 — Reference games
"List 2 games you want to draw mechanics or feel from."
(open)

Q4 — Platform
options:
  - "Unity (Windows + WebGL)"
  - "Web (HTML + JS, browser)"
  - "Unity (mobile)"
  - "Other"

Q5 — Playability target
options:
  - "Handcrafted: 3-5 levels, 5-7 min total"
  - "Endless procedural: 5-7 min sessions"
  - "Wave-based: survive N waves"
  - "Other"

Q6 — Out of scope
"Anything you want to explicitly cut from scope right now?"
(open + suggestions: multiplayer, save system, achievements, story, settings beyond volume)

Q6b — Interview mode (tooling preference)
"How should the pipeline derive each loop's verdict?"
options:
  - "Human only — I answer; my answers drive iteration" (default)
  - "AI review — I play + record video; I answer for ground truth; AI panel watches the tape and drives iteration"
  - "Shadow — I play + record video; my answers drive iteration; AI panel verdict logged for divergence"
  - "Pure autonomous — no human input (rare; stress-test only)"
(Records to PLAN `## Tooling Preferences (Loop 1)` as `Interview mode: <answer>`. AI-review + Shadow require per-iteration playtest video. The questionnaire agent reads this on every later invocation and branches accordingly.)

Q7 — Signoff
"Vision recap: <bulleted recap>. Move on to Loop 2 (Graybox Feel)?"
options:
  - "Yes, build the graybox"
  - "Not quite — tweak the vision"
  - "Change scope first"
```

---

## Loop 2 — Graybox Feel (platformer / marble / ground-movement example)

Batched:

```
Q1 — Movement input feel
"How does the primary movement input feel?"
options: numb / sluggish / right / twitchy / unstable

Q2 — Top speed
"Top speed magnitude:"
options: too-slow / a-bit-slow / right / a-bit-fast / unmanageable

Q3 — Jump weight
"Jump weight:"
options: anchor / heavy / right / light / balloon

Q4 — Coyote-time
"Jumping JUST after walking off an edge:"
options: missed-fair-jumps-bump-tolerance / felt-right / jumped-from-thin-air-too-lenient

Q5 — Camera distance
"Camera follow distance:"
options: too-close / a-bit-close / right / a-bit-far / too-far

Q6 — Camera response
"Camera when you accelerate / change direction:"
options: lags-and-loses-player / right / snaps-and-jitters

Q7 — Reward satisfaction
"When you triggered <reward action>, did it feel satisfying?"
Likert 1-5: not-at-all / barely / moderate / satisfying / very-satisfying

Q8 — Unfair death?
"Did you find any moment that felt unfair?"
options: yes-describe / no

Q9 — Open
"What's the ONE thing you'd change first?"
(open)

Q10 — Signoff
"Ready to move on from feel to content?"
options: yes-feel-is-locked / almost-one-more-tweak / no-keep-iterating
```

---

## Loop 2 — Graybox Feel (shooter example)

```
Q1 — Movement input
Q2 — Top speed
Q3 — Recoil/kickback feel: gentle / right / punchy / sluggish-camera-fights-you
Q4 — Time-to-kill: instant-too-fast / too-fast / right / too-slow / sponges
Q5 — Aim assist: none-needed / would-help / on-and-too-strong
Q6 — Camera shake on shoot (placeholder, real shake comes in Loop 5): off-for-now-fine / want-some
Q7 — Reward satisfaction (kill feedback)
Q8 — Unfair death?
Q9 — Open
Q10 — Signoff
```

---

## Loop 2 — Graybox Feel (1-button reflex example)

```
Q1 — Input window leniency: too-strict / right / too-lenient
Q2 — Failure feels: cheap / fair / forgiving
Q3 — Anticipation read: hard-to-tell-when-to-press / right / too-telegraphed
Q4 — Pace: too-slow / right / too-fast
Q5 — Camera framing: cuts-off-needed-info / right / shows-too-much-distracting
Q6 — Reward satisfaction
Q7 — Open
Q8 — Signoff
```

---

## Loop 3 — Core Content

Run AFTER a playthrough of all built content:

```
Q1 — Variety: same-thing-repeated / a-little / right / overwhelming / chaotic
Q2 — Favorite arena/wave: <list> + open follow-up "why"
Q3 — Least favorite: <list> + open follow-up "why"
Q4 — First minute pacing: too-slow-easing-in / right / thrown-in-too-fast
Q5 — Last minute pacing: anticlimactic / right-climax / overwhelming-quit
Q6 — Difficulty curve: flat-too-easy / flat-too-hard / smooth-ramp / spiky-uneven
Q7 — Deaths/failures: expected-fair / unexpected-cheap / didn't-die
Q8 — Session length (target 5-7 min): too-short / a-bit-short / right / a-bit-long / too-long
Q9 — Replay desire: yes-eagerly / yes-out-of-curiosity / maybe-later / no
Q10 — Open: missing mechanic/variation?
Q11 — Signoff: yes-content-locked / almost-1-2-more / no-needs-restructuring
```

---

## Loop 4 — Visuals

**Attach 2-3 in-game screenshots AND the moodboard image** to the questionnaire context.

**Anchor every question to a specific Art Bible field** (palette / emission policy / font policy / material-rendering-mode language / no-go list). Generic "does it look good?" questions are forbidden — they don't surface actionable changes. The art bible is the comparison anchor.

```
Q1 — Moodboard alignment (compare in-game shot to <moodboard path>):
     options: nothing-alike / some-elements-recognizable / mostly-close / matches-cohesively

Q2 — Palette match against the locked 6-color palette in art bible:
     options: clear-match / drift-in-1-2-colors / drift-in-many / wrong-palette-entirely

Q3 — Emission policy adherence (only LED strips + accents glow per art bible):
     options: policy-followed / one-violation-noted / many-flat-surfaces-glow / nothing-glows

Q4 — Lighting drama (in-game vs moodboard mood):
     options: flat / functional / dramatic-readable / over-lit-blown

Q5 — Shader read (the chosen stylization is legible across all visible objects):
     options: stock-PBR / one-prop-inconsistent / consistent-stylized / illegible-over-stylized

Q6 — Material rendering mode language reads correctly:
     options: reads-clearly / one-kind-confusing / many-kinds-confusing / no-distinction

Q7 — Per-kind silhouette readability (can you tell <kind A> from <kind B> at a glance?):
     options: clearly-distinct / mostly-distinct / confused / identical-shapes-different-colors

Q8 — Font policy (HUD text follows the locked font choice):
     options: yes-and-readable / yes-but-cramped / wrong-font / legacy-Text-leaking

Q9 — No-go list compliance (anything from <no-go list> visible in shot?):
     options: nothing-violated / one-violation / several-violations

Q10 — Hero-shot quality (does the screenshot look like a marketing image?):
      options: yes-it's-a-marketing-shot / yes-one-of-many / kind-of / no

Q11 — Anything broken (clipping, missing texture, wrong rotation, MPB stealth-override grey-wash)?
      (open)

Q12 — Signoff: yes-visuals-locked / almost-fix-1-2 / no-needs-more-work
```

Notes:
- Q7 only applies in Loop 4 projects where multiple gameplay kinds need distinct silhouettes (brick breaker had 7 brick kinds — the failure mode this question catches is "all cubes, different colors"). Skip if N/A.
- Q11 specifically watches for the MaterialPropertyBlock stealth-override bug (MPB `_BaseColor` write washing out baked kind materials). If the user reports "everything grey", suspect this first.

---

## Loop 5 — Juice + Audio (per effect)

```
Q1 — Screen shake on <event>: none / too-subtle / right / too-much / nauseating
Q2 — Particles on <event>: none-visible / sparse / right / busy / overwhelming
Q3 — SFX on <action>: missing / wrong-character / quiet / right / loud / repetitive
Q4 — SFX tone vs art: clashes / neutral / matches
Q5 — BGM mood match: clashes / okay / fits / nails-it
Q6 — BGM intensity: too-quiet / right / too-loud / too-busy
Q7 — Hit-stop on <hit>: didn't-notice / right / too-long
Q8 — Overall vs graybox: worse / same / a-bit-better / much-better / transformed
Q9 — Open: anything missing or unsatisfying?
Q10 — Signoff
```

---

## Loop 6 — Handoff

After user plays the final build:

```
Q1 — Fun rating: 1-10 scale (presented as multi-choice 1, 2, ..., 10)
Q2 — Looks rating: 1-10
Q3 — 5-7 min target met: yes / no-too-short / no-too-long
Q4 — Anything that broke during play we didn't catch? (open)
Q5 — One thing you'd build next if we continued? (open)
```

---

## Common patterns to ALWAYS use

1. **Likert scales are 5-point with named extremes.** "1=numb, 5=unstable" not just "1-5."
2. **Multi-choice options include the "good" option in the middle** (e.g. position 3 of 5). Putting "good" first or last biases the answer.
3. **Limit to 5-10 questions per round.** Longer surveys reduce response quality.
4. **One open-ended question max per round** — "anything else?" / "describe."
5. **Signoff is always the LAST question.** Always 3 options: Yes / Almost-one-more / No-more-work.
6. **Reference specifics in question phrasing.** "When you bumped into the wall" beats "during gameplay."
