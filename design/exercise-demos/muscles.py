"""
Muscles on the MakeHuman base mesh, worked out from code in the rest pose.

The mesh has bone weights but no muscles, so each muscle *head* (vastus lateralis, the upper pec,
one block of the six-pack…) is a soft region:
- on a limb: an arc round the bone (azimuth: 0° front, +90° outside, ±180° back, −90° inside), along
  part of its length, wider in the middle than at the ends (a belly, not a band);
- on the trunk: a shape in height and width over the front, side or back;
- at the shoulder: a cap round the joint.

Heads add up to the muscle groups exercises name (GROUPS: "quads" = three heads). Besides the
weights, paint() writes what the figure material draws for detail: the grooves between heads
(nk_border), a fibre direction (nk_fiber, a phase the shader turns into stripes) and nk_musc
(inside any muscle).
"""
import math

DEG = math.pi / 180

# --- Limb heads: (segment bones, gate bones, azimuth centre°, half-width°, t range, fibre stripes) -
THIGH = dict(seg=("upperleg01", "lowerleg01"), gate=("upperleg01", "upperleg02"))
SHANK = dict(seg=("lowerleg01", "foot"), gate=("lowerleg01", "lowerleg02"))
UPPERARM = dict(seg=("upperarm01", "lowerarm01"), gate=("upperarm01", "upperarm02"))
FOREARM = dict(seg=("lowerarm01", "wrist"), gate=("lowerarm01", "lowerarm02"))

LIMB_HEADS = {
    "rectus_femoris":   dict(**THIGH, az=0, hw=30, t=(0.06, 0.90)),
    "vastus_lateralis": dict(**THIGH, az=78, hw=46, t=(0.14, 0.95)),
    "vastus_medialis":  dict(**THIGH, az=-48, hw=34, t=(0.52, 0.98)),
    "adductors":        dict(**THIGH, az=-112, hw=40, t=(0.00, 0.62)),
    "biceps_femoris":   dict(**THIGH, az=148, hw=32, t=(0.20, 0.93)),
    "semitendinosus":   dict(**THIGH, az=-152, hw=34, t=(0.18, 0.90)),
    "gastroc_lateral":  dict(**SHANK, az=150, hw=34, t=(0.03, 0.55)),
    "gastroc_medial":   dict(**SHANK, az=-148, hw=38, t=(0.03, 0.60)),
    "soleus":           dict(**SHANK, az=180, hw=80, t=(0.45, 0.82)),
    "tibialis":         dict(**SHANK, az=32, hw=26, t=(0.08, 0.76)),
    "biceps":           dict(**UPPERARM, az=0, hw=48, t=(0.28, 0.92)),
    "triceps_long":     dict(**UPPERARM, az=-158, hw=30, t=(0.22, 0.88)),
    "triceps_lateral":  dict(**UPPERARM, az=140, hw=32, t=(0.18, 0.72)),
    "forearm_flexors":  dict(**FOREARM, az=-50, hw=70, t=(0.03, 0.64)),
    "forearm_extensors": dict(**FOREARM, az=130, hw=70, t=(0.03, 0.62)),
}

# --- Shoulder caps: (centre bone, radius, facing) -------------------------------------------
BALL_HEADS = {
    "delt_front": dict(ball="upperarm01", r=0.118, face="fwd", cos=0.20),
    "delt_side":  dict(ball="upperarm01", r=0.118, face="out", cos=0.35),
    "delt_rear":  dict(ball="upperarm01", r=0.118, face="back", cos=0.20),
}

TRUNK_HEADS = ["pec_upper", "pec_lower", "abs_upper", "abs_mid", "abs_lower", "obliques", "serratus",
               "lats", "erectors", "traps_upper", "traps_mid", "traps_lower", "glute_max", "glute_med"]

HEADS = list(LIMB_HEADS) + list(BALL_HEADS) + TRUNK_HEADS

