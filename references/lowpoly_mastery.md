# NoMistake Low-Poly Mastery

This doctrine defines intentional low-poly modelling. The goal is the smallest mesh that preserves the required silhouette, planes, joints, readability and deformation quality—not the lowest possible polygon count.

## Priority order
1. Reference fidelity and silhouette.
2. Correct proportions and readable primary forms.
3. Clean topology and stable shading.
4. Deliberate polygon budget.
5. Secondary details and presentation.

Never sacrifice a defining contour merely to hit a triangle number.

## Topology by purpose
- Planar hard-surface: build from profiles, extrusions or clean boxes; preserve broad planes; add only intentional chamfers.
- Rounded props: use controlled rings and deliberate segment counts; inspect poles and silhouette.
- Organic/game assets: use designed cages, retopology or manual reduction around joints and silhouette. Uniform reduction is rarely the final topology strategy.
- Modular assets: share dimensions, pivots, grid increments and trim rules.
- AI-generated meshes: preserve a duplicate; inspect scale, transforms, disconnected islands, normals, non-manifold edges, thin spikes and hidden internal shells before cleanup.

## Polygon budgets
Every relevant spec should declare intended use, target platform, triangle budget (or unbounded), silhouette-critical zones, deformation zones, UV/material needs and modifier editability. Set budgets per asset and component. Spend polygons where they change silhouette, joints, curvature or shading. Keep flat, hidden and repetitive regions economical.

## Safe reduction decision tree
1. Remove genuinely redundant geometry and hidden internal faces first.
2. Fix duplicate vertices, loose geometry and bad topology only after inspecting what they belong to.
3. Simplify bevel widths/segments and primitive resolution at source.
4. Consider planar dissolve only on verified planar regions.
5. Test Decimate on a duplicate or reversible modifier stack.
6. Compare before/after from identical orthographic and perspective views.
7. Reject reductions that damage silhouette, UVs, material boundaries, sharp features, joints, normals or deformation.
8. Apply only when authorized; preserve the original.

Never promise a percentage reduction before measuring the evaluated mesh.

## Shading
Flat shading is a deliberate style choice, not a substitute for good topology. Use smooth shading only where the surface should read continuously. Use version-appropriate sharp-edge/normal workflows. Weighted normals cannot repair bad geometry. Inspect highlights and silhouette at final camera distance.

## Modelling discipline
- Block primary masses first; do not detail an unapproved silhouette.
- Prefer explicit profiles and controlled ring counts over dense default primitives.
- Avoid Subdivision Surface unless justified by the brief and evaluated cost.
- Bevel only meaningful edges, with consistent widths and low segment counts.
- Use mirror/array for genuinely repeated geometry.
- Keep origins, transforms, naming, collections and scale intentional.
- Keep source meshes and procedural modifiers recoverable.

## Required review gates
Blockout: proportions and silhouette pass in front/side/top views.
Low-poly pass: triangle budget measured; dense regions justified.
Topology pass: inspect boundaries, non-manifold edges, loose geometry, degenerate faces, normals and disconnected islands. Legitimate open surfaces must be documented.
Shading pass: inspect flat/smooth transitions, bevel highlights and material boundaries.
Final pass: render the same eight review views; compare before/after and verify the saved blend reopens.

## Communication contract
Report base and evaluated triangle counts separately. Explain destructive changes. Never call a mesh game-ready, manifold, optimized or error-free based on polygon count alone. State what remains unverified.
