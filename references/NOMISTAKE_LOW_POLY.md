# NoMistake Low-Poly System

NoMistake extends the original Blender Modeler workflow with an intentional
low-poly production discipline and non-destructive optimization tools.

## Core philosophy

Low-poly is deliberate shape design, not indiscriminate polygon deletion.
Silhouette, proportion, topology, shading and intended use determine where
polygons are spent. The source model is preserved during optimization.

## Tools

### Read-only audit

```sh
blender -b asset.blend --python scripts/lowpoly_audit.py -- --json audit.json --max-tris 5000
```

Reports base and evaluated triangle counts, vertices/edges/faces, connected
components, loose and boundary edges, non-manifold edges, degenerate faces,
n-gons, UV/material slots, modifiers and dimensions. A budget is optional.
Open boundaries are findings, not automatically errors: planes and cloth may
be intentionally open.

### Non-destructive optimization

```sh
# Create a 50% ratio Decimate modifier on a duplicate of selected meshes.
blender -b asset.blend --python scripts/lowpoly_optimize.py -- --ratio 0.5 --save-as optimized.blend

# Search for a ratio near a per-object triangle target.
blender -b asset.blend --python scripts/lowpoly_optimize.py -- --target-tris 2500 --objects Prop --save-as optimized.blend

# Apply Decimate only to the duplicate, never the source.
blender -b asset.blend --python scripts/lowpoly_optimize.py -- --ratio 0.4 --apply-copy --save-as optimized_applied.blend
```

The optimizer duplicates source meshes into `NoMistake_Optimized`, adds an
editable Decimate modifier by default, and reports measured before/after
triangle counts. Shape-key meshes are skipped rather than damaged. Use
`--objects A,B` or `--collection NAME` to scope the operation. If neither
is supplied, selected meshes are used, falling back to all scene meshes.
`--target-tris` is a per-object target; exact counts are not guaranteed by
Blender's Decimate algorithm.

## Quality workflow

1. Audit the original and save a baseline report.
2. Mark silhouette-critical, deformation and material/UV boundaries.
3. Optimize a duplicate using a measured ratio or target.
4. Compare identical orthographic and perspective views; inspect UVs, seams,
   normals, shading and silhouette at the intended camera distance.
5. Re-run the audit and the existing geometry checks.
6. Keep the original and optimized versions until the result is approved.

Neither a low triangle count nor a passing budget proves visual quality,
manifoldness, game readiness or 3D-print readiness. Review reports honestly.
