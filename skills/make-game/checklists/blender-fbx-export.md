# Blender → Unity FBX Export Checklist

Read at Loop 4 entry if the Asset-Decision Statement said "Custom 3D models needed = yes/probably." Pairs with the existing `/3d-modelling` skill (which covers topology, modifier stacks, T-junctions) and `/uv-unwrapping` skill (which covers island detection, smart project vs seam unwrap).

This file covers the **export-import boundary** specifically — the bugs that bite when geometry is otherwise fine.

---

## The scale bug — `apply_unit_scale` and `global_scale`

**Default Blender FBX export behavior:**
```python
bpy.ops.export_scene.fbx(filepath=path, apply_unit_scale=True, global_scale=1.0)
```
Blender's default unit is "meter" but FBX writes a unit-conversion factor that Unity reads as cm-to-meter (×0.01). Result: a ~1.25-unit-wide mesh in Blender imports as ~0.0125 wide in Unity. Visually tiny.

**Fix at export (preferred):**
```python
bpy.ops.export_scene.fbx(
    filepath=path,
    apply_unit_scale=False,
    global_scale=1.0,
    bake_space_transform=True,   # also fixes the Z-up vs Y-up axis question
)
```

**OR fix at import:**
```csharp
var ti = (ModelImporter)AssetImporter.GetAtPath(fbxPath);
ti.globalScale = 100f;  // compensates for the ×0.01 cm conversion
ti.SaveAndReimport();
```

**Symptom:** meshes import at ~0.0125 wide and you reach for a ×100 runtime transform scale workaround. Don't ship that — fix the import pipeline instead.

---

## The axis bug — Z-up vs Y-up

Blender is Z-up. Unity is Y-up. Default FBX export injects a 270° X-rotation on the prefab root to compensate. If you `transform_apply` rotations before export AND set `bake_space_transform=True`, the FBX lands at clean (0,0,0) rotation in Unity.

If you don't, every prefab instantiated from the FBX has root rotation `(270, 0, 0)`. Visible as "props tipping over" or "marble appearing rotated."

**Fix:** before export, in Blender:
```python
import bpy
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# Then export with bake_space_transform=True (see above)
```

**Symptom:** instantiated props are tipped, lying flat, or pointing wrong direction in Unity.

See also `~/.claude/projects/<this-project>/memory/reference_blender_unity_axis.md` for the long-form convention (Blender Y = forward, NOT Z = up, for game asset spines).

---

## Collider sizing — never derive from `mesh.bounds` when transform scale ≠ 1

Bomb-with-fuse example from the brick breaker session: the fuse extended above the sphere body, pushing `mesh.bounds.center.y` to ~0.15 in mesh-local space. After ×100 transform scale, the collider's center sat 15 units off from the visual mesh. Bricks scattered everywhere.

**Wrong:**
```csharp
var col = go.GetComponent<BoxCollider>();
col.center = mesh.bounds.center;
col.size = mesh.bounds.size;
// Now apply transform.localScale = 100 → collider 15 units off
```

**Right — author from gameplay dimensions:**
```csharp
var col = go.GetComponent<BoxCollider>();
col.center = Vector3.zero;  // never derive
col.size = brickSize;  // authored, not derived
```

Cosmetic geometry (fuse, chain links, antennas) can extend past the collider. That's fine. The collider serves gameplay physics; the visual mesh serves art.

**Symptom:** physics objects fly through walls / off the level / land in wrong positions because their collider is offset from their visual.

---

## Import settings checklist (set via `ModelImporter` before SaveAndReimport)

```csharp
var ti = (ModelImporter)AssetImporter.GetAtPath(fbxPath);
ti.globalScale = 1.0f;                            // ASSUMING you exported with apply_unit_scale=False
ti.bakeAxisConversion = false;                    // ASSUMING you exported with bake_space_transform=True
ti.importMaterials = false;                       // we wire materials in tech-artist step, not at import
ti.importNormals = ModelImporterNormals.Import;   // use authored normals from Blender
ti.importTangents = ModelImporterTangents.Import; // needed for normal maps
ti.meshCompression = ModelImporterMeshCompression.Off;  // prototype-grade, compression off
ti.isReadable = false;                            // unless runtime mesh access needed
ti.SaveAndReimport();
```

For meshes with morph targets / blend shapes, also: `ti.importBlendShapes = true`.

---

## Material-slot assignment per FBX

Don't let `importMaterials = true` create default materials in `<FBX>.fbm/`. They clutter the project and override your tech-artist-authored materials. Instead:

1. `ti.importMaterials = false` at import
2. In the scene-builder editor script, assign materials per-mesh manually:
   ```csharp
   var mf = go.GetComponent<MeshFilter>();
   var mr = go.GetComponent<MeshRenderer>();
   mf.sharedMesh = AssetDatabase.LoadAssetAtPath<Mesh>(fbxPath);
   mr.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>(matPath);
   ```

If the FBX has multiple submeshes (one per material slot), the assignment is per-submesh via `mr.sharedMaterials` array.

---

## Quick visual sanity check after import

After importing an FBX, instantiate it once in a test scene at world origin (0,0,0):

- Does it appear at the size you authored in Blender? (catches the scale bug)
- Is it upright in Y? (catches the axis bug)
- Does its collider (if any) align with the visual? (catches the bounds-derived-collider bug)

This 30-second check at import time saves hours of "why is X happening?" debugging later.

---

## Related skills

- `/3d-modelling` — topology, modifier stack, T-junctions, transform_apply gotchas
- `/uv-unwrapping` — UV island detection, seam-based unwrap vs smart project
- `/texturing` — AI-generated PBR maps via `image_gen_tool` with UV-aware refs

Load these via the `Skill` tool when the Asset-Decision Statement says yes to custom 3D / custom textures.
