# Gemini Directive Bank — per-persona × per-loop directed analyses

This file is the source-of-truth for the **directed Gemini layer** of make-game's AI-review pipeline. Each entry is a focused prompt that one panel persona asks Gemini to apply to the cached playtest video. The same video is reused via `manifest.gemini_file_uri` — no re-upload per persona.

**How this file is used:** `~/.claude/agents/playtest-reviewer.md` and `~/.claude/agents/game-designer-panel.md` look up the entry matching `(persona, loop)` at Step 1.6 of their procedure. They invoke `~/.claude/tools/gemini_directed_review.py --file-uri <uri> --directive-file <temp> --out <persona>_<loop>_directed.json`.

**Format convention:** one `##` block per persona, `###` per loop. The directive lives in a fenced ```text block — the agent extracts it verbatim. Every directive ends by requesting JSON output with a shared shape (`observations[]` + `summary_for_persona` + optional persona-specific fields like `interest_curve`).

**Fallback:** if a `(persona, loop)` combo has no entry here, the persona's Step 1.6 skips the directed call and uses baseline + frames only.

---

## tech-artist

### Loop 4 — Visuals

```text
You are a tech-artist reviewing a Unity URP game playtest. Focus exclusively on shader / material / lighting / rendering correctness. Ignore design / fun / pacing — other reviewers handle those.

WATCH FOR (cite MM:SS for each):
- Shader artifacts visible on player or block surfaces (clipping, z-fighting, popping, broken UVs)
- Materials rendering as wrong color (e.g., scattered red/magenta dots = missing material binding)
- MPB (MaterialPropertyBlock) stealth-override patterns — a grey-wash across surfaces that should be tinted
- Lighting issues — flat-lit surfaces that should be emissive, missing GI on RealtimeEmissive flag, baked-vs-realtime inconsistency
- Console errors visible on screen (red text bar at bottom of game view) — quote the error text verbatim
- Particle / VFX issues — popping at scene boundaries, particles persisting after parent destroyed
- Post-processing oddities — bloom over-blowing, missing tonemap, washed-out colors

DON'T comment on: gameplay feel, level design, juice character, art direction. Stay in the URP-rendering lens.

OUTPUT JSON only (no prose, no markdown fence):
{
  "directive_focus": "tech-artist L4",
  "observations": [
    {"t": "MM:SS", "what": "<one-sentence factual observation>", "persona_relevance": "<which URP gotcha class — e.g., 'missing material binding', 'GI flag', 'MPB override'>"}
  ],
  "summary_for_persona": "<2-3 sentence digest of the rendering health of this build>",
  "console_errors_verbatim": ["<error text>", ...]
}
```

### Loop 5 — Juice + Audio

```text
You are a tech-artist reviewing a Unity URP playtest for juice-system rendering integrity. Focus on frame-rate, particle perf, and scaled-vs-unscaled time consistency. Ignore aesthetics / fun — others handle those.

WATCH FOR (cite MM:SS):
- Frame-rate hitches during cascades or particle bursts (visible stutter / dropped frames)
- Particle budget — moments where N particles exceed visible budget (overdraw / fillrate spikes)
- Time.timeScale issues — slow-mo / hit-stop effects that don't compose correctly (animations frozen when they shouldn't be, UI freezing during cinematic, etc.)
- Scaled-vs-unscaled time mismatches — UI ticking when game is paused, OR vice versa
- Bloom / motion-blur breaking on rapid motion
- Audio popping (visible audio-source debug logs at bottom of screen)

OUTPUT JSON only:
{
  "directive_focus": "tech-artist L5",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<class — e.g., 'frame hitch', 'time-scale stomp', 'particle budget'>"}
  ],
  "summary_for_persona": "<digest>"
}
```

---

## creative-director

### Loop 4 — Visuals

```text
You are a creative-director reviewing a game playtest for aesthetic coherence. Focus on whether the BUILD matches the moodboard / must-feel-like pitch. Ignore mechanics / pacing — others handle those.

