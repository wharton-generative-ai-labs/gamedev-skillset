# Loop 1 — Vision Lock

**Goal:** Produce a 1-page concept doc that the rest of the pipeline can refer back to. NO code, NO assets.

**Exit gate:** User confirms "yes this is the game" via `AskUserQuestion`.

---

## What gets produced

Append to the project PLAN doc, under `## Vision (Loop 1)`:

- **Working title** (one line)
- **Core verb** — what the player DOES every second of play. One sentence. ("Roll a marble through a tilting world." "Shoot waves of enemies in a top-down arena." "Time a 1-button jump over procedurally generated obstacles.")
- **Must-feel-like pitch** — one sentence. ("Must feel like Monkey Ball — chunky momentum, dramatic falls, last-second saves." "Must feel like Vampire Survivors — passive crescendo, screen filling with chaos.")
- **Reference games** — 2-3 actual games the user names. Note what specifically about each (combat feel? camera? level structure? art?).
- **Platform** — Unity / web / other.
- **Playability target** — 5–7 min handcrafted levels OR endless procedural OR something else.
- **What is NOT in scope** — explicit cuts. (No multiplayer. No save system. No story.)

Plus two NEW required subsections (see below):
- **Asset-Decision Statement** — which downstream skills will Loop 4-5 need?
- **Tooling preferences** — git, commit cadence, other process knobs.

This is the contract for the rest of the pipeline. Loops 2-5 questionnaires reference back to "the must-feel-like pitch" and "reference game X." Loop 4 entry reads the Asset-Decision Statement to lazy-load the right skills (`/3d-modelling`, `/texturing`, `/uv-unwrapping`) — without that statement, those skills don't load, and the prototype defaults to "textured cubes" (the exact failure mode from the brick breaker retrospective).

---

## Procedure

1. **Read the project plan** (or create it from `templates/PLAN-template.md` if missing).

