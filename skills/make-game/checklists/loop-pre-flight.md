# Loop pre-flight checklist (read at the start of every loop)

Shared across all loops. Each loop's doc references this and adds loop-specific items on top.

## Universal items (every loop)

1. **Read PLAN `## Status` table.** Confirm the active loop. If a prior loop is still `in-progress`, finish it before starting the next.
2. **Read PLAN `## Tooling Preferences (Loop 1)`.** Two answers matter for every loop:
   - **Git workflow** — does this loop's signoff need to run `git add . && git commit -m "<loop> — signoff"`?
   - **Interview mode** — does the questionnaire agent call `AskUserQuestion` (human-only) or also spawn a `playtest-reviewer` panel (ai-review / shadow) or use the blind `simulated-player` (pure-autonomous)?
3. **If Interview mode = ai-review or shadow:** before each iteration's questionnaire, **the user must record a screen+audio capture of their playtest**. In `ai-review` mode the questionnaire agent now **hard-gates** on this via `AskUserQuestion` at Step 1 — refusing to proceed without a path or explicit "screenshots only" choice. Have the recording ready before invoking the questionnaire. Recording length per loop:
   - Loop 2-3: 30s–3min covering the iteration's slice
   - Loop 4: 30s–1min of the hero shot + arenas
   - Loop 5: 60s–2min covering juice moments
   - Loop 6: the golden-path session (3–7min)
   After the recording, run `python ~/.claude/tools/video_prep.py <video> .playtests/loop<N>-iter<M>/` to produce the manifest the panel reads. Record the manifest path in PLAN's `## Playtest Recordings (Loop N)` table.
   - **Pre-flight sub-check (Gemini hybrid):** if `config.yaml > video_prep.gemini_enabled` is `true` (default), confirm a Gemini API key is reachable. Resolution order (same as AIConfig.cs on the Unity side — reuses gamescout's existing setup):
     1. `GEMINI_API_KEY` env var in the shell that will run `video_prep.py`
     2. `~/.gamescout/config.yaml` → `api_keys.gemini` (add `api_keys.gemini` once to `~/.gamescout/config.yaml`)
     If you're already using the image-gen tool, the key is almost certainly in option 2 already — no new setup needed. If neither is set, `video_prep.py` silently falls back to ffmpeg+Whisper. Set `gemini_enabled: false` in config.yaml to permanently disable. Check `manifest.gemini_mode` after each run to confirm which path executed.
4. **PlayerSettings.runInBackground** (Unity only) — must be `true` before any screenshot/visual work or unity-bridge will return black PNGs. Set once early; check at Loop 2 entry.
5. **Iteration ordering check** — confirm iteration numbers in PLAN are monotonic. The brick breaker session shipped with Iter 3 appearing after Iter 5 in the log (genuinely confusing during retrospective). New iteration entries get the next number in sequence — don't backfill.

## Loop 2 — Graybox Feel

5. **Op Rule 11 reminder.** Decide upfront whether each ephemeral effect uses scaled or unscaled time. UI elements unscaled; gameplay/cinematic effects scaled.
6. **Op Rule 15 reminder.** Controller / camera parameters that you might tune across iterations MUST be `[SerializeField]` from iter 1.

## Loop 3 — Core Content

7. **Locked-feel constants** — pull from PLAN `## Graybox Feel (Loop 2) > Locked-feel constants (at signoff)`. Don't drift these.
8. **Win/lose conditions defined** before content gen. Endless? Wave-based? Boss kill? Time-based?

## Loop 4 — Visuals

9. **Read `## Asset-Decision Statement (Loop 1)`.** Lazy-load skills based on the answers:
   - "Custom 3D models" yes/probably → load `/3d-modelling` + `/uv-unwrapping`
   - "Custom textures" yes/probably → load `/texturing`
10. **Read `~/.claude/skills/make-game/checklists/urp-gotchas.md`** (Unity URP only).
11. **Read `~/.claude/skills/make-game/checklists/blender-fbx-export.md`** (if custom 3D).
12. **Read `~/.claude/skills/make-game/templates/texture-prompts.md`** — canonical UV-baked albedo + downstream templates.
13. **Albedo verification gate** is mandatory per Step 4.5 of `loops/loop-4-visuals.md`. The `## Loop 4 Verification Log` section in PLAN is the contract. Vibe-check approval is anti-pattern #8.

## Loop 5 — Juice + Audio

14. **Op Rule 10 reminder** — single-source-of-truth for `Time.timeScale`, `RenderSettings.fog`, `AudioListener.volume`. Multiple writers + no aggregator = wedged state.
15. **Op Rule 11 reminder again** — every juice effect has a scaled-vs-unscaled decision. Default scaled for gameplay-coupled, unscaled for UI feedback.
16. **Op Rule 15 reminder** — `[SerializeField]` every magic constant in juice MonoBehaviours. Brick breaker cinematic took 3 iterations because knobs were hardcoded.

## Loop 6 — Broken-Check + Handoff

17. **Writer ≠ Validator** for broken-check. The agent that wrote the latest changes CANNOT also be the validator.
18. **Frame-count evidence** for Item 1 (Console errors) — not just "log looks clean," but `<N>s play / ~<count> frames / 0 errors`.

## Cross-cutting (any loop)

19. **Op Rule 16 (reproduce-before-grep).** Any bug report from the user → play-mode repro first, code search second. Costs 30s of repro to save 5+ min of grep on hallucinated bugs.
20. **Op Rule 17 (memory-mid-session).** When a non-obvious technique works, save the memory entry before moving on. Not at session end — by then you've forgotten which patterns were non-obvious.