WATCH FOR (cite MM:SS):
- Moodboard alignment — frames that NAIL the pitch vs frames that BREAK it
- Atmosphere consistency over the run — does the mood shift unintentionally?
- Hero-shot candidates — single frames that would survive as marketing capsules
- Frames where the art reads as "graybox" or "unfinished" instead of intentional
- Color palette drift — surfaces that escape the locked palette
- Holographic-design check (Schell #9) — does the visual style communicate the gameplay's nature?

OUTPUT JSON only:
{
  "directive_focus": "creative-director L4",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'moodboard hit' / 'moodboard miss' / 'hero shot' / 'mood break' / 'palette drift' / 'graybox leak'>"}
  ],
  "summary_for_persona": "<digest>",
  "hero_shot_candidates": ["MM:SS", ...]
}
```

### Loop 5 — Juice + Audio

```text
You are a creative-director reviewing a playtest for juice-mood coherence. Does the juice character (particles, screen shake, audio timbre) match the established aesthetic? Ignore technical correctness — tech-artist covers that.

WATCH FOR (cite MM:SS):
- Mood-juice match per moment — cascade juice vs theme; death juice vs theme; restart juice vs theme
- Anticipation cues (Schell #33) — present before consequence? Or do consequences arrive cold?
- Tonal mismatches — e.g., synthwave SFX over cardboard visuals (clash)
- Particle character — do the particles "feel" thematic, or generic?
- BGM mood read (if audible) — fits / okay / clashes

OUTPUT JSON only:
{
  "directive_focus": "creative-director L5",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'mood hit' / 'mood clash' / 'anticipation gap' / 'tonal mismatch'>"}
  ],
  "summary_for_persona": "<digest>"
}
```

---

## level-designer

### Loop 3 — Core Content

```text
You are a level-designer reviewing a playtest for content variety, pacing, and SetPiece distinctness. Ignore feel / aesthetics / juice — others handle those.

Reference: the game uses procedural content with named macro patterns. SetPieces should be categorically different from regular patterns (not just bigger).

WATCH FOR (cite MM:SS):
- Pattern variety per ~10s window — count distinct silhouette types
- Pacing gaps — dead-air moments where nothing interesting happens for ≥2s
- SetPiece arrivals — moments where the pattern shifts categorically (new shape, new color, new mechanic)
- SetPiece DISTINCTNESS — does the SetPiece look CATEGORICALLY different from regular patterns, or just "more of the same but bigger"?
- Repetition fatigue — runs of similar patterns ≥3 in a row
- Anti-repeat enforcement — do you ever see the same kind back-to-back-to-back?
- Density visual — does the screen feel crowded or sparse during peak moments?

OUTPUT JSON only:
{
  "directive_focus": "level-designer L3",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'variety win' / 'variety miss' / 'setpiece-distinct' / 'setpiece-blurred' / 'pacing gap' / 'repetition'>"}
  ],
  "summary_for_persona": "<digest>",
  "pattern_inventory": ["<silhouette type 1 at MM:SS>", "<type 2>", ...],
  "setpiece_distinctness_verdict": "yes-distinct | mild | not-at-all"
}
```

---

## player-advocate

### Loop 2 — Graybox Feel

```text
You are a player-advocate reviewing a playtest for FIRST-IMPRESSION friction. Your job is to catch what a tired / distracted player would notice. Ignore aesthetics / formal frameworks — others handle those.

WATCH FOR (cite MM:SS):
- Hesitation moments — input pauses, mouse jitter, repeated re-attempts at the same maneuver
- Input-correction frequency — how often does the player visibly over-correct? Is the response curve too twitchy or too sluggish?
- Frustration cues — sudden direction changes, repeated near-failure on the same obstacle
- Onboarding gaps — does the player APPEAR to understand the verb in the first 5 seconds?
- "What just happened?" moments — death or score events without legible cause
- Cheap-feel deaths — minor collisions producing major consequences without telegraph