2. **Use `AskUserQuestion` to collect each Vision field.** One question per field, multiple-choice + "other" where reasonable. Examples:

   - **Core verb:** "Which best describes the player's primary action?"
     - "Move + jump (platformer-like)"
     - "Move + shoot (shooter-like)"
     - "Move + dodge (bullet-hell / dodge-em-up)"
     - "Single-button reflex (1-button game)"
     - "Drag / drop / place (puzzle)"
     - "Other (describe)"

   - **Must-feel-like pitch:** open-ended single question, "If you had to name ONE existing game your prototype must feel like, which game and which specific feeling?"

   - **Reference games:** "Name 2 games you want to draw mechanics or feel from."

   - **Platform:** "Unity / Web (HTML+JS) / Other?"

   - **Playability target:** "Handcrafted levels (3-5 levels, ~5-7 min total) OR endless procedural (5-7 min sessions) OR Other?"

   - **Scope contract (MANDATORY — Op Rule 18):** "Complete game or bare prototype?"
     - "Complete small game (DEFAULT) — main menu, level/mode select with progression, settings (sensitivity/volume/invert where relevant), pause, results screens, persistence. The shell is scheduled work: skeleton in Loop 2, completed in Loop 3, themed in Loop 4, juiced in Loop 5."
     - "Bare prototype — core loop only, no shell. I understand it will boot straight into the arena."
     Record the answer in PLAN as `Scope contract: <complete-game | bare-prototype>`. A shell-less deliverable without a recorded `bare-prototype` answer is a pipeline failure, not a scope judgment call. (HITOFUDE shipped shell-less by silent default; the user's verdict was "this isn't a game.")

   - **Out of scope:** "Anything you want to explicitly cut from scope right now? (Common cuts: multiplayer, save system beyond PlayerPrefs, achievements, story.)" — Do NOT suggest cutting the settings menu or shell screens here; those are governed by the scope contract above.

3. **Asset-Decision Statement (NEW, mandatory).** One batched `AskUserQuestion` call with up to 4 questions. Each answer binds a specific skill or workflow at a specific later loop's entry. Record answers in PLAN under `## Asset-Decision Statement (Loop 1)`.

   - **Q: Custom 3D models needed?** (4 options)
     - "Yes — distinct silhouettes per gameplay entity matter" → binds `/3d-modelling` skill load at Loop 4 entry; Blender MCP on lead thread
     - "Probably — at least the player character / hero prop" → same as Yes
     - "Probably not — primitives + good textures is enough" → skip
     - "No — primitives only, even at ship time" → skip

   - **Q: Custom textures needed?** (4 options)
     - "Yes — surfaces are gameplay-relevant and need bespoke art" → binds `/texturing` skill load at Loop 4 entry; gen-image pipeline planned
     - "Probably — for hero surfaces only" → same as Yes
     - "Probably not — flat colors / shader-only / minimalist" → skip
     - "Procedural shaders, no textures" → skip

   - **Q: Audio approach?** (4 options)
     - "Procedural synth at runtime (no audio assets)" → Loop 5 uses SFX.cs procedural generator pattern (recommended for prototypes)
     - "Curated free SFX (Freesound / OpenGameArt)" → Loop 5 includes asset search
     - "Mix of procedural + curated" → both
     - "No audio in scope" → skip Loop 5 audio entirely

   - **Q: UI font?** (4 options)
     - "TextMeshPro with custom font asset (Google Fonts / etc.)" → Loop 4 includes font asset import
     - "TextMeshPro with default LiberationSans SDF" → no extra work
     - "Let Claude decide based on visuals" → defer to Loop 4 art bible
     - "Text-light prototype, font doesn't matter" → minimal TMP setup

   Hard rule that holds regardless of answer: **TMP is used from Loop 2 onward, never legacy `UnityEngine.UI.Text`.** See Loop 2's forbidden list. The UI-font question is about whether to install a custom font asset, not whether to use TMP.

4. **Tooling preferences (NEW, mandatory).** One batched `AskUserQuestion` call. Record under `## Tooling Preferences (Loop 1)`.

   - **Q: Is this project under git, and do you want commits at loop signoffs?** (4 options)
     - "Yes — project is git-tracked, commit at every loop signoff" → adds 6 commits over the project, free rollback
     - "Yes — git-tracked, but don't auto-commit (I commit manually)" → no agent commits
     - "No — not a git repo and I don't want one created" → no commits, no `git init`
     - "Initialize git now and commit at every loop signoff" → run `git init`, then commit per signoff

     Record the answer. If "commit at signoff" is selected, every loop's signoff step in subsequent loops appends a `git add . && git commit -m "<loop name> — signoff"` action. If not, skip those commands silently.

   - **Q: Interview mode for the pipeline's questionnaires?** (4 options)
     - "Human only — I answer; my answers drive iteration" → existing default flow
     - "AI review — I play AND record video; I answer questionnaire as ground truth; AI panel watches the recording and produces the verdict that drives iteration" → primary AI mode. Lead routes to `playtest-reviewer` panels grounded in real frames via `~/.claude/tools/video_prep.py`. Uses the **hybrid Gemini-ingest + Claude-panel pipeline** when `GEMINI_API_KEY` is set (recommended; cheaper + catches continuity/audio); falls back to ffmpeg+Claude when key is absent. Per-iteration video is mandatory.
     - "Shadow — I answer AND record video; my answers drive iteration; AI panel verdict logged for divergence" → identical to AI-review except the human's self-report drives change-apply. Use to calibrate the panel.
     - "Pure autonomous — no human input at all" → rare stress-test mode. Lead routes to `simulated-player` (blind, no video). Biased toward rubber-stamping; use only for pipeline regression tests.

     Record the answer under `## Tooling Preferences (Loop 1)` as `Interview mode: <answer>`. The `questionnaire` agent reads this on every invocation and branches Step 3 (delivery) accordingly. See `~/.claude/agents/playtest-reviewer.md` (primary AI mode) and `~/.claude/agents/simulated-player.md` (pure autonomous fallback).

     **If AI-review or Shadow is selected:** Loop 2-5 iterations require the user to record a screen + audio capture of their playtest. The lead pre-processes via `python ~/.claude/tools/video_prep.py <video> <out_dir>` before invoking the panel. With `GEMINI_API_KEY` set the script auto-uses the hybrid Gemini-first path; without it the ffmpeg+Whisper fallback runs. See `~/.claude/skills/make-game/checklists/loop-pre-flight.md` for the recording + env-var checklist.

5. **Write all answers into the PLAN doc** under the relevant subsections.

6. **Final signoff question** via `AskUserQuestion`:
   - "Vision looks like this: [recap, including asset-decision + tooling]. Are you ready to move on to Loop 2 (Graybox Feel)?"
     - "Yes, let's build the graybox prototype"
     - "Not quite — let me tweak the vision"
     - "Change scope first"

7. **On Yes:** mark Loop 1 status `done` with today's date in the Status table. If git-with-commits was selected, run the signoff commit. Read `loops/loop-2-graybox-feel.md`.

---

## What NOT to do in Loop 1

- Don't open Unity / web project files.
- Don't write any code.
- Don't generate or search for art.
- Don't design specific levels — that's Loop 3.
- Don't write a 5-page GDD. One page max. Vision lock is a short doc.
