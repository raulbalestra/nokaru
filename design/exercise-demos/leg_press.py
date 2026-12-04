"""
Leg press demo: a MakeHuman (MPFB, CC0) figure on a simple 45° leg press, animated by IK.

  blender -b --python leg_press.py -- --stills OUT_DIR     # two check frames (top, bottom)
  blender -b --python leg_press.py -- --video OUT_DIR      # the PNG frames of the 4 s loop

Everything is built from code: no downloaded models, no AI. Colours follow the app's dark theme.
"""
import math
import sys
from pathlib import Path

import addon_utils
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService  # noqa: E402
from muscles import muscle_masks, paint  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = ARGS[0] if ARGS else "--stills"
OUT = Path(ARGS[1] if len(ARGS) > 1 else "/tmp/leg_press").expanduser()

# --- Look -----------------------------------------------------------------------------------
BG = "#131917"       # surface (dark theme): the card the clip sits on
FLOOR = "#1B2320"    # surface2
ACCENT = "#4CE0BE"   # accent
FIGURE = "#B9C0BC"   # light clay mannequin
METAL = "#3A4542"
PRIMARY = "#F0392B"    # the muscles doing the work: strong, glows with effort
SECONDARY = "#F2A08A"  # helpers: light
PRIMARY_MUSCLES = ["quads", "glutes"]
SECONDARY_MUSCLES = ["hamstrings", "adductors"]
KNEE_POLE = float(__import__("os").environ.get("KNEE_POLE", "-90"))
PUMP = 0.010           # metres the working muscle swells at peak effort
# Effort through the loop (frame, 0..1): loaded on the way down, peak mid-push
EFFORT = [(1, 0.25), (8, 0.30), (56, 0.75), (61, 0.85), (73, 1.0), (85, 0.55), (97, 0.25)]

# --- Pose geometry --------------------------------------------------------------------------
RECLINE = math.radians(50)     # torso back from vertical
PUSH_UP = math.radians(35)     # sled travel above horizontal
TOP_REACH = 0.95               # ankle distance at the top, as a share of leg length (soft knees)
BOTTOM_KNEE = math.radians(95) # knee angle at the bottom
FPS, LOOP = 24, 96             # a 4 s loop


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


