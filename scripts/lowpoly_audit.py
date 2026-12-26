"""Read-only mesh diagnostics for intentional low-poly modelling.

Run inside Blender:
  blender -b asset.blend --python scripts/lowpoly_audit.py -- --json audit.json --max-tris 5000

The audit never edits, repairs, decimates or saves the scene.
"""
import bpy
import json
import sys
from pathlib import Path


def _edge_usage(mesh):
    edge_map = {tuple(sorted(e.vertices)): i for i, e in enumerate(mesh.edges)}
    usage = [0] * len(mesh.edges)
    for poly in mesh.polygons:
        for key in poly.edge_keys:
            idx = edge_map.get(tuple(sorted(key)))
            if idx is not None:
                usage[idx] += 1
    return usage


def _components(mesh):
    adjacency = [[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].append(b)
        adjacency[b].append(a)
    seen = set()
    count = 0
    for start, links in enumerate(adjacency):
        if start in seen or not links:
            continue
        count += 1
        stack = [start]
        seen.add(start)
        while stack:
            v = stack.pop()
            for nxt in adjacency[v]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    loose_vertices = sum(not links for links in adjacency)
    return count, loose_vertices


def _mesh_metrics(mesh):
    mesh.calc_loop_triangles()
    usage = _edge_usage(mesh)
    components, loose_vertices = _components(mesh)
    areas = [p.area for p in mesh.polygons]
    return {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "faces": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "connected_components": components,
        "loose_vertices": loose_vertices,
        "loose_edges": sum(n == 0 for n in usage),
        "boundary_edges": sum(n == 1 for n in usage),
        "nonmanifold_edges": sum(n > 2 for n in usage),
        "degenerate_faces": sum(a <= 1e-12 for a in areas),
        "ngons": sum(len(p.vertices) > 4 for p in mesh.polygons),
    }


def audit_object(obj, depsgraph=None):
    if obj.type != "MESH":
        raise TypeError("Only mesh objects can be audited: " + obj.name)
    base = _mesh_metrics(obj.data)
    evaluated_metrics = None
    if depsgraph is not None:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        try:
            evaluated_metrics = _mesh_metrics(me)
        finally:
            ev.to_mesh_clear()
    return {
        "name": obj.name,
        "base": base,
        "evaluated": evaluated_metrics,
        "dimensions": [round(float(v), 6) for v in obj.dimensions],
        "scale": [round(float(v), 6) for v in obj.scale],
        "material_slots": len(obj.material_slots),
        "uv_layers": len(obj.data.uv_layers),
        "has_shape_keys": bool(obj.data.shape_keys),
        "modifiers": [
            {"name": m.name, "type": m.type, "enabled": bool(m.show_viewport)}
            for m in obj.modifiers
        ],
    }


def run(objects=None, max_tris=None, out_path=None, verbose=True):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    if objects is None:
        objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    rows = [audit_object(o, depsgraph) for o in objects if o.type == "MESH"]
    totals = {}
    for stage in ("base", "evaluated"):
        keys = ("vertices", "edges", "faces", "triangles", "loose_vertices",
                "loose_edges", "boundary_edges", "nonmanifold_edges",
                "degenerate_faces", "ngons")
        totals[stage] = {
            key: sum((r[stage] or r["base"])[key] for r in rows)
            for key in keys
        }
    measured = totals["evaluated"]["triangles"]
    budget_pass = None if max_tris is None else measured <= max_tris
    report = {
        "blend_file": bpy.data.filepath,
        "objects": rows,
        "summary": {
            "object_count": len(rows),
            "base": totals["base"],
            "evaluated": totals["evaluated"],
            "triangle_budget": max_tris,
            "budget_pass": budget_pass,
        },
    }
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    if out_path:
        path = Path(out_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered + "\n", encoding="utf-8")
    if verbose:
        print("LOW-POLY AUDIT: {} mesh objects | base {} tris | evaluated {} tris".format(
            len(rows), totals["base"]["triangles"], measured))
        if max_tris is not None:
            print("TRIANGLE BUDGET: {} / {} -> {}".format(
                measured, max_tris, "PASS" if budget_pass else "FAIL"))
        for row in rows:
            ev = row["evaluated"] or row["base"]
            print("  {}: {} -> {} tris | {} components | {} boundary / {} non-manifold edges".format(
                row["name"], row["base"]["triangles"], ev["triangles"],
                row["base"]["connected_components"], ev["boundary_edges"],
                ev["nonmanifold_edges"]))
    return report


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    output, max_tris, i = None, None, 0
    while i < len(argv):
        if argv[i] == "--json" and i + 1 < len(argv):
            output = argv[i + 1]
            i += 2
        elif argv[i] == "--max-tris" and i + 1 < len(argv):
            max_tris = int(argv[i + 1])
            i += 2
        else:
            raise SystemExit("Unknown argument: " + argv[i])
    report = run(max_tris=max_tris, out_path=output)
    if max_tris is not None and not report["summary"]["budget_pass"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