GROUPS = {
    "quads": ["rectus_femoris", "vastus_lateralis", "vastus_medialis"],
    "hamstrings": ["biceps_femoris", "semitendinosus"],
    "adductors": ["adductors"],
    "calves": ["gastroc_lateral", "gastroc_medial", "soleus"],
    "shins": ["tibialis"],
    "glutes": ["glute_max", "glute_med"],
    "lower_back": ["erectors"],
    "abs": ["abs_upper", "abs_mid", "abs_lower"],
    "obliques": ["obliques", "serratus"],
    "chest": ["pec_upper", "pec_lower"],
    "lats": ["lats"],
    "upper_back": ["traps_upper", "traps_mid", "traps_lower"],
    "front_shoulders": ["delt_front"],
    "side_shoulders": ["delt_side"],
    "rear_shoulders": ["delt_rear"],
    "biceps": ["biceps"],
    "triceps": ["triceps_long", "triceps_lateral"],
    "forearms": ["forearm_flexors", "forearm_extensors"],
}
MUSCLES = GROUPS  # the catalogue checks its muscle ids against these names

LABELS_PT = {
    "quads": "Quadríceps", "hamstrings": "Posteriores da coxa", "adductors": "Adutores",
    "calves": "Panturrilhas", "shins": "Tibial", "glutes": "Glúteos", "lower_back": "Lombar",
    "abs": "Abdômen", "obliques": "Oblíquos", "chest": "Peitoral", "lats": "Dorsais",
    "upper_back": "Trapézio e romboides", "front_shoulders": "Deltoide anterior",
    "side_shoulders": "Deltoide lateral", "rear_shoulders": "Deltoide posterior",
    "biceps": "Bíceps", "triceps": "Tríceps", "forearms": "Antebraços",
}