def material(name, color, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = hex_rgba(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return m


def box(name, center, size, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bev = o.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments = 0.012, 3
    o.data.materials.append(mat)
    return o


def cylinder(name, a, b, r, mat):
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.data.materials.append(mat)
    return o


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    if parent:
        attach(e, parent)
    return e


def attach(child, parent):
    """Parent without moving: the parent's matrix must be current first."""
    bpy.context.view_layer.update()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


# --- Scene ----------------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

MANNEQUIN = {"gender": 0.5, "age": 0.5, "muscle": 0.6, "weight": 0.45, "proportions": 0.6, "height": 0.5,
             "cupsize": 0.0, "firmness": 0.5, "race": {"asian": 0.33, "caucasian": 0.33, "african": 0.33}}
human = HumanService.create_human(macro_detail_dict=MANNEQUIN)
rig = HumanService.add_builtin_rig(human, "default_no_toes")
bpy.context.view_layer.update()
masks, fibre = muscle_masks(human, rig)   # in the rest pose, before anything moves
paint(human, masks, fibre, PRIMARY_MUSCLES, SECONDARY_MUSCLES)


def wpos(bone, tail=False):
    b = rig.data.bones[bone]
    return rig.matrix_world @ (b.tail_local if tail else b.head_local)


hip = {s: wpos(f"upperleg01.{s}") for s in "LR"}
knee = {s: wpos(f"lowerleg01.{s}") for s in "LR"}
ankle = {s: wpos(f"foot.{s}") for s in "LR"}
toe = {s: wpos(f"foot.{s}", tail=True) for s in "LR"}
L1 = (knee["L"] - hip["L"]).length
L2 = (ankle["L"] - knee["L"]).length
FOOT = (toe["L"] - ankle["L"]).length
s = 1 if toe["L"].y > ankle["L"].y else -1          # which way the figure faces along Y
fwd = Vector((0, s, 0))
hc = (hip["L"] + hip["R"]) / 2

# Recline the whole figure about the hip centre; IK then places the legs and arms
pivot = empty("Pivot", hc)
attach(rig, pivot)
pivot.rotation_euler.x = s * RECLINE
bpy.context.view_layer.update()

t = Vector((0, -s * math.sin(RECLINE), math.cos(RECLINE)))   # up the torso
b = Vector((0, -s * math.cos(RECLINE), -math.sin(RECLINE)))  # behind the back
d = Vector((0, s * math.cos(PUSH_UP), math.sin(PUSH_UP)))    # sled travel (away from the hips)
u = Vector((0, -s * math.sin(PUSH_UP), math.cos(PUSH_UP)))   # up the plate (toes point this way)

reach_top = TOP_REACH * (L1 + L2)
reach_bottom = math.sqrt(L1 ** 2 + L2 ** 2 - 2 * L1 * L2 * math.cos(BOTTOM_KNEE))

# --- Materials ------------------------------------------------------------------------------
m_metal = material("metal", METAL, rough=0.35, metal=0.6)
m_pad = material("pad", "#262E2B", rough=0.8)
m_accent = material("accent", ACCENT, rough=0.4)
m_floor = material("floor", BG, rough=0.9)  # same as the background: no horizon line

def figure_material():
    """Clay figure; nk_secondary tints light, nk_primary tints strong and glows with effort."""
    m = material("figure", FIGURE, rough=0.55)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    a_p = nt.nodes.new("ShaderNodeAttribute"); a_p.attribute_name = "nk_primary"
    a_s = nt.nodes.new("ShaderNodeAttribute"); a_s.attribute_name = "nk_secondary"
    effort = nt.nodes.new("ShaderNodeValue"); effort.name = "Effort"

    def mix(fac, a, b):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        nt.links.new(fac, n.inputs["Factor"])
        ia = [i for i in n.inputs if i.identifier == "A_Color"][0]
        ib = [i for i in n.inputs if i.identifier == "B_Color"][0]
        for sock, v in ((ia, a), (ib, b)):
            if isinstance(v, tuple):
                sock.default_value = v
            else:
                nt.links.new(v, sock)
        return [o for o in n.outputs if o.identifier == "Result_Color"][0]

    def math_(op, *args):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for sock, v in zip(n.inputs, args):
            if isinstance(v, float):
                sock.default_value = v
            else:
                nt.links.new(v, sock)
        return n.outputs[0]

    base = mix(a_s.outputs["Fac"], hex_rgba(FIGURE), hex_rgba(SECONDARY))
    strength = math_("MULTIPLY_ADD", effort.outputs[0], 0.35, 0.65)      # 0.65 .. 1.0
    col = mix(math_("MULTIPLY", a_p.outputs["Fac"], strength), base, hex_rgba(PRIMARY))
    # Detail: grooves between muscle heads, fibre stripes, both also as relief
    a_b = nt.nodes.new("ShaderNodeAttribute"); a_b.attribute_name = "nk_border"
    a_f = nt.nodes.new("ShaderNodeAttribute"); a_f.attribute_name = "nk_fiber"
    a_m = nt.nodes.new("ShaderNodeAttribute"); a_m.attribute_name = "nk_musc"
    stripe = math_("MULTIPLY_ADD", math_("SINE", a_f.outputs["Fac"]), 0.5, 0.5)          # 0..1
    fib_amt = math_("MULTIPLY_ADD", a_p.outputs["Fac"], 0.22, math_("MULTIPLY", a_m.outputs["Fac"], 0.07))
    shade = math_("SUBTRACT", 1.0, math_("ADD", math_("MULTIPLY", stripe, fib_amt),
                                          math_("MULTIPLY", a_b.outputs["Fac"], 0.45)))
    darken = nt.nodes.new("ShaderNodeMix"); darken.data_type = "RGBA"; darken.blend_type = "MULTIPLY"
    darken.inputs["Factor"].default_value = 1.0
    nt.links.new(col, [i for i in darken.inputs if i.identifier == "A_Color"][0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    for k in range(3):
        nt.links.new(shade, comb.inputs[k])
    nt.links.new(comb.outputs[0], [i for i in darken.inputs if i.identifier == "B_Color"][0])
    nt.links.new([o for o in darken.outputs if o.identifier == "Result_Color"][0], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.004
    height = math_("SUBTRACT", math_("MULTIPLY", stripe, math_("MULTIPLY", a_m.outputs["Fac"], 0.25)),
                   a_b.outputs["Fac"])
    nt.links.new(height, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Emission Color"].default_value = hex_rgba(PRIMARY)
    nt.links.new(math_("MULTIPLY", math_("MULTIPLY", a_p.outputs["Fac"], effort.outputs[0]), 1.6),
                 bsdf.inputs["Emission Strength"])
    return m, effort


m_fig, effort_node = figure_material()
human.data.materials.clear()
human.data.materials.append(m_fig)
pump = human.modifiers.new("Pump", "DISPLACE")   # after the armature: swells along posed normals
pump.vertex_group = "nk_primary"
pump.mid_level = 0.0
pump.strength = 0.0
smooth = human.modifiers.new("Smooth", "SUBSURF")  # last: rounds the shape and the attribute edges
smooth.levels, smooth.render_levels = 1, 1
for o in bpy.data.objects:
    if o.type == "MESH" and o is not human and o.parent in (human, rig):
        o.hide_render = True  # helper meshes, eyes etc.

# --- The machine ----------------------------------------------------------------------------
def rot_x(a):
    """A direction in the side (YZ) plane: (0,0,1) turned about X by a."""
    return Vector((0, -math.sin(a), math.cos(a)))


def pad(name, center, size, normal, along, mat):
    """A box whose local Y is `normal` (its face) and local Z is `along` (its length)."""
    o = box(name, Vector((0, 0, 0)), size, mat)
    m = Matrix((Vector((1, 0, 0)), normal.normalized(), along.normalized())).transposed().to_4x4()
    m.translation = center
    o.matrix_world = m
    return o


# Sled: an empty moving along d from the hips; the plate and the foot targets ride on it
sled = empty("Sled", hc + d * reach_top)
plate_center = sled.location + d * 0.085 + u * (FOOT * 0.40)
attach(pad("Plate", plate_center, (0.60, 0.035, 0.50), d, u, m_metal), sled)
attach(pad("Carriage", plate_center + d * 0.09 - u * 0.05, (0.50, 0.14, 0.34), d, u, m_metal), sled)
for x in (-0.32, 0.32):  # weight plates on the sled's horns
    horn = plate_center + d * 0.10 - u * 0.12 + Vector((x, 0, 0))
    attach(cylinder(f"Horn{x}", horn, horn + Vector((math.copysign(0.10, x), 0, 0)), 0.02, m_metal), sled)
    attach(cylinder(f"Weight{x}", horn + Vector((math.copysign(0.02, x), 0, 0)),
                    horn + Vector((math.copysign(0.07, x), 0, 0)), 0.15, m_accent), sled)

# Seat and backrest: about 105° apart, the seat's front raised like a real 45° leg press
seat_along = rot_x(s * (math.degrees(RECLINE) - 105) * math.pi / 180)
seat_n = rot_x(s * (math.degrees(RECLINE) - 15) * math.pi / 180)
if seat_n.dot(t) < 0:
    seat_n = -seat_n
seat_top = hc - seat_n * 0.11
pad("Seat", seat_top - seat_n * 0.045 + seat_along * 0.04, (0.46, 0.09, 0.40), seat_n, seat_along, m_pad)
back_c = hc + t * 0.42 + b * 0.125
pad("Back", back_c, (0.46, 0.09, 0.78), -b, t, m_pad)

floor_z = min(seat_top.z - 0.45, ankle["L"].z)
rail_lo = Vector((0, hc.y + s * 0.10, floor_z + 0.05))
rail_hi = hc + d * (reach_top + 0.45) - u * 0.30
for x in (-0.2, 0.2):
    cylinder(f"Rail{x}", rail_lo + Vector((x, 0, 0)), rail_hi + Vector((x, 0, 0)), 0.035, m_metal)
    cylinder(f"Leg{x}", rail_hi + Vector((x, 0, 0)), Vector((x, rail_hi.y, floor_z)), 0.035, m_metal)
cylinder("SeatPost", seat_top - seat_n * 0.09, Vector((0, (back_c + b * 0.2).y, floor_z)), 0.04, m_metal)
cylinder("BackPost", back_c + b * 0.05, Vector((0, (back_c + b * 0.2).y, floor_z)), 0.04, m_metal)
for x in (-0.30, 0.30):  # handles beside the seat
    h0 = hc + Vector((x, 0, 0)) - seat_n * 0.05 - seat_along * 0.02
    cylinder(f"Handle{x}", h0, h0 + seat_along * 0.16, 0.018, m_accent)

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, floor_z))
bpy.context.object.data.materials.append(m_floor)

# --- IK ------------------------------------------------------------------------------------
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
pb = rig.pose.bones


def ik(bone, target, chain, pole=None, pole_angle=-90):
    c = pb[bone].constraints.new("IK")
    c.target = target
    c.chain_count = chain
    if pole:
        c.pole_target = pole
        c.pole_angle = math.radians(pole_angle)


for side, x in (("L", 1), ("R", -1)):
    spread = Vector((x * 0.04, 0, 0))
    a = empty(f"Ankle.{side}", hip[side] + spread + d * reach_top, sled)
    tt = empty(f"Toe.{side}", a.location + u * FOOT + d * 0.02, sled)
    kp = empty(f"KneePole.{side}", hip[side] + spread * 3 + d * 0.5 + u * 0.9)
    ik(f"lowerleg02.{side}", a, 4, kp, pole_angle=KNEE_POLE)
    ik(f"foot.{side}", tt, 1)
    w = empty(f"Hand.{side}", hc + Vector((x * 0.30, 0, 0)) - seat_n * 0.05 + seat_along * 0.06)
    ep = empty(f"ElbowPole.{side}", hc + Vector((x * 0.7, 0, 0)) + b * 0.4 + t * 0.2)
    ik(f"lowerarm02.{side}", w, 4, ep)

# Head: chin a little down so the figure looks along the legs, not at the ceiling
for n in ("neck01", "neck02"):
    pb[n].rotation_mode = "XYZ"
    pb[n].rotation_euler.x = math.radians(14)
bpy.ops.object.mode_set(mode="OBJECT")

# --- Animation: top → lower 2 s → pause → push 1 s → pause ----------------------------------
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, LOOP
keys = [(1, reach_top), (8, reach_top), (56, reach_bottom), (61, reach_bottom), (85, reach_top),
        (LOOP + 1, reach_top)]
for f, r in keys:
    sled.location = hc + d * r
    sled.keyframe_insert("location", frame=f)
for f, e in EFFORT:
    effort_node.outputs[0].default_value = e
    effort_node.outputs[0].keyframe_insert("default_value", frame=f)
    pump.strength = PUMP * e
    pump.keyframe_insert("strength", frame=f)
for fc in sled.animation_data.action.fcurves if hasattr(sled.animation_data.action, "fcurves") else []:
    for k in fc.keyframe_points:
        k.interpolation = "SINE"
        k.easing = "EASE_IN_OUT"

# --- Camera and light -----------------------------------------------------------------------
look = hc + d * 0.30 + t * 0.10
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = look + Vector((3.0, -s * 0.55, 0.65))
tr = cam.constraints.new("TRACK_TO")
tr.target = empty("Look", look)
tr.track_axis, tr.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
scene.camera = cam


def light(name, kind, loc, energy, size=1.0, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = energy, color
    if kind == "AREA":
        ld.size = size
    o = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(o)
    o.location = loc
    c = o.constraints.new("TRACK_TO")
    c.target = bpy.data.objects["Look"]
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"


light("Key", "AREA", look + Vector((2.5, -s * 2.0, 2.5)), 420, 2.5)
light("Fill", "AREA", look + Vector((3.0, s * 2.5, 0.8)), 160, 3.0)
light("Rim", "AREA", look + Vector((-2.5, s * 0.5, 2.2)), 600, 1.5, (0.75, 1.0, 0.92))

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = hex_rgba(BG)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

# --- Render settings ------------------------------------------------------------------------
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 1080, 608
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"  # keeps the muscle colour true under bright light
scene.view_settings.look = "None"
scene.view_settings.exposure = -0.6

OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "leg_press.blend"))
if MODE == "--stills":
    for f, label in ((1, "top"), (58, "bottom")):
        scene.frame_set(f)
        scene.render.filepath = str(OUT / f"still_{label}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.render.filepath = str(OUT / "frames" / "f_")
    bpy.ops.render.render(animation=True)
print("DONE", OUT)
