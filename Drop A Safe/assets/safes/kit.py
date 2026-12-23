"""The loot kit (../loot/kit.py) set up for safes. Same shapes, colours and renders, but:
the size is NOT adjusted. You model at real size, 1 unit = 1 stud, around the origin, which is
the middle of the game's invisible 5 x 5 x 5 collision box. The front (door) faces -Y."""
import importlib.util, os
from mathutils import Matrix
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("loot_kit", os.path.join(HERE, "..", "loot", "kit.py"))
loot = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(loot)

FEET = 2.8                                      # lowest point, studs under the origin
LOW, HIGH = (-3.2, -3.5, -FEET), (3.2, 3.2, 3.6)   # nothing outside this box


class Safe(loot.Item):
    OUT, BOTTOM, MAX_TRIANGLES, VIEW = HERE, FEET, 3000, 13.5

    def __init__(self, id):
        super().__init__(id)

    def _bake(self):
        dg = bpy.context.evaluated_depsgraph_get(); baked = []
        for o in self.pieces:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            me.transform(o.matrix_basis)
            if o.matrix_basis.determinant() < 0: me.flip_normals()
            baked.append((o, me))
        pts = np.array([v.co for _, me in baked for v in me.vertices])
        lo, hi = pts.min(0), pts.max(0)
        print("BOUNDS", lo.round(2), hi.round(2))
        for k, axis in enumerate("xyz"):
            if lo[k] < LOW[k] - 0.01 or hi[k] > HIGH[k] + 0.01:
                raise ValueError(f"{self.id} is outside the allowed box on {axis}: {lo[k]:.2f} to {hi[k]:.2f}, allowed {LOW[k]} to {HIGH[k]}")
        if abs(lo[2] + FEET) > 0.02: raise ValueError(f"the lowest point must be z = -{FEET}, it is {lo[2]:.2f}")
        for _, me in baked: me.transform(Matrix.Translation((0, 0, -(lo[2] + hi[2]) / 2)))   # finish() puts it back
        return baked, hi - lo
