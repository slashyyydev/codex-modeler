"""Non-destructive low-poly optimization for Blender mesh assets.

Examples:
  blender -b source.blend --python scripts/lowpoly_optimize.py -- --ratio 0.45 --save-as optimized_copy.blend
  blender -b source.blend --python scripts/lowpoly_optimize.py -- --target-tris 2500 --objects Chair,Legs --save-as optimized_copy.blend
  blender -b source.blend --python scripts/lowpoly_optimize.py -- --ratio 0.5 --apply-copy --save-as optimized_copy.blend

Original objects are never modified. Each result is a duplicate in a dedicated
collection. By default the Decimate modifier remains editable and unapplied.
"""
import bpy
import json
import sys
from pathlib import Path

COLLECTION_NAME = "NoMistake_Optimized"


def _evaluated_triangles(obj, depsgraph):
    ev = obj.evaluated_get(depsgraph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        return len(mesh.loop_triangles)
    finally:
        ev.to_mesh_clear()


def _decimate_delimit(mod):
    prop = mod.bl_rna.properties.get("delimit")
    if not prop:
        return
    supported = {item.identifier for item in prop.enum_items}
    preferred = {"NORMAL", "MATERIAL", "SEAM", "SHARP", "UV"}
    mod.delimit = preferred.intersection(supported)


def _new_collection():
    coll = bpy.data.collections.get(COLLECTION_NAME)
    if coll is None:
        coll = bpy.data.collections.new(COLLECTION_NAME)
        bpy.context.scene.collection.children.link(coll)
    return coll


def _duplicate_source(source, collection):
    duplicate = source.copy()
    duplicate.data = source.data.copy()
    duplicate.name = "NM_OPT_" + source.name
    duplicate.data.name = "NM_OPT_MESH_" + source.data.name
    collection.objects.link(duplicate)
    duplicate.matrix_world = source.matrix_world.copy()
    duplicate["nomistake_source_object"] = source.name
    duplicate["nomistake_original_preserved"] = True
    return duplicate


def _choose_ratio(duplicate, target_tris, depsgraph):
    base = _evaluated_triangles(duplicate, depsgraph)
    if target_tris >= base:
        return 1.0, base, base
    mod = duplicate.modifiers.new("NoMistake_Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    _decimate_delimit(mod)
    low, high = 0.01, 1.0
    best_ratio, best_count = low, base
    # Decimate triangle count is monotonic enough for a bounded search, but
    # the final measured count is authoritative and may not equal the target.
    for _ in range(18):
        mid = (low + high) / 2.0
        mod.ratio = mid
        bpy.context.view_layer.update()
        count = _evaluated_triangles(duplicate, depsgraph)
        if count <= target_tris:
            best_ratio, best_count = mid, count
            low = mid
        else:
            high = mid
    mod.ratio = best_ratio
    bpy.context.view_layer.update()
    return best_ratio, base, _evaluated_triangles(duplicate, depsgraph)


def optimize_objects(objects, ratio=0.5, target_tris=None, apply_copy=False):
    if target_tris is None and not (0.01 <= ratio <= 1.0):
        raise ValueError("ratio must be between 0.01 and 1.0")
    if target_tris is not None and target_tris < 4:
        raise ValueError("target-tris must be at least 4")
    coll = _new_collection()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    results = []
    for source in objects:
        if source.type != "MESH":
            results.append({"source": source.name, "status": "skipped_non_mesh"})
            continue
        if source.data.shape_keys:
            results.append({"source": source.name, "status": "skipped_shape_keys",
                            "reason": "Shape-key meshes are preserved unchanged."})
            continue
        duplicate = _duplicate_source(source, coll)
        base_count = _evaluated_triangles(source, depsgraph)
        if target_tris is None:
            mod = duplicate.modifiers.new("NoMistake_Decimate", "DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = ratio
            _decimate_delimit(mod)
            bpy.context.view_layer.update()
            after_count = _evaluated_triangles(duplicate, depsgraph)
            chosen_ratio = ratio
        else:
            chosen_ratio, _, after_count = _choose_ratio(duplicate, target_tris, depsgraph)
            if chosen_ratio == 1.0 and not duplicate.modifiers:
                pass
        if apply_copy:
            bpy.context.view_layer.objects.active = duplicate
            duplicate.select_set(True)
            for obj in bpy.context.selected_objects:
                if obj != duplicate:
                    obj.select_set(False)
            for mod in list(duplicate.modifiers):
                if mod.name.startswith("NoMistake_Decimate"):
                    bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.context.view_layer.update()
            after_count = _evaluated_triangles(duplicate, depsgraph)
        results.append({
            "source": source.name, "optimized_copy": duplicate.name,
            "triangles_before": base_count, "triangles_after": after_count,
            "reduction_percent": round((1.0 - after_count / max(base_count, 1)) * 100.0, 2),
            "ratio": round(chosen_ratio, 6),
            "modifier_applied_on_copy": bool(apply_copy),
            "status": "ok",
        })
    return results


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ratio, target, names, collection, save_as, output = 0.5, None, None, None, None, None
    apply_copy = False
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--ratio" and i + 1 < len(argv):
            ratio = float(argv[i + 1]); i += 2
        elif arg == "--target-tris" and i + 1 < len(argv):
            target = int(argv[i + 1]); i += 2
        elif arg == "--objects" and i + 1 < len(argv):
            names = [x for x in argv[i + 1].split(",") if x]; i += 2
        elif arg == "--collection" and i + 1 < len(argv):
            collection = argv[i + 1]; i += 2
        elif arg == "--save-as" and i + 1 < len(argv):
            save_as = argv[i + 1]; i += 2
        elif arg == "--json" and i + 1 < len(argv):
            output = argv[i + 1]; i += 2
        elif arg == "--apply-copy":
            apply_copy = True; i += 1
        else:
            raise SystemExit("Unknown argument: " + arg)
    if target is not None and "--ratio" in argv:
        raise SystemExit("Use either --ratio or --target-tris, not both.")
    if names:
        objects = [bpy.data.objects[n] for n in names if n in bpy.data.objects]
    elif collection:
        coll = bpy.data.collections.get(collection)
        if coll is None:
            raise SystemExit("Collection not found: " + collection)
        objects = [o for o in coll.all_objects if o.type == "MESH"]
    else:
        objects = [o for o in bpy.context.selected_objects if o.type == "MESH"]
        if not objects:
            objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    results = optimize_objects(objects, ratio=ratio, target_tris=target,
                               apply_copy=apply_copy)
    report = {"collection": COLLECTION_NAME, "results": results,
              "originals_modified": False}
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    print(rendered)
    if output:
        path = Path(output); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered + "\n", encoding="utf-8")
    if save_as:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(save_as).resolve()), copy=True)


if __name__ == "__main__":
    main()
