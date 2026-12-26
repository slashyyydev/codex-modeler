#!/usr/bin/env python3
"""Read-only low-poly mesh audit. Run: blender -b file.blend --python scripts/lowpoly_audit.py -- --json report.json --max-tris 5000"""
import bpy
import json
import sys
from pathlib import Path

def mesh_stats(obj, depsgraph):
    mesh = obj.data
    mesh.calc_loop_triangles()
    base_tris = len(mesh.loop_triangles)
    evaluated = obj.evaluated_get(depsgraph)
    eval_mesh = evaluated.to_mesh()
    try:
        eval_mesh.calc_loop_triangles()
        evaluated_tris = len(eval_mesh.loop_triangles)
    finally:
        evaluated.to_mesh_clear()
    edge_map = {tuple(sorted(e.vertices)): i for i, e in enumerate(mesh.edges)}
    edge_use = [0] * len(mesh.edges)
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            idx = edge_map.get(tuple(sorted(key)))
            if idx is not None:
                edge_use[idx] += 1
    return {
        "vertices": len(mesh.vertices), "edges": len(mesh.edges),
        "faces": len(mesh.polygons), "triangles_base": base_tris,
        "triangles_evaluated": evaluated_tris,
        "loose_edges": sum(n == 0 for n in edge_use),
        "boundary_edges": sum(n == 1 for n in edge_use),
        "nonmanifold_edges": sum(n > 2 for n in edge_use),
        "material_slots": len(obj.material_slots),
        "uv_layers": len(mesh.uv_layers),
        "modifiers": [{"name": m.name, "type": m.type,
                       "show_viewport": m.show_viewport} for m in obj.modifiers],
        "dimensions": [round(float(v), 6) for v in obj.dimensions]
    }

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    output, max_tris, i = None, None, 0
    while i < len(argv):
        if argv[i] == "--json" and i + 1 < len(argv):
            output = Path(argv[i + 1]); i += 2
        elif argv[i] == "--max-tris" and i + 1 < len(argv):
            max_tris = int(argv[i + 1]); i += 2
        else:
            raise SystemExit("Unknown argument: " + argv[i])
    depsgraph = bpy.context.evaluated_depsgraph_get()
    report = {"blend_file": bpy.data.filepath, "objects": {}, "summary": {}}
    totals = {k: 0 for k in ("vertices", "edges", "faces", "triangles_base",
              "triangles_evaluated", "loose_edges", "boundary_edges", "nonmanifold_edges")}
    for obj in sorted(bpy.data.objects, key=lambda o: o.name.lower()):
        if obj.type != "MESH":
            continue
        stats = mesh_stats(obj, depsgraph)
        report["objects"][obj.name] = stats
        for key in totals:
            totals[key] += stats[key]
    report["summary"] = totals
    report["summary"]["objects"] = len(report["objects"])
    report["summary"]["triangle_budget"] = max_tris
    measured = totals["triangles_evaluated"]
    report["summary"]["budget_pass"] = None if max_tris is None else measured <= max_tris
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    if max_tris is not None and measured > max_tris:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
