"""All pieces together:  blender -b --factory-startup -P assemble.py     (run it after build.py)
Writes models/AllMap.glb (one upload), models/AllMap.json (what import.js needs) and
src/server/World/PieceHulls.luau (the hidden shapes). Complains about pieces the map uses but nobody made."""
import glob, json, math, os, re, sys
import bpy
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import kit

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
kit.material("body"); turn = Matrix.Rotation(math.pi, 4, "Z")
info, hulls, total = {}, [], 0
f3 = lambda v: ", ".join(f"{x:g}" for x in v)
for path in sorted(glob.glob(os.path.join(HERE, "models", "*.json"))):
    if path.endswith("AllMap.json"): continue
    piece = json.load(open(path)); id = piece["id"]; total += piece["triangles"]
    if piece["problems"]: print("PROBLEM", id, piece["problems"])
    with bpy.data.libraries.load(os.path.join(HERE, "blend", id + ".blend")) as (src, dst): dst.objects = list(src.objects)
    objs = {o.name: o for o in dst.objects if o and o.type == "MESH"}
    for m in piece["meshes"]:
        o = objs[m["name"]]; bpy.context.scene.collection.objects.link(o)
        o.data.materials.clear()
        o.data.materials.append(kit.material("body") if m["kind"] == "body" else kit.material(m["kind"], m["name"][len(id) + len(m["kind"]) + 2:]))
        o.data.transform(turn)
        info[m["name"]] = {"item": id, **{k: m[k] for k in ("kind", "color", "offset", "size")}}
    if piece["hulls"]:
        rows = [f'\t\t{{ Kind = "{h["kind"]}", Size = V({f3(h["size"])}), At = V({f3(h["at"])}), Turn = {h["turn"]:g}, Color = H("{h["color"]}"){", Ghost = true" if h["ghost"] else ""} }},' for h in piece["hulls"]]
        hulls.append(f"\t{id} = {{\n" + "\n".join(rows) + "\n\t},")
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "models/AllMap.glb"), export_format="GLB", export_yup=True)
json.dump(info, open(os.path.join(HERE, "models/AllMap.json"), "w"), indent=1)
WORLD = os.path.join(HERE, "../../src/server/World")
with open(os.path.join(WORLD, "PieceHulls.luau"), "w", encoding="utf8", newline="\n") as f:
    f.write("-- The solid shapes hidden inside the Blender pieces. Made by assets/map/assemble.py from the hull()\n"
            "-- lines in assets/map/pieces, so change them there.\nlocal V, H = Vector3.new, Color3.fromHex\n\nreturn {\n" + "\n".join(hulls) + "\n}\n")
have = {v["item"] for v in info.values()}
used = set()
for p in glob.glob(os.path.join(WORLD, "*Builder.luau")): used |= set(re.findall(r'"([A-Z][A-Za-z]+)"', open(p, encoding="utf8").read()))
themes = ["Site", "Candy", "Jungle", "Ice", "Disco", "Volcano", "Space"]
need = {t + k for t in themes for k in ("Slab", "DecorA", "DecorB")} | {t + k for t in themes[:-1] for k in ("Core", "Column", "Truss")}
print("MISSING", sorted(need - have) or "none"); print("NOT USED BY NAME", sorted(have - used - need) or "none")
print("ASSEMBLED", len(have), "pieces", len(info), "meshes", total, "triangles")
