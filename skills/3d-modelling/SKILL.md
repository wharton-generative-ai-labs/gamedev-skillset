---
name: 3d-modelling
description: 3D modelling techniques and pitfalls for game assets in Blender. Use when building or editing a 3D mesh (vehicles, props, characters with chunky/low-poly style). Covers preferred topology approaches (Box+Mirror, no booleans), common bugs to watch for (T-junctions, mirror seams, transform_apply gotchas), and downstream concerns that bite if you ignore them (UV layout, material slot proliferation).
---

# 3D Modelling

For game assets being built in Blender. Focus is on stylized / low-poly / chunky assets that will be UV-unwrapped, textured, and brought into Unity.

## When to use

- Building or editing a 3D mesh in Blender for a game asset (vehicles, props, chunky / low-poly characters).
- Choosing a topology approach before modeling starts.
- Debugging shading or seam artifacts (T-junctions, mirror seams, transform_apply surprises).

First step of the art chain: **3d-modelling** -> uv-unwrapping -> texturing.
## Topology philosophy

- **Box modelling with Mirror modifier (the "M1" approach) beats CSG / booleans for game vehicles.** Booleans produce inconsistent topology with thin slivers and n-gons that wreck UV unwrap and create shading artifacts. Box+Mirror gives you predictable quads, a single seam down the centerline, and a known UV layout when you're done.
- **Quads first, triangles only at intentional cap points.** Game engines triangulate at import — Blender doesn't need to triangulate for you, and quads give you better edge flow for tweaking.
- **N-gons** (faces with >4 verts) are usually fine in Blender but will be triangulated on engine import. The triangulation algorithm is deterministic but ugly — if a face is visible up-close, avoid n-gons.
- **Subdivision surfaces** are great for hero assets but overkill (and topology-fragile) for low-poly game props. Default to "model the silhouette in low-poly quads, don't subdivide."

## Common topology bugs to watch for

- **T-junctions** — a vertex sits on an edge between two faces but isn't shared with the adjacent face. Causes shading artifacts and breaks UV unwrap at the seam. Fix by either splitting the longer edge to include the vertex on both sides, or merging the floating vertex into the edge.
- **Loose edges** — edges with no face attached. Invisible in normal viewport, will be silently dropped on engine import, can confuse UV operators in the meantime. Edit Mode → Select All by Trait → Loose Edges → X.
- **Doubled vertices at mirror seams** — when you Apply a Mirror modifier without first making sure the centerline vertices are exactly at X=0, you get pairs of nearly-overlapping verts. Edit Mode → Select All → Mesh → Clean Up → Merge by Distance (0.0001) immediately after applying any Mirror.
- **Inverted normals on one half after Apply Scale** — if you applied a non-uniform or negative scale before applying the Mirror modifier, you can end up with one half having flipped face normals. Always: Apply Mirror first, then Apply Scale (`Ctrl+A → All Transforms` is fine after Mirror is applied).
- **Coincident faces** — two faces in exactly the same place (often from accidental extrude-with-zero-distance). Causes Z-fighting in the renderer. Detect via Edit Mode → Select All by Trait → Interior Faces or by visual artifact.

## Sanity-check after structural changes

Run after any major edit (Apply Mirror, Apply Scale, mesh boolean, big extrude):
```python
import bpy, bmesh
o = bpy.context.active_object
bm = bmesh.new(); bm.from_mesh(o.data)
print('verts', len(bm.verts), 'edges', len(bm.edges), 'faces', len(bm.faces))
print('loose_edges', sum(1 for e in bm.edges if not e.link_faces))
print('non_manifold_edges', sum(1 for e in bm.edges if not e.is_manifold))
print('ngons', sum(1 for f in bm.faces if len(f.verts) > 4))
print('tris', sum(1 for f in bm.faces if len(f.verts) == 3))
bm.free()
```

If non-manifold edges > 0 on a mesh that's supposed to be a closed solid, find and fix them before moving on.

## Material slots — don't proliferate them needlessly

