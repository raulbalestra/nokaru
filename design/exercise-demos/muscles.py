"""
Muscle regions on the MakeHuman base mesh, worked out from code in the rest pose.

The mesh has bone weights but no muscle groups, so each muscle is: the vertices a bone (or bones)
owns, on one side of that bone (front, back, inside, outside), within a stretch of its length. The
result is a soft 0..1 weight per vertex, smoothed over the mesh so the edges fade.

The names match the app's muscle groups where they overlap (sessionMuscles.ts).

  masks = muscle_masks(human, rig)          # {"quads": np.array([...]), ...}, both sides
  paint(human, primary=["quads", "glutes"], secondary=["hamstrings"])
"""
import numpy as np
from mathutils import Vector

# Each muscle: the bones that gate it, a segment along the body (bone head → bone head), the side
# it faces, how far round it wraps (cos threshold), and where along the segment it sits (t range).
# "fwd" is the way the figure faces, "out" away from the midline, "in" toward it, "up" along +Z.
MUSCLES = {
    # Legs
    "quads":      dict(gate=("upperleg01", "upperleg02"), seg=("upperleg01", "lowerleg01"), face="fwd", cos=-0.15, t=(0.10, 0.97)),
    "hamstrings": dict(gate=("upperleg01", "upperleg02"), seg=("upperleg01", "lowerleg01"), face="back", cos=0.05, t=(0.18, 0.92)),
    "adductors":  dict(gate=("upperleg01", "upperleg02"), seg=("upperleg01", "lowerleg01"), face="in", cos=0.45, t=(0.02, 0.62)),
    "calves":     dict(gate=("lowerleg01", "lowerleg02"), seg=("lowerleg01", "foot"), face="back", cos=-0.10, t=(0.04, 0.70)),
    "shins":      dict(gate=("lowerleg01", "lowerleg02"), seg=("lowerleg01", "foot"), face="fwd", cos=0.35, t=(0.08, 0.80)),
    # Hips and trunk (z bands are fractions between the hip joint and the shoulder joint)
    "glutes":     dict(zone=(-0.28, 0.16), face="back", cos=0.10, x=(0.0, 0.17)),
    "lower_back": dict(zone=(0.12, 0.42), face="back", cos=0.40, x=(0.0, 0.075)),
    "abs":        dict(zone=(0.10, 0.62), face="fwd", cos=0.55, x=(0.0, 0.085)),
    "obliques":   dict(zone=(0.12, 0.58), face="fwd", cos=-0.35, x=(0.075, 0.20)),
    "chest":      dict(zone=(0.66, 0.95), face="fwd", cos=0.30, x=(0.0, 0.19)),
    "lats":       dict(zone=(0.40, 0.88), face="back", cos=-0.30, x=(0.07, 0.22)),
    "upper_back": dict(zone=(0.78, 1.08), face="back", cos=0.25, x=(0.0, 0.17)),
    # Arms (A-pose: the arm hangs out and down, roughly in the frontal plane)
    "front_shoulders": dict(ball="upperarm01", r=0.115, face="fwd", cos=0.15),
    "side_shoulders":  dict(ball="upperarm01", r=0.115, face="out", cos=0.30),
    "rear_shoulders":  dict(ball="upperarm01", r=0.115, face="back", cos=0.15),
    "biceps":     dict(gate=("upperarm01", "upperarm02"), seg=("upperarm01", "lowerarm01"), face="fwd", cos=0.0, t=(0.30, 0.92)),
    "triceps":    dict(gate=("upperarm01", "upperarm02"), seg=("upperarm01", "lowerarm01"), face="back", cos=0.0, t=(0.25, 0.92)),
    "forearms":   dict(gate=("lowerarm01", "lowerarm02"), seg=("lowerarm01", "wrist"), face="any", cos=-1, t=(0.04, 0.62)),
}

