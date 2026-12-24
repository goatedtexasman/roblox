"""python pack.py: puts every model into models/All.glb and models/All.json, for a single upload.
The paint texture is left out: it needs see-through pixels, so import.js uploads it as pictures."""
import glob, json, math, os
import bpy
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
info = {}
for path in sorted(glob.glob(os.path.join(HERE, "models", "*.json"))):
    if os.path.basename(path) == "All.json": continue
    report = json.load(open(path))
    with bpy.data.libraries.load(os.path.join(HERE, "blend", report["id"] + ".blend")) as (a, b): b.objects = a.objects
    for m in report["meshes"]: info[m["name"]] = {**m, "item": report["id"]}
    for o in b.objects:
        bpy.context.scene.collection.objects.link(o)
        o.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
        if o.name.endswith("_paint"): o.data.materials[0] = None
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "models", "All.glb"), export_format="GLB", use_selection=True,
                          export_yup=True, export_vertex_color="NONE")
names = {o.name for o in bpy.context.scene.objects}
assert names == set(info), names ^ set(info)
json.dump(info, open(os.path.join(HERE, "models", "All.json"), "w"), indent=1)
print(sorted(names))