When a mesh ends up with 8 different material slots (one per "color region" of the model), that's usually a smell of over-engineering. For game meshes:
- Use **one material per mesh** when possible, with the material's albedo encoding all the color regions via the UV layout + texture.
- Use 2 materials only when you genuinely need different shading properties (e.g. an emissive sign vs a matte body) and a single shader graph can't capture both elegantly.
- 8 material slots on a single mesh means 8 draw calls (or one batched call with material-index attribute). Either way, more work for both the engine and the artist later when you change the look.

Once a mesh has too many slots, collapse via:
```python
me = obj.data
me.materials.clear()
me.materials.append(target_mat)
for p in me.polygons: p.material_index = 0
```

## Parts that share data: convention vs separation

You can either:
- (a) **Separate part objects with shared mesh data.** E.g. 4 wheels each as their own object, all referencing the same Mesh datablock. Edit one → all four update. Good for parts that should always be identical (wheels, fence posts).
- (b) **One mesh, four extruded wheels.** Single object, single mesh. Hard to animate independently, easy to texture, single draw call.

For game vehicles where wheels rotate: (a) so each wheel can have its own transform animation. For static props (fence): (b) is fine.

## Origins and pivots

Set object origins deliberately:
- Vehicle body origin: at the contact point with the ground (so positioning the vehicle uses Z=0 as "wheels touching ground").
- Wheel origins: at the wheel hub center (the rotation axis), not at the bottom contact point.
- Lollipop / decoration origins: at the mount point of attachment, so you can swap or animate.

`Object → Set Origin → Origin to 3D Cursor` is the precise tool. Snap the 3D cursor to the desired location first (Shift+S menu).

## Sizing for game engine consistency

If the target is Unity:
- Default Blender unit = 1 m, default Unity unit = 1 m. Numbers transfer cleanly.
- For game assets, model at realistic scale (a 4-meter truck is 4 Blender units long), NOT artist-convenience scale (e.g. "I'll make it 10 units and resize on import"). Mismatched scales cause physics weirdness, lighting weirdness, and Unity import-time scale-multipliers that are easy to forget.

## When to use the Mirror modifier vs apply it

- Keep Mirror modifier UNAPPLIED during modelling — easier to edit symmetrically.
- Apply Mirror BEFORE UV unwrapping if you want asymmetric UV layouts (e.g. text on only one side).
- Apply Mirror BEFORE Apply Scale (see normals bug above).
- After applying Mirror, immediately Merge by Distance to clean up centerline doubles.

## What "done modelling" means

Mesh is ready to hand off to UV unwrapping when:
- Topology is clean (no loose edges, no T-junctions, no doubled verts).
- All modifiers either applied or intentionally kept un-applied (note in description).
- Origin is at the gameplay-meaningful pivot.
- Scale is real-world meters.
- The object is at world origin OR at its intended gameplay position (your call which).
- Has a single (or carefully-considered multiple) material slot, even if just a placeholder.
- Mesh is named meaningfully (`Candy_Bumper_F`, not `Cube.043`).

Don't UV unwrap until topology is final — every retopo invalidates the unwrap.

## Inspecting a mesh you didn't build

When you inherit a `.blend` and need to understand the geometry:
```python
import bpy
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    me = o.data
    print(f'{o.name}: V={len(me.vertices)} E={len(me.edges)} F={len(me.polygons)}',
          f'mods={[m.type for m in o.modifiers]}',
          f'mats={[m.name if m else None for m in me.materials]}')
```

For inheriting a vehicle / multi-part model, also check the parent hierarchy (`o.parent.name`) to find the rig — usually an Empty named after the asset (e.g. `JellyTruck`) parents all the parts.

## When to delegate vs do it yourself

- Quick mesh tweaks (move a vert, fix a normal, scale a part): do it yourself via `bpy.ops` or direct vertex manipulation in `bpy.data.objects[...].data.vertices`.
- Full retopo or significant rebuild: usually faster to do interactively in Blender than to script — script the tedious parts (selecting, applying modifiers in batch) but expect to drive the modelling itself in the GUI.
- Procedural / generative geometry: scriptable end-to-end, no GUI needed. Geometry Nodes are an alternative if the procedural logic should live in the .blend.
