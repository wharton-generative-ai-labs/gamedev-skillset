---
name: visual-qa Loop 4 lessons
description: Transferable lessons for the visual-qa agent on make-game Loop 4 audits, derived from the Avalaunch retro.
type: feedback
---

# visual-qa — accumulated lessons

## Avalaunch (Loop 4, 2026-06-18)

Final user verdict: Looks 1-4/10. Both audits returned NEEDS_OVERHAUL, both were directionally correct, the listed S1s got fixed — and the game still shipped at "visual mess". The failure mode: **NEEDS_OVERHAUL without a stated unlock condition is a loop with no exit.**

### What landed
- Audit 2's S1 identification: void sky teal (BG quad backface cull), missing sun, block bodies not dark — all real defects.
- Audit 1's call that Saturday-morning cartoon direction felt incoherent contributed to the synthwave pivot decision.

### What missed
- **"Textures not applied" was a false positive** (was UV-tiling insufficient — texture IS applied, just invisible at game-camera distance).
- **Editor letterbox sidebar flagged as in-game S1** — capture artifact misread.
- **Moodboard-vs-URP/Lit gap never named as the loop-killing structural constraint** — tech-artist fixed listed symptoms while root cause stayed unaddressed.

### Lessons

1. **When a visual anomaly appears only at the screen border or in a region the game camera never covers** (gray letterbox bars, Editor chrome), cross-check Camera background color, Canvas bounds, and Game View resolution before filing it — because unity-bridge screenshots capture the full Editor Game view window INCLUDING letterbox padding when game resolution mismatches capture resolution. Filing this as S1 wastes a fix iteration and erodes audit trust.

2. **When geometry looks flat or solid-colored despite textures existing in Assets**, query the material's `_BaseMap` assignment AND the UV tiling scale on the mesh before writing "texture not applied" — because an FBX or Unity primitive can have a valid texture assignment that is invisible at game-camera distance due to UV scale (1,1) on large-world-unit geometry. The correct diagnosis is "UV tiling insufficient," not "missing texture."

3. **When the moodboard shows edge-glow, rim-light silhouette, or per-face emissive banding on geometry**, explicitly state in Audit 1 whether URP/Lit uniform-emission can reproduce that look — because URP/Lit emits across the entire surface uniformly; isolated edge emission requires Shader Graph. If this gap is not named CRITICAL in iteration 1, the loop spends all its budget on fixable symptoms and still ships a visual mess because the structural shader constraint was never addressed.

4. **When issuing a NEEDS_OVERHAUL verdict, ALSO write "this verdict clears when: [specific condition]"** — because without an unlock condition, the verdict can recycle correctly while the tech-artist fixes listed S1s and the structural root cause goes unaddressed. The failure mode is not false positives; it is correct verdicts with no exit criteria.

5. **When the art bible mandates bloom or any post-processing effect as core to the aesthetic**, verify that effect is active and correctly configured BEFORE evaluating any other visual element — because emissive materials in a neon/synthwave style read as flat colored surfaces without bloom, making the entire style assessment invalid. Bloom is not polish; it is a prerequisite for the style to exist.

6. **When auditing any visual pass, open the moodboard alongside each screenshot and call out the single largest gap before listing any other issues** — because user final verdicts ("visual mess") are about aggregate impression relative to the moodboard promise, not individual technical defects. The first question is always "does this feel like the moodboard?"

7. **When running the first visual-qa audit on a new art direction, spend the opening pass evaluating whether the direction is achievable within the pipeline's constraints before cataloging surface defects** — because defect lists are fixable in a patch; pipeline constraints (shader model, UV requirements, post-processing budget) are architectural and require a pivot or new technical investment. Catching the constraint in Audit 1 saves the entire loop.