# Pretty names, for captions and the catalogue
LABELS_PT = {
    "quads": "Quadríceps", "hamstrings": "Posteriores da coxa", "adductors": "Adutores",
    "calves": "Panturrilhas", "shins": "Tibial", "glutes": "Glúteos", "lower_back": "Lombar",
    "abs": "Abdômen", "obliques": "Oblíquos", "chest": "Peitoral", "lats": "Dorsais",
    "upper_back": "Trapézio e romboides", "front_shoulders": "Deltoide anterior",
    "side_shoulders": "Deltoide lateral", "rear_shoulders": "Deltoide posterior",
    "biceps": "Bíceps", "triceps": "Tríceps", "forearms": "Antebraços",
}


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / max(e1 - e0, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


def muscle_masks(human, rig, smooth_passes=4):
    """Soft weights per muscle, computed in the rest pose (call before posing or reclining)."""
    mw = human.matrix_world
    P = np.array([tuple(mw @ v.co) for v in human.data.vertices])
    n = len(P)
    idx = {g.index: g.name for g in human.vertex_groups}
    W = {}
    for v in human.data.vertices:
        for g in v.groups:
            name = idx[g.group]
            if name not in W:
                W[name] = np.zeros(n)
            W[name][v.index] = g.weight

    def wsum(names):
        out = np.zeros(n)
        for nm in names:
            out += W.get(nm, 0)
        return np.clip(out, 0, 1)

    def joint(bone):
        b = rig.data.bones[bone]
        return np.array(tuple(rig.matrix_world @ b.head_local))

    toe = np.array(tuple(rig.matrix_world @ rig.data.bones["foot.L"].tail_local))
    fwd = np.array([0, 1 if toe[1] > joint("foot.L")[1] else -1, 0], float)
    hip_z = joint("upperleg01.L")[2]
    sh_z = joint("upperarm01.L")[2]

    def face_dir(face, side_x):
        out = np.array([side_x, 0, 0], float)
        return {"fwd": fwd, "back": -fwd, "out": out, "in": -out, "any": None}[face]

    masks = {}
    for name, m in MUSCLES.items():
        total = np.zeros(n)
        for side, sx in (("L", 1), ("R", -1)):
            side_sel = (P[:, 0] * sx) > 0.005
            fd = face_dir(m["face"], sx)
            if "seg" in m:
                a, b = joint(f"{m['seg'][0]}.{side}"), joint(f"{m['seg'][1]}.{side}")
                ax = b - a
                L = np.linalg.norm(ax)
                ax /= L
                t = np.clip((P - a) @ ax / L, -1, 2)
                radial = (P - a) - np.outer(t * L, ax)
                rn = radial / (np.linalg.norm(radial, axis=1)[:, None] + 1e-9)
                along = _smoothstep(m["t"][0] - 0.06, m["t"][0] + 0.06, t) * (1 - _smoothstep(m["t"][1] - 0.06, m["t"][1] + 0.06, t))
                round_ = np.ones(n) if fd is None else _smoothstep(m["cos"], m["cos"] + 0.3, rn @ fd)
                gate = _smoothstep(0.25, 0.6, wsum([f"{g}.{side}" for g in m["gate"]]))
                total = np.maximum(total, gate * along * round_ * side_sel)
            elif "zone" in m:
                z0 = hip_z + m["zone"][0] * (sh_z - hip_z)
                z1 = hip_z + m["zone"][1] * (sh_z - hip_z)
                zw = _smoothstep(z0 - 0.03, z0 + 0.03, P[:, 2]) * (1 - _smoothstep(z1 - 0.03, z1 + 0.03, P[:, 2]))
                c = np.array([0, joint("spine03")[1], 0])
                hor = P - c
                hor[:, 2] = 0
                hor[:, 0] *= 0.6  # the trunk is wider than deep: favour front/back
                hn = hor / (np.linalg.norm(hor, axis=1)[:, None] + 1e-9)
                round_ = _smoothstep(m["cos"], m["cos"] + 0.3, hn @ fd)
                ax_ = np.abs(P[:, 0])
                xw = _smoothstep(m["x"][0] - 0.02, m["x"][0] + 0.005, ax_ + 0.02) * (1 - _smoothstep(m["x"][1] - 0.02, m["x"][1] + 0.02, ax_))
                trunk = 1 - _smoothstep(0.3, 0.6, wsum([f"{g}.{side}" for g in ("upperarm01", "upperarm02", "lowerarm01", "upperleg02", "lowerleg01")]))
                total = np.maximum(total, zw * round_ * xw * trunk * side_sel)
            elif "ball" in m:
                c = joint(f"{m['ball']}.{side}")
                d = np.linalg.norm(P - c, axis=1)
                near = 1 - _smoothstep(m["r"] * 0.7, m["r"], d)
                rn = (P - c) / (d[:, None] + 1e-9)
                if m["face"] == "out":
                    up_out = np.array([sx, 0, 0.8]) / np.linalg.norm([1, 0, 0.8])
                    round_ = _smoothstep(m["cos"], m["cos"] + 0.3, rn @ up_out)
                else:
                    round_ = _smoothstep(m["cos"], m["cos"] + 0.3, rn @ fd)
                arm = _smoothstep(0.15, 0.5, wsum([f"{g}.{side}" for g in ("shoulder01", "upperarm01", "clavicle")]))
                total = np.maximum(total, near * round_ * arm * side_sel)
        masks[name] = total

    # Smooth over the mesh's edges so each region fades in rather than stepping
    E = np.array([tuple(e.vertices) for e in human.data.edges])
    deg = np.bincount(E.ravel(), minlength=n).astype(float) + 1
    for name in masks:
        x = masks[name]
        for _ in range(smooth_passes):
            acc = x.copy()
            np.add.at(acc, E[:, 0], x[E[:, 1]])
            np.add.at(acc, E[:, 1], x[E[:, 0]])
            x = acc / deg
        masks[name] = np.clip(x * 1.15, 0, 1)
    return masks


def paint(human, masks, primary, secondary=()):
    """Write nk_primary / nk_secondary attributes and an nk_primary vertex group (for the pump)."""
    n = len(human.data.vertices)
    prim = np.zeros(n)
    for m in primary:
        prim = np.maximum(prim, masks[m])
    sec = np.zeros(n)
    for m in secondary:
        sec = np.maximum(sec, masks[m])
    sec = np.clip(sec - prim, 0, 1)
    for name, arr in (("nk_primary", prim), ("nk_secondary", sec)):
        if name in human.data.attributes:
            human.data.attributes.remove(human.data.attributes[name])
        a = human.data.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", arr.astype(np.float32))
    vg = human.vertex_groups.get("nk_primary") or human.vertex_groups.new(name="nk_primary")
    for i in np.nonzero(prim > 0.01)[0]:
        vg.add([int(i)], float(prim[i]), "REPLACE")
    return prim, sec
