"""NoMistake low-poly audit/optimizer regression tests (headless Blender)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import bpy
import lowpoly_audit
import lowpoly_optimize

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0, 0, 0))
source = bpy.context.object
source.name = "NM_Test_Source"
before = lowpoly_audit.audit_object(source, bpy.context.evaluated_depsgraph_get())
assert before["base"]["triangles"] > 100
assert before["base"]["connected_components"] == 1
original_mesh = source.data
original_modifiers = len(source.modifiers)
result = lowpoly_optimize.optimize_objects([source], ratio=0.35)
copy = bpy.data.objects[result[0]["optimized_copy"]]
after = lowpoly_audit.audit_object(copy, bpy.context.evaluated_depsgraph_get())
assert result[0]["triangles_after"] < result[0]["triangles_before"]
assert source.data == original_mesh
assert len(source.modifiers) == original_modifiers
assert copy.get("nomistake_original_preserved") is True
assert copy.data != source.data
print("PASS low-poly audit reports triangles and connected components")
print("PASS optimizer creates a separate reduced copy")
print("PASS source mesh and modifier stack remain unchanged")
print("RESULT lowpoly")