def muscle_masks(human, rig, smooth_passes=2):
    """{head: weights} and {head: fibre phase}, both sides together, in the rest pose."""
    import numpy as np

    def ss(e0, e1, x):
        t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-6), 0, 1)
        return t * t * (3 - 2 * t)

    def band(v, lo, hi, soft):
        return ss(lo - soft, lo + soft, v) * (1 - ss(hi - soft, hi + soft, v))

    mw = human.matrix_world
    P = np.array([tuple(mw @ v.co) for v in human.data.vertices])
    n = len(P)
    idx = {g.index: g.name for g in human.vertex_groups}
    W = {}
    for v in human.data.vertices:
        for g in v.groups:
            name = idx[g.group]
            W.setdefault(name, np.zeros(n))[v.index] = g.weight

    def wsum(names):
        out = np.zeros(n)
        for nm in names:
            out += W.get(nm, 0)
        return np.clip(out, 0, 1)

    def joint(bone, tail=False):
        b = rig.data.bones[bone]
        return np.array(tuple(rig.matrix_world @ (b.tail_local if tail else b.head_local)))

    fwd = np.array([0, 1 if joint("foot.L", True)[1] > joint("foot.L")[1] else -1, 0], float)
    hip_z, sh_z = joint("upperleg01.L")[2], joint("upperarm01.L")[2]
    H = (P[:, 2] - hip_z) / (sh_z - hip_z)          # 0 at the hip joints, 1 at the shoulder joints
    X = np.abs(P[:, 0])
    c = np.array([0, joint("spine03")[1], 0])
    hor = P - c
    hor[:, 2] = 0
    hor[:, 0] *= 0.6                                  # the trunk is wider than deep
    hn = hor / (np.linalg.norm(hor, axis=1)[:, None] + 1e-9)
    F = hn @ fwd                                      # +1 front, −1 back
    not_limb = 1 - ss(0.3, 0.6, wsum([f"{g}.{s}" for g in ("upperarm01", "upperarm02", "lowerarm01",
                                                             "upperleg02", "lowerleg01") for s in "LR"]))

    masks, fibre = {}, {}
    for name, m in LIMB_HEADS.items():
        total, ph = np.zeros(n), np.zeros(n)
        for side, sx in (("L", 1), ("R", -1)):
            a, b = joint(f"{m['seg'][0]}.{side}"), joint(f"{m['seg'][1]}.{side}")
            ax = b - a
            L = np.linalg.norm(ax)
            ax /= L
            t = (P - a) @ ax / L
            rad = (P - a) - np.outer(t * L, ax)
            f = fwd - (fwd @ ax) * ax
            f /= np.linalg.norm(f)
            o = np.cross(ax, f)
            if o[0] * sx < 0:
                o = -o
            az = np.degrees(np.arctan2(rad @ o, rad @ f))
            d = (az - m["az"] + 180) % 360 - 180
            u = np.clip((t - m["t"][0]) / (m["t"][1] - m["t"][0]), 0, 1)
            hw = m["hw"] * (0.40 + 0.60 * np.sin(math.pi * u))       # a belly: widest mid-length
            arc = 1 - ss(hw * 0.70, hw, np.abs(d))
            along = band(t, m["t"][0], m["t"][1], 0.05)
            gate = ss(0.25, 0.6, wsum([f"{g}.{side}" for g in m["gate"]]))
            w = gate * along * arc * ((P[:, 0] * sx) > 0.005)
            better = w > total
            total = np.where(better, w, total)
            ph = np.where(better, np.radians(az) * 14, ph)           # stripes run along the bone
        masks[name], fibre[name] = total, ph

    for name, m in BALL_HEADS.items():
        total, ph = np.zeros(n), np.zeros(n)
        for side, sx in (("L", 1), ("R", -1)):
            c0 = joint(f"{m['ball']}.{side}")
            d = np.linalg.norm(P - c0, axis=1)
            rn = (P - c0) / (d[:, None] + 1e-9)
            face = {"fwd": fwd, "back": -fwd, "out": np.array([sx, 0, 0.8]) / np.linalg.norm([1, 0, 0.8])}[m["face"]]
            w = (1 - ss(m["r"] * 0.7, m["r"], d)) * ss(m["cos"], m["cos"] + 0.25, rn @ face)
            w *= ss(0.15, 0.5, wsum([f"{g}.{side}" for g in ("shoulder01", "upperarm01", "clavicle")]))
            w *= (P[:, 0] * sx) > 0.005
            better = w > total
            total = np.where(better, w, total)
            ph = np.where(better, np.arctan2(rn[:, 0] * sx, rn[:, 2]) * 10, ph)
        masks[name], fibre[name] = total, ph

    # Trunk: shapes in (X, H) on the front (F > 0) or back (F < 0)
    front, back = ss(0.15, 0.45, F), ss(0.15, 0.45, -F)
    pec_lo = 0.66 + 1.6 * np.maximum(0, X - 0.07)     # the pec's lower edge rises toward the armpit
    pec_hi = 1.02 - 0.5 * np.maximum(0, X - 0.12)
    pec_mid = (pec_lo + pec_hi) / 2 + 0.03
    xs = band(X, 0.012, 0.19, 0.012)
    armpit = np.array([0, 0, sh_z - 0.05])
    fan = np.arctan2(P[:, 2] - armpit[2], X - 0.17) * 12
    T = {
        "pec_upper": (front * xs * band(H, pec_mid, pec_hi, 0.02), fan),
        "pec_lower": (front * xs * band(H, pec_lo, pec_mid, 0.02), fan),
        "abs_upper": (ss(0.45, 0.7, F) * band(X, 0.009, 0.074, 0.006) * band(H, 0.51, 0.65, 0.012), X * 120),
        "abs_mid":   (ss(0.45, 0.7, F) * band(X, 0.009, 0.074, 0.006) * band(H, 0.38, 0.505, 0.012), X * 120),
        "abs_lower": (ss(0.45, 0.7, F) * band(X, 0.009, 0.074, 0.006) * band(H, 0.10, 0.375, 0.012), X * 120),
        "obliques":  (ss(-0.45, -0.15, F) * band(X, 0.078, 0.215, 0.012) * band(H, 0.08, 0.57, 0.03),
                      (X * 0.7 + P[:, 2] * 0.7) * 90),
        "serratus":  (ss(-0.3, 0.0, F) * band(X, 0.12, 0.205, 0.01) * band(H, 0.58, 0.72, 0.02),
                      P[:, 2] * 160),
        "lats":      (ss(-0.35, 0.05, -F) * ss(0.065, 0.085, X) * (1 - ss(0.0, 0.03, X - (0.10 + 0.13 * np.clip((H - 0.32) / 0.45, 0, 1))))
                      * band(H, 0.30, 0.86, 0.03), np.arctan2(P[:, 2] - armpit[2], X - 0.17) * 12),
        "erectors":  (ss(0.4, 0.7, -F) * band(X, 0.012, 0.062, 0.008) * band(H, 0.02, 0.60, 0.03), X * 140),
        "traps_upper": (ss(-0.4, 0.0, -F) * (1 - ss(-0.02, 0.01, X - (0.17 - 0.30 * np.clip(H - 0.93, 0, 1))))
                        * band(H, 0.93, 1.22, 0.025), np.arctan2(P[:, 2] - (sh_z + 0.15), X) * 10),
        "traps_mid": (ss(0.3, 0.55, -F) * band(X, 0.0, 0.14, 0.012) * band(H, 0.80, 0.93, 0.02), P[:, 2] * 150),
        "traps_lower": (ss(0.35, 0.6, -F) * (1 - ss(-0.01, 0.01, X - (0.015 + 0.055 * np.clip((H - 0.58) / 0.22, 0, 1))))
                        * band(H, 0.58, 0.80, 0.02), np.arctan2(P[:, 2] - sh_z, X) * 10),
        "glute_max": (ss(-0.05, 0.25, -F) * band(X, 0.004, 0.165, 0.012) * band(H, -0.34, 0.12, 0.03),
                      (X * 0.8 - P[:, 2] * 0.6) * 110),
        "glute_med": (ss(-0.5, -0.2, -F) * band(X, 0.095, 0.175, 0.012) * band(H, 0.05, 0.21, 0.02),
                      P[:, 2] * 150),
    }
    for name, (w, ph) in T.items():
        masks[name] = w * not_limb if name not in ("glute_max",) else w
        fibre[name] = ph

    # Smooth the soft edges a little over the mesh (keeps the grooves crisp: few passes)
    E = np.array([tuple(e.vertices) for e in human.data.edges])
    deg = np.bincount(E.ravel(), minlength=n).astype(float) + 1
    for name in masks:
        x = masks[name]
        for _ in range(smooth_passes):
            acc = x.copy()
            np.add.at(acc, E[:, 0], x[E[:, 1]])
            np.add.at(acc, E[:, 1], x[E[:, 0]])
            x = acc / deg
        masks[name] = np.clip(x * 1.1, 0, 1)
    masks["_edges"] = E
    masks["_side"] = (P[:, 0] > 0).astype(int)
    return masks, fibre