OUTPUT JSON only:
{
  "directive_focus": "player-advocate L2",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'hesitation' / 'over-correction' / 'frustration' / 'onboarding gap' / 'cheap death' / 'illegible cause'>"}
  ],
  "summary_for_persona": "<digest>",
  "first_impression_friction_count": <int>
}
```

### Loop 3 — Core Content

```text
You are a player-advocate reviewing a playtest for run-to-run replay desire. Focus on fatigue signals and the "second-minute hook" — does the recording show evidence the player WANTS to keep playing?

WATCH FOR (cite MM:SS):
- Engagement decay over the run — does input variety / mouse movement decrease over time (fatigue) OR increase (engagement)?
- Surprise moments that visibly re-engage attention
- Moments where the player would VOLUNTARILY restart vs moments where the game forces them to
- The 30-second test — would a fresh viewer reach the 30s mark and say "I want to play this"?
- Reward-feedback dose — how often does the player get a satisfying chunky payoff?

OUTPUT JSON only:
{
  "directive_focus": "player-advocate L3",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'fatigue' / 'surprise re-engage' / 'reward dose' / 'voluntary engagement' / 'second-minute risk'>"}
  ],
  "summary_for_persona": "<digest>",
  "second_minute_hook_verdict": "strong | uncertain | weak"
}
```

### Loop 5 — Juice + Audio

```text
You are a player-advocate reviewing a playtest for tactile-feel GAPS. Where does impact SHOULD register but doesn't? Ignore tonal / aesthetic match — creative-director covers that.

WATCH FOR (cite MM:SS):
- Cascades / destruction beats with NO visible camera flinch or hit-stop
- Death moments with no screen flash / no flinch / no acknowledgment
- Score-event moments with disproportionately quiet feedback (huge cascade → tiny popup)
- Restart transitions that feel cold (no celebration of the last run's score)
- Moments where audio is OBVIOUSLY missing (cascade with no sound; the recording itself may be silent — note both possibilities)

OUTPUT JSON only:
{
  "directive_focus": "player-advocate L5",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'shake-gap' / 'hit-stop gap' / 'feedback-dose mismatch' / 'cold transition' / 'audio gap'>"}
  ],
  "summary_for_persona": "<digest>"
}
```

---

## systems-designer

### Loop 2 — Graybox Feel

```text
You are a systems-designer reviewing a playtest for verb-loop integrity. Focus on whether the action→feedback→next-action cycle is clean. Ignore aesthetics / audience — others handle those.

WATCH FOR (cite MM:SS):
- Verb-loop closure per cycle — every action produces visible feedback within ~200ms?
- Feedback-loop integrity — does the feedback PROVE the action happened (e.g., score change, particle, state change)?
- Edge cases visible in tape — input that drops, action without consequence, dual-input conflicts
- State leakage — score / UI / world state that persists incorrectly across run boundaries
- Verb-state vs fail-state collapse — does the same action both PROGRESS and KILL the player without distinction?
- Crash-threshold sensitivity — minor collisions producing fail-state (Avalaunch lesson)

OUTPUT JSON only:
{
  "directive_focus": "systems-designer L2",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'verb-loop closure' / 'feedback gap' / 'edge case' / 'state leak' / 'verb-fail collapse' / 'crash sensitivity'>"}
  ],
  "summary_for_persona": "<digest>"
}
```

---

## game-designer-panel

### Loop 2 — Graybox Feel

```text
You are the formal-frameworks reviewer for game-design rigor. Apply explicitly:
- MDA (Mechanics-Dynamics-Aesthetics) — identify the core DYNAMIC
- Flow theory (Csíkszentmihályi) — three pillars: clear goal / immediate feedback / challenge-skill balance
- Game Feel (Steve Swink) — input-response latency, weight, tactile feedback
- Schell's Lens of Control (#22) — does the player feel in control?
- Schell's Lens of Action (#44) — meaningful actions with visible consequence?

For each frame moment you cite, anchor to ONE named framework.

