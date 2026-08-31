---
name: tech-artist Loop 4 lessons
description: Transferable lessons for the tech-artist agent on make-game Loop 4 visual passes, derived from the Avalaunch retro.
type: feedback
---

# tech-artist — accumulated lessons

## Avalaunch (Loop 4, 2026-06-18)

Final user verdict: Looks 1-4/10. The block-emission-flooding limitation I flagged ended up being the biggest visual-failure driver — but I closed Pass 2 with "Shader Graph rim-light isn't a blocker, ready for VQA". That was the wrong call.

### What landed (both passes)
- Surgical URP fixes: RealtimeEmissive flag awareness, smoothness gate behavior, FindObjectsInactive for inactive panels, BG quad Y-rotation (Blender vs Unity axis convention), GlyphRenderMode compile error, Mat_Spike addition, smoothness/specular gate at 0.05 threshold.

### What didn't
- The 3-condition trigger for "Shader Graph REQUIRED, not optional" went unnamed in Pass 2 — moodboard requires it, URP/Lit cannot deliver, all other fixes are cosmetic until that gap closes.

### Lessons

1. **When the moodboard shows rim lighting, silhouette outlines, edge-glow, cel bands, or any look where lighting concentrates on the object's edges**, open the Shader Graph pass BEFORE touching any other asset — because discovering the gap after all other fixes are complete makes it impossible to recover within the iteration budget.

2. **When you reduce emission to stop scene-flooding and screenshots still look flat**, escalate to Shader Graph immediately — because the root cause is uniform vs. directional emission, and no scalar value fixes that architectural mismatch.

3. **The 3-condition rule that triggers "Shader Graph REQUIRED not optional":**
   - The moodboard shows light/color concentrated on edges or silhouettes (rim, outline, fresnel, cel bands)
   - The desired look is directional (depends on the angle between surface normal and camera/light), not volumetric
   - Reducing emission intensity makes the object look flat but does not change the spatial distribution of the glow
   When ANY of those 3 are true, URP/Lit cannot deliver. File this in iteration 1 of Loop 4, not as a closing note.

4. **When a Quad or Plane background layer is invisible in-game**, check the Cull mode and rotation first — because URP's default back-face culling silently hides any mesh whose normal faces away from the camera, and screenshots show blank rather than wrong. Fix: 180° Y-rotation on the GameObject, or switch to thin Cube primitive (6-sided so visible from any angle).

5. **When a texture is assigned in the material but the object still renders as solid color**, verify the shader slot name (`_BaseMap` not `_MainTex` for URP/Lit), color space (sRGB for albedo only), AND UV tiling on the mesh — because trivial 1×1 tiling on large-world-unit geometry can hide a valid texture assignment.

6. **When searching for a panel object to assign materials or colors at edit time**, always use `FindObjectsByType<T>(FindObjectsInactive.Include)` — because the older `FindObjectOfType` skips inactive GameObjects (like a hidden GameOverPanel), silently no-ops, and looks like a successful exec but changes nothing.

7. **When a Blender FBX faces the wrong direction in Unity**, apply a Y-rotation on the GameObject rather than re-exporting — because the mismatch is almost always the Blender +Y / Unity +Z forward-axis convention, which is a per-instance transform fix, not a source-file defect. Don't pay the re-export round-trip cost for what is a one-line Quaternion.Euler(0, 180, 0).

8. **When setting emission color at runtime via script**, always call `material.EnableKeyword("_EMISSION")` alongside the color set AND set `material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive` — because URP/Lit strips the emission keyword at import time if the property was zero in the .mat file, and the color assignment no-ops without re-enabling it.
