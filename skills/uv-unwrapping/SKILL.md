---
name: uv-unwrapping
description: UV unwrapping decisions and inspection for game meshes in Blender. Use when a mesh needs to be unwrapped before texturing, when you want to inspect/visualize an existing UV layout, or when deciding whether to repack/reunwrap vs leave existing UVs alone. Covers island detection, classification, layout export, and the trap of "repacking working UVs."
---

# UV Unwrapping

For game meshes that will be textured next. Operates in Blender via `bpy` / `bmesh`.

## When to use

- A mesh needs unwrapping before texturing (seams, islands, packing).
- You want to inspect or visualize an existing UV layout (island detection, classification, layout export).
- You are deciding whether to repack / re-unwrap, or leave working UVs alone.

Sits in the middle of the art chain: 3d-modelling -> **uv-unwrapping** -> texturing.
## First rule: don't repack UVs that are already working

If a mesh has UVs that texture correctly on its current material, **leave them alone**. The "let me clean this up by repacking into a grid" reflex breaks the existing texture mapping and is almost always a waste. Repacking is only the right call when:
- The mesh has never been unwrapped (default 1-to-1 face mapping).
- Multiple meshes need to share a single texture atlas — and you've decided that consolidation is worth the texturing rework.
- The current UVs have actual problems (overlapping islands you didn't intend, severe distortion, faces with zero UV area).

When in doubt, sample the UV bbox per object and per-island first — see "Inspecting UVs" below — before changing anything.

## Inspecting UVs

Per-object UV range:
```python
import bpy
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.uv_layers: continue
    uv = o.data.uv_layers.active.data
    us = [d.uv[0] for d in uv]; vs = [d.uv[1] for d in uv]
    print(o.name, (min(us), min(vs), max(us), max(vs)))
```

If multiple meshes occupy the same 0..1 UV space (e.g. both Bumper_F and Bumper_R go 0..1), they're using independent UV layouts even if visually overlapping in UV editor. That's normal — each mesh has its own UV layer.

## Computing UV islands (when you need them)

A UV island = a connected component of faces in UV space. Two adjacent faces are in the same island iff they share an edge AND the UV coordinates on both endpoints of that edge match across both faces.

Standard union-find implementation works:
```python
import bmesh
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
uv = bm.loops.layers.uv.active
parent = list(range(len(bm.faces)))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
def union(a,b):
    ra,rb=find(a),find(b)
    if ra != rb: parent[ra] = rb
def loop_uv_for(face, vidx):
    for l in face.loops:
        if l.vert.index == vidx: return tuple(l[uv].uv)
EPS = 1e-5
for e in bm.edges:
    if len(e.link_faces) != 2: continue
    f1, f2 = e.link_faces; va, vb = e.verts
    u1a = loop_uv_for(f1, va.index); u2a = loop_uv_for(f2, va.index)
    u1b = loop_uv_for(f1, vb.index); u2b = loop_uv_for(f2, vb.index)
    if None in (u1a,u2a,u1b,u2b): continue
    if (abs(u1a[0]-u2a[0])<EPS and abs(u1a[1]-u2a[1])<EPS and
        abs(u1b[0]-u2b[0])<EPS and abs(u1b[1]-u2b[1])<EPS):
        union(f1.index, f2.index)
islands = {}
for f in bm.faces: islands.setdefault(find(f.index), []).append(f.index)
island_list = sorted(islands.values(), key=len, reverse=True)
```

Sort descending by face count — the biggest islands are usually the visually important surfaces (e.g. cargo box side panels on a truck).

## Classifying islands (descriptors for the LLM / for yourself)

Once you have islands, give each a short descriptor based on the 3D geometry it covers — face normal direction + centroid position. Useful labels for vehicles: `cab L`, `cab R`, `cab front`, `cab back`, `cab top`, `box L`, `box R`, `box top`, `box back`, `box front`, `box floor`. For other meshes adapt naturally (`side`, `cap +Y`, `cap -Y`, etc.).

Area-weighted normal averaging avoids small-face noise:
```python
nrm = np.zeros(3); cen = np.zeros(3); total = 0
for fi in faces:
    f = bm.faces[fi]; a = f.calc_area()
    n = mw.to_3x3() @ f.normal; c = mw @ f.calc_center_median()
    nrm += np.array([n.x, n.y, n.z]) * a
    cen += np.array([c.x, c.y, c.z]) * a
    total += a
nrm /= total; cen /= total
```

Then pick the dominant axis (largest |component|, with a 1.4× tiebreak threshold — if no axis dominates, leave the descriptor empty for "sliver" / "seam"). Combine with a region prefix from `cen`'s position relative to the mesh's bbox midpoint along the long axis.

## Exporting UV layouts as PNG

For texture-painting reference or compositing onto AI-generated textures:
```python
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.export_layout(filepath=out_png, mode='PNG', size=(1024,1024),
                         opacity=0.0, export_all=False)
bpy.ops.object.mode_set(mode='OBJECT')
```

`opacity=0.0` gives you **transparent fill with white outlines only** — what you want for compositing as an overlay. `opacity=1.0` fills each face with a solid color, which is usually NOT what you want for reference compositing.

The exported edges are 1 px thin on 1024². If you composite them later, **dilate the alpha by 1-2 px** so the lines are visible:
```python
a2 = np.maximum.reduce([a, np.roll(a,1,0), np.roll(a,-1,0), np.roll(a,1,1), np.roll(a,-1,1)])
```

## "Island-ID textures" (for AI texturing pipelines)

When you'll feed mesh views into an image-gen model, render a texture where each UV island is a unique color + small text descriptor inside the island bbox. This is one of the most useful artifacts you can hand the model. See the `texturing` skill for the full workflow.

Briefly: rasterize each face's UV triangle into a 1024² image colored by island ID using GPU offscreen + `SMOOTH_COLOR` shader, then draw small `blf` labels at each island's UV centroid (adaptive font size — fit it inside the island bbox at 85%, skip text on islands too small for size-10 font, leave them color-only).

## Multi-object UV packing is finicky in Blender

If you do need to share an atlas across multiple meshes, `bpy.ops.uv.pack_islands()` in multi-object edit mode **does not always pack across meshes** — sometimes each mesh's UVs get repacked independently into its own 0..1 square. If you observe this (e.g. body and bumper both span 0..1 after a "shared" pack), give up on `pack_islands` and write a deterministic grid-layout pack in Python: N×M cells, each mesh gets one cell, scale-to-fit with aspect preserved + small padding. Code is short and predictable; the operator is not.

## Mirror modifiers and UV gotchas

If a mesh has a Mirror modifier (or recently had one applied via `Apply`), the mirrored half typically shares UV coords with the original. This is FINE for textures that should be left-right symmetric, but means that asymmetric content (e.g. text only on the left side) won't work — it'll appear mirrored on the right. Either:
- Un-mirror by separating the halves and giving them independent UVs (a real unwrap pass).
- Or accept the symmetry constraint when planning the texture.

## Topology bugs that break unwrapping

- **T-junctions** (a vertex on an edge that isn't endpoint of that edge for the neighboring face) → produce island bridging or weird seams. Avoid by maintaining quad/triangle uniformity around adjacent faces.
- **Loose edges** (edges with no face) → confuse UV operators silently. Delete via Edit Mode → Select All by Trait → Loose.
- **Doubled vertices at mirror seams** → cause split UVs that should be welded. After applying Mirror, run Merge by Distance with a small threshold.
- **transform_apply gotcha** → if you Apply Scale on a mirrored mesh before applying the Mirror modifier, you can end up with negative scale that flips face normals on one half. Always: Apply Mirror first, then Apply Scale.

## When to re-unwrap from scratch

- The current UVs have islands of dramatically different texel densities (one island gets 10× the texture per unit area as another). Fix with `bpy.ops.uv.average_islands_scale()` first; if that's still bad, re-seam and re-unwrap.
- You changed the mesh significantly (added/removed faces).
- You're consolidating multiple meshes onto a single atlas (a serious decision — texturing each mesh independently is usually less work).

Otherwise: leave the UVs alone. Texture the model with the UVs as-is.