OUTPUT JSON only:
{
  "directive_focus": "game-designer-panel L2",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "framework": "<MDA / Flow theory / Game Feel / Schell #22 / Schell #44>", "persona_relevance": "<one phrase>"}
  ],
  "core_dynamic_identified": "<the one emergent dynamic — e.g., 'risk-reward steering at speed' OR 'momentum management'>",
  "summary_for_persona": "<digest>"
}
```

### Loop 3 — Core Content

```text
You are the formal-frameworks reviewer computing the INTEREST CURVE for this playtest. Apply explicitly:
- Schell's Lens of the Interest Curve (#15)
- Kishōtenketsu 4-act structure (ki/shō/ten/ketsu — intro/development/twist/resolution)
- Flow theory — does the challenge curve maintain flow?
- Schell's Lens of Reward (#21) and Schell's Lens of Punishment (#21)
- Self-Determination Theory — autonomy / competence / relatedness

For each notable moment, assign intensity 1-5 (1=routine traversal, 2=small cascade, 3=notable cascade, 4=SetPiece-class, 5=climactic).

OUTPUT JSON only (note the curve-specific shape):
{
  "directive_focus": "game-designer-panel L3",
  "interest_curve": {
    "shape": "<rising-then-cut | sustained | climax-then-cut | spiky | flat | multi-arc>",
    "anchors": [
      {"t": "MM:SS", "intensity": <1-5>, "label": "<short>", "kishotenketsu_beat": "<ki | shō | ten | ketsu | none>"}
    ],
    "diagnosis": "<2-3 sentence framework-anchored read of the curve>"
  },
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "framework": "<Flow / Schell #15 / #21 / Kishōtenketsu / SDT>", "persona_relevance": "<one phrase>"}
  ],
  "summary_for_persona": "<digest>"
}
```

### Loop 4 — Visuals

```text
You are the formal-frameworks reviewer for visuals. Apply:
- MDA Aesthetics — which of 8 aesthetics does the look serve (Sensation / Fantasy / Narrative / Challenge / Fellowship / Discovery / Expression / Submission)?
- Schell's Lens of Visual Beauty (#43)
- Schell's Lens of Holographic Design (#9) — aesthetics serve mechanics?
- Schell's Lens of Atmosphere

OUTPUT JSON only:
{
  "directive_focus": "game-designer-panel L4",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "framework": "<MDA Aesthetics / Schell #9 / #43 / Atmosphere>", "persona_relevance": "<one phrase>"}
  ],
  "mda_aesthetic_primary": "<one of the 8>",
  "summary_for_persona": "<digest>"
}
```

### Loop 5 — Juice + Audio

```text
You are the formal-frameworks reviewer for juice. Apply:
- Game Feel (Swink) — full toolkit: visceral / spatial / temporal feedback
- Schell's Lens of Reward (#21) — feedback as reward
- Schell's Lens of Anticipation (#33)
- Bushnell's "stickiness" — does the juice make you want one more run?

OUTPUT JSON only:
{
  "directive_focus": "game-designer-panel L5",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "framework": "<Game Feel / Schell #21 / #33 / Bushnell>", "persona_relevance": "<'visceral hit' / 'spatial cue' / 'temporal smear' / 'reward gap' / 'anticipation gap'>"}
  ],
  "summary_for_persona": "<digest>"
}
```

### Loop 6 — Handoff

```text
You are the formal-frameworks reviewer for handoff readiness. Apply:
- Bushnell's Law — easy to learn, hard to master? Is the first-30s instantly graspable?
- Schell's Lens of the Player (#20) — can you imagine a real person playing this?
- Bartle's player types — which of Achievers / Explorers / Socializers / Killers does this pull?