def group(masks, names):
    import numpy as np
    out = np.zeros(len(masks["_side"]))
    for g in names:
        for h in GROUPS[g]:
            out = np.maximum(out, masks[h])
    return out


def paint(human, masks, fibre, primary, secondary=()):
    """Write the attributes the figure material reads, and the nk_primary group for the pump."""
    import numpy as np
    n = len(human.data.vertices)
    prim = group(masks, primary)
    sec = np.clip(group(masks, secondary) - prim, 0, 1)

    # Dominant head per vertex (each side its own), for the grooves and the fibre phase
    stack = np.stack([masks[h] for h in HEADS])
    best = stack.argmax(0)
    bw = stack.max(0)
    dom = np.where(bw > 0.3, best * 2 + masks["_side"], -1)
    E = masks["_edges"]
    diff = (dom[E[:, 0]] != dom[E[:, 1]]) & ((dom[E[:, 0]] >= 0) | (dom[E[:, 1]] >= 0))
    border = np.zeros(n)
    np.add.at(border, E[diff, 0], 1)
    np.add.at(border, E[diff, 1], 1)
    border = np.clip(border, 0, 1)
    ph = np.zeros(n)
    for k, h in enumerate(HEADS):
        sel = best == k
        ph[sel] = fibre[h][sel]

    for name, arr in (("nk_primary", prim), ("nk_secondary", sec), ("nk_border", border),
                      ("nk_fiber", ph), ("nk_musc", np.clip(bw, 0, 1))):
        if name in human.data.attributes:
            human.data.attributes.remove(human.data.attributes[name])
        a = human.data.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", arr.astype(np.float32))
    vg = human.vertex_groups.get("nk_primary") or human.vertex_groups.new(name="nk_primary")
    for i in np.nonzero(prim > 0.01)[0]:
        vg.add([int(i)], float(prim[i]), "REPLACE")
    return prim, sec
