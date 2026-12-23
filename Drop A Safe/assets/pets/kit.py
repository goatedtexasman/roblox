"""The loot kit (../loot/kit.py) set up for pets. Same shapes, colours, renders and finish(), but
a pet's origin is on the ground between its feet, because it stands and hops beside its owner."""
import importlib.util, os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("loot_kit", os.path.join(HERE, "..", "loot", "kit.py"))
loot = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(loot)


class Pet(loot.Item):
    OUT, BOTTOM = HERE, 0

    def __init__(self, id, size=3):
        """size: longest side in studs after finish()."""
        super().__init__(id, size)