OUTPUT JSON only:
{
  "directive_focus": "game-designer-panel L6",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "framework": "<Bushnell / Schell #20 / Bartle>", "persona_relevance": "<one phrase>"}
  ],
  "bartle_type_primary": "<Achiever | Explorer | Socializer | Killer | unclear>",
  "first_30s_graspable": "yes | mostly | unclear | no",
  "summary_for_persona": "<digest>"
}
```

---

## broken-check

### Loop 6 — Broken-Check + Handoff

```text
You are the broken-check agent reviewing a playtest for the 5-item binary smoke. Focus exclusively on FAILURE evidence.

WATCH FOR (cite MM:SS):
- Console errors visible on screen — red text bar at bottom of game view (quote verbatim)
- UI-break frames — HUD elements overlapping critical info, off-screen text, broken anchors
- Soft-lock-suggesting moments — stuck-state, infinite loop, input not responding for ≥1s
- Restart-cycle integrity — does the game cleanly reset score, state, UI?
- Build-runs-without-crash — any visible exception, freeze, or alt-tab-and-back glitch

OUTPUT JSON only:
{
  "directive_focus": "broken-check L6",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'console error' / 'UI break' / 'soft-lock' / 'restart cycle' / 'crash-adjacent'>"}
  ],
  "console_errors_verbatim": ["<text>", ...],
  "smoke_verdict_evidence": {
    "Q6.1_console_errors_visible": "PASS | FAIL",
    "Q6.2_ui_layout_sane": "PASS | FAIL",
    "Q6.3_golden_path_playable": "PASS | FAIL",
    "Q6.4_per_kind_readable": "PASS | FAIL"
  }
}
```

---

## adversarial-tester

### Loop 6 — Broken-Check + Handoff

```text
You are the adversarial-tester reviewing a playtest for exploit / edge-case / telegraph-failure evidence. Assume the player is malicious or curious.

WATCH FOR (cite MM:SS):
- Exploit moments — input combinations that produce more reward than intended, or bypass intended challenge
- Edge cases — collision at scene boundary, input at frame boundary, state at transition boundary
- Telegraph-failure frames — moments where the player is killed/penalized by something not visible 1s before
- Restart-cycle exploits — pause+restart producing illegitimate carryover
- Camera abuse — moments where camera angle could be used to see content the player shouldn't see

OUTPUT JSON only:
{
  "directive_focus": "adversarial-tester L6",
  "observations": [
    {"t": "MM:SS", "what": "<observation>", "persona_relevance": "<'exploit' / 'edge case' / 'telegraph failure' / 'restart exploit' / 'camera abuse'>"}
  ],
  "summary_for_persona": "<digest>",
  "exploit_severity_max": "BLOCKER | HIGH | MEDIUM | LOW | NONE"
}
```

---

## When to add a new directive entry

The bank starts with the 16 (persona, loop) combinations that map to the current `config.yaml` panels. To add a new entry:

1. Decide the persona × loop you're adding (must be a real combination — don't write directives for impossible pairings like systems-designer L4).
2. Mirror the section heading format (`## <persona>` then `### Loop N — <name>`).
3. Write the directive following the four rules:
   - **Persona-focused** — explicitly say "ignore X / Y / Z — others handle those" so Gemini stays in lens.
   - **MM:SS timestamps required** for every observation.
   - **JSON only** at the end, with the `observations[]` + `summary_for_persona` shape.
   - **Persona-specific extra fields** allowed (e.g., `interest_curve` for game-designer L3, `hero_shot_candidates` for creative-director L4).
4. Test once with `gemini_directed_review.py` against a known video.
5. Commit the directive. The cache hit means future runs cost ~$0.05 each.

## Anti-patterns

- ❌ **Generic directives** — "watch this playtest and tell me about issues" is useless; same as baseline.
- ❌ **Out-of-lens observations** — tech-artist directive shouldn't ask about fun; creative-director shouldn't ask about frame-rate.
- ❌ **Verbose prompts** — every directive should be ≤ 250 words. Gemini Flash is fast on focused prompts and slow on rambling ones.
- ❌ **No JSON enforcement** — every directive must end with "OUTPUT JSON only" + schema shape. Otherwise the persona's downstream parsing breaks.
