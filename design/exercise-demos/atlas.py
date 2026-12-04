"""
Muscle atlas: the figure standing, front and back, each muscle region in its own colour.
A check that muscles.py puts every region in the right place.

  blender -b --python atlas.py -- OUT_DIR
"""
import colorsys
import math
import sys
from pathlib import Path

import addon_utils
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService  # noqa: E402
from muscles import MUSCLES, muscle_masks  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/atlas")
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
MANNEQUIN = {"gender": 0.5, "age": 0.5, "muscle": 0.6, "weight": 0.45, "proportions": 0.6, "height": 0.5,
             "cupsize": 0.0, "firmness": 0.5, "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
human = HumanService.create_human(macro_detail_dict=MANNEQUIN)
rig = HumanService.add_builtin_rig(human, "default_no_toes")
bpy.context.view_layer.update()
masks = muscle_masks(human, rig)

# Vertex colour: the strongest muscle's hue, over a grey base
names = list(MUSCLES)
cols = human.data.color_attributes.new("atlas", "FLOAT_COLOR", "POINT")
base = (0.78, 0.80, 0.79)
for i in range(len(human.data.vertices)):
    best, bw = None, 0.0
    for k, nm in enumerate(names):
        w = masks[nm][i]
        if w > bw:
            best, bw = k, w
    if best is None:
        c = base
    else:
        h = (best * 0.618) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.75, 0.95)
        c = tuple(base[j] * (1 - bw) + (r, g, b)[j] * bw for j in range(3))
    cols.data[i].color = (*c, 1)

m = bpy.data.materials.new("atlas")
m.use_nodes = True
nt = m.node_tree
attr = nt.nodes.new("ShaderNodeAttribute")
attr.attribute_name = "atlas"
nt.links.new(attr.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
human.data.materials.clear()
human.data.materials.append(m)
for o in bpy.data.objects:
    if o.type == "MESH" and o is not human:
        o.hide_render = True

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.016, 0.015, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.95
scene.camera = cam
for name, loc in (("K", (2, -3, 3)), ("K2", (-2, 3, 3)), ("F", (0, -4, 1)), ("B", (0, 4, 1))):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = 2.2
    o = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(o)
    o.rotation_euler = Vector(loc).to_track_quat("Z", "Y").to_euler()

engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 700, 1300
scene.view_settings.view_transform = "Standard"
toe = rig.matrix_world @ rig.data.bones["foot.L"].tail_local
s = 1 if toe.y > 0 else -1
for label, sign in (("front", s), ("back", -s)):
    cam.location = (0, sign * 6, 0.85)
    cam.rotation_euler = (math.radians(90), 0, math.radians(180 if sign > 0 else 0))
    scene.render.filepath = str(OUT / f"atlas_{label}.png")
    bpy.ops.render.render(write_still=True)
print("LEGEND", [(n, round((k * 0.618) % 1.0, 3)) for k, n in enumerate(names)])
print("DONE")
