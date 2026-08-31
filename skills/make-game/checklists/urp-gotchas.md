# URP Gotchas Pre-Flight Checklist (Unity 6 URP)

Run through this list at the start of Loop 4 (and re-run when introducing new materials). Each item is a known failure mode from past projects that consumed real iterations. The tech-artist subagent is instructed to read this file at Loop 4 iter 1.

---

## 1. Emission needs `RealtimeEmissive` flag, not just the keyword

`material.EnableKeyword("_EMISSION")` + `material.SetColor("_EmissionColor", c)` is **NOT sufficient** in URP. Without:

```csharp
material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
```

…the emission feeds only into baked lightmaps (which a prototype doesn't have). At runtime the emission is silent — material reads black with no glow.

**Symptom:** "why don't the bricks glow?" through 3+ iterations of value tweaks.

**Check:** every emissive material has `globalIlluminationFlags = RealtimeEmissive` set programmatically OR `EmissionGlobalIllumination = Realtime` in the inspector.

---

## 2. `Image.Type.Filled` requires a source sprite

Creating a UI `Image` and setting:
```csharp
img.type = Image.Type.Filled;
img.fillMethod = Image.FillMethod.Horizontal;
img.fillAmount = 0.5f;
```
…renders **nothing** if `img.sprite == null`. Default behavior is solid color, ignoring `fillAmount`.

**Fix:**
```csharp
img.sprite = AssetDatabase.GetBuiltinExtraResource<Sprite>("UI/Skin/UISprite.psd");
// OR for runtime fallback: assign a generated white 2x2 sprite
```

**Symptom:** meter bar / progress bar invisible through 6+ iterations of "why doesn't this render?"

**Check:** any `Image` with `Type.Filled` or `fillAmount` usage has a non-null `sprite`.

---

## 3. MaterialPropertyBlock requires the shader keyword on the SHARED material

MPB lets you override per-instance values like `_EmissionColor`, but the GPU's shader variant is determined by the SHARED material's compile-time keywords. If `_EMISSION` is OFF on the shared material, no per-instance MPB color will render emission — the keyword gates the entire branch.

**Fix:** enable the required keyword on the shared material once, THEN use MPB for per-instance variation:
```csharp
sharedMat.EnableKeyword("_EMISSION");
sharedMat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
// Then per-instance:
var mpb = new MaterialPropertyBlock();
mpb.SetColor("_EmissionColor", kindTint * intensity);
renderer.SetPropertyBlock(mpb);
```

**Symptom:** MPB color overrides don't appear to do anything.

---

## 4. MPB stealth-overrides baked materials

If you switch a system from MPB-driven coloring (early prototype) to per-kind baked materials (Loop 4), **audit every MPB writer in the codebase** for redundant `_BaseColor` overrides. MPB is a higher layer in the override stack — it silently wins.

**Symptom:** baked `_BaseColor` per kind ignored; everything renders the MPB color (often a grey damage-tint), grey-washing the entire kind palette.

**Fix:** remove the obsolete MPB `_BaseColor` writer. Only use MPB for things that genuinely vary per-instance (like damage tint via `_EmissionColor`).

---

## 5. Normal maps need both `TextureImporterType.NormalMap` AND `sRGB = false`

When importing a normal map via editor script:
```csharp
var ti = (TextureImporter)AssetImporter.GetAtPath(path);
ti.textureType = TextureImporterType.NormalMap;
ti.sRGBTexture = false;
ti.SaveAndReimport();
```

Without `NormalMap` type, Unity treats it as color data and the lighting reads wrong. Without `sRGB = false`, the values get gamma-corrected and the normals are subtly off.

**Symptom:** lighting on the textured surface looks flat / wrong / "stylized but I didn't choose stylized."

---

## 6. Non-color maps (roughness, metallic, AO, emission masks) need `sRGB = false`

Anything that's not a color (linear data) needs `sRGB = false` at import. Otherwise gamma correction skews the values.

**Symptom:** roughness slider doesn't behave as expected; surfaces are too shiny or too matte regardless of value.

---

## 7. Slot tiling must match across all map slots on a material

If `_BaseMap` is tiled (3, 4) but `_EmissionMap` is at (1, 1), the emission smears across the surface instead of tiling with the base detail. Same issue for `_BumpMap`, `_MetallicGlossMap`, etc.

**Fix:**
```csharp
var st = mat.GetVector("_BaseMap_ST");  // (scaleX, scaleY, offsetX, offsetY)
mat.SetVector("_EmissionMap_ST", st);
mat.SetVector("_BumpMap_ST", st);
// etc.
```

Helper function recommended.

**Symptom:** texture detail looks fine but emission/normal pattern doesn't repeat with it — visible as smeared / stretched detail at any non-(1,1) tiling.

---

## 8. Camera needs `allowHDR = true` for HDR emission + bloom

If a camera has `allowHDR = false`, HDR emission values (color × 5.0 or higher) clamp to LDR. Bloom threshold-based registration breaks — emissions don't bloom because they never exceed the threshold post-clamp.

**Fix:**
```csharp
var camData = mainCam.GetUniversalAdditionalCameraData();
mainCam.allowHDR = true;
// And for the post-processing Volume's Bloom:
bloom.threshold.value = 0.8f;  // not 1.0+, allow registration of bright emissions
bloom.intensity.value = 0.5f;  // tune per project
```

**Symptom:** emission colors look fine on the surface but no corona bloom around them. Lanterns / neon strips read flat.

---

## 9. `PlayerSettings.runInBackground = true` for self-verification

By default, Unity stops rendering when the editor window loses foreground. The unity-bridge screenshot path then captures a frame buffer of zeros and returns a small mostly-black PNG.

**Fix:**
```csharp
PlayerSettings.runInBackground = true;
```

Run this as the first action of Loop 4. Unblocks bridge-driven screenshot capture for the rest of the loop, which the questionnaire pattern depends on.

---

## 10. URP shader graph emission output must be plugged to the right slot

If using ShaderGraph: the emission output goes to the master node's `Emission` slot, not the `Base Color` slot with high values. Plugging high values into Base Color won't bloom (no HDR registration in the base color channel by default).

**Symptom:** ShaderGraph that "should" emit reads as just-very-bright-flat-color, no bloom corona.

---

## 11. Post-processing Volume needs an actual Volume Component + profile

Creating a `Volume` GameObject and setting `isGlobal = true` is not enough. The Volume needs a `VolumeProfile` asset with the desired post-processing effects (Bloom, Vignette, ColorAdjustments, Tonemapping, etc.) populated.

Creating the profile via editor script: use `VolumeProfile` asset + `profile.Add<Bloom>()` etc. Don't ship an empty profile — it's a silent no-op.

**Symptom:** Volume exists but no post-processing effects visible. Empty profile.

---

## Programmatic pre-flight script (recommended at start of Loop 4)

Have the tech-artist agent (or lead) run this once at Loop 4 entry:

```csharp
// Editor script — invoke once at Loop 4 start
[MenuItem("Tools/Loop 4 — URP Pre-Flight")]
static void Preflight() {
    PlayerSettings.runInBackground = true;

    // Audit all materials in Assets/Materials/
    foreach (var matPath in AssetDatabase.FindAssets("t:Material", new[] {"Assets/Materials"})) {
        var path = AssetDatabase.GUIDToAssetPath(matPath);
        var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (mat.IsKeywordEnabled("_EMISSION")) {
            if (mat.globalIlluminationFlags != MaterialGlobalIlluminationFlags.RealtimeEmissive) {
                Debug.LogWarning($"{path}: _EMISSION enabled but GI flag not RealtimeEmissive");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                EditorUtility.SetDirty(mat);
            }
        }
    }

    // Audit camera HDR
    if (Camera.main && !Camera.main.allowHDR) {
        Debug.LogWarning("Main camera HDR disabled — bloom won't catch HDR emissions");
        Camera.main.allowHDR = true;
    }

    // Audit all Image.Type.Filled without sprite
    foreach (var img in Resources.FindObjectsOfTypeAll<UnityEngine.UI.Image>()) {
        if ((img.type == UnityEngine.UI.Image.Type.Filled) && img.sprite == null) {
            Debug.LogWarning($"{img.name}: Image.Type.Filled with null sprite — will render nothing");
        }
    }

    AssetDatabase.SaveAssets();
    Debug.Log("URP pre-flight complete.");
}
```

Adapt as the project grows. Items 1, 2, 8, 9 are auto-fixable from script; the rest are warnings the lead / tech-artist follows up on.
