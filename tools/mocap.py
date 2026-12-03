"""Motion capture for MPFB rigs: BVH clips retargeted onto the character skeleton, root motion, clip
segments blended into animation states, foot locking.

Library: 100STYLE (Mason, Starke, Komura 2022; CC BY 4.0) in the SOMA-skeleton BVH conversion
(huggingface.co/datasets/seu-zuxing/100STYLE-SOMA, CC BY 4.0): one performer, 100 locomotion styles x
idle (ID), forward walk (FW), backward walk (BW), sidestep (SW), runs, and turns/transitions (TR1-3).
Clips download on demand to assets/cache/mocap/ (git-ignored) and are credited in assets/CREDITS.md.
Any BVH with a Mixamo/SOMA/CMU-style humanoid hierarchy retargets through MAP (add a name alias).

Pure numpy here (reader, forward kinematics, segment analysis); Blender only in retarget()/apply().
Self-test: python3 tools/mocap.py (pure parts).
"""
import math, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", "assets", "cache", "mocap")
URL = "https://huggingface.co/datasets/seu-zuxing/100STYLE-SOMA/resolve/main/bvh/{}.bvh"
CREDIT = ("100STYLE locomotion capture - Ian Mason, Sebastian Starke, Taku Komura (2022), CC BY 4.0, "
          "https://www.ianxmason.com/100style/ ; SOMA-skeleton BVH conversion: huggingface.co/datasets/seu-zuxing/100STYLE-SOMA (CC BY 4.0)")


def fetch(clip):
    """Local path of a 100STYLE clip like 'Neutral_FW' (downloads once)."""
    p = os.path.join(CACHE, clip + ".bvh")
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        import urllib.request
        os.makedirs(CACHE, exist_ok=True); tmp = p + ".part"
        urllib.request.urlretrieve(URL.format(clip), tmp); os.replace(tmp, p)
        cr = os.path.join(HERE, "..", "assets", "CREDITS.md")
        if os.path.exists(cr) and "100STYLE" not in open(cr).read():
            open(cr, "a").write(f"\n- Motion capture: {CREDIT}\n")
    return p


# ---------------------------------------------------------------- BVH
def _rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); z, o = np.zeros_like(a), np.ones_like(a)
    if axis == "X": m = [[o, z, z], [z, c, -s], [z, s, c]]
    elif axis == "Y": m = [[c, z, s], [z, o, z], [-s, z, c]]
    else: m = [[c, -s, z], [s, c, z], [z, z, o]]
    return np.moveaxis(np.array(m), (0, 1), (-2, -1))


class BVH:
    """names, parents, offsets [J,3], local rotations R [T,J,3,3], root positions P [T,3] (per joint with
    position channels), fps. Units and axes as in the file."""

    def __init__(self, path):
        tok = open(path).read().split("MOTION")
        head, motion = tok[0], tok[1]
        self.names, self.parents, self.offsets, self.chans = [], [], [], []
        stack, last = [], None
        for line in head.splitlines():
            w = line.split()
            if not w: continue
            if w[0] in ("ROOT", "JOINT"):
                self.names.append(w[1]); self.parents.append(stack[-1] if stack else -1); last = len(self.names) - 1
            elif w[0] == "End":
                last = None
            elif w[0] == "{":
                stack.append(last if last is not None else (stack[-1] if stack else -1)) if last is not None else stack.append(None)
            elif w[0] == "}":
                stack.pop()
                while stack and stack[-1] is None and False: pass
            elif w[0] == "OFFSET" and last is not None:
                self.offsets.append([float(x) for x in w[1:4]])
            elif w[0] == "CHANNELS":
                self.chans.append((last, w[2:]))
        # parents: stack holds indices; End Site pushes None - rebuild parents from nesting properly
        self.parents = self._parents(head)
        m = re.search(r"Frames:\s*(\d+)\s*Frame Time:\s*([\d.eE+-]+)", motion)
        self.fps = 1.0 / float(m.group(2))
        data = np.array(motion[m.end():].split(), dtype=np.float64).reshape(int(m.group(1)), -1)
        T, J = data.shape[0], len(self.names)
        self.offsets = np.array(self.offsets); self.R = np.tile(np.eye(3), (T, J, 1, 1)); self.P = np.zeros((T, J, 3))
        self.P[:] = self.offsets; col = 0
        for j, ch in self.chans:
            for c in ch:
                if c.endswith("position"): self.P[:, j, "XYZ".index(c[0])] = data[:, col]
                col += 0
                col += 1
            rots = [c for c in ch if c.endswith("rotation")]
            k0 = col - len(ch)
            R = np.tile(np.eye(3), (T, 1, 1))
            for i, c in enumerate(ch):
                if c.endswith("rotation"): R = R @ _rot(c[0], data[:, k0 + i])
            self.R[:, j] = R

    @staticmethod
    def _parents(head):
        parents, stack = [], []
        pending = None
        for line in head.splitlines():
            w = line.split()
            if not w: continue
            if w[0] in ("ROOT", "JOINT"):
                parents.append(stack[-1] if stack else -1); pending = len(parents) - 1
            elif w[0] == "End":
                pending = -2
            elif w[0] == "{":
                stack.append(pending)
            elif w[0] == "}":
                stack.pop()
        return parents

    def index(self, name):
        return self.names.index(name)

    def fk(self):
        """Global rotations G [T,J,3,3] and positions X [T,J,3]."""
        T, J = self.R.shape[:2]; G = np.zeros_like(self.R); X = np.zeros((T, J, 3))
        for j in range(J):
            p = self.parents[j]
            if p < 0: G[:, j] = self.R[:, j]; X[:, j] = self.P[:, j]
            else:
                G[:, j] = G[:, p] @ self.R[:, j]; X[:, j] = X[:, p] + np.einsum("tij,tj->ti", G[:, p], self.P[:, j])
        return G, X


# source (BVH: Y up, centimetres, performer faces +Z) -> rig armature space (Z up, metres, faces -Y)
C = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])


def analyse(b, G=None, X=None):
    """Per source frame: hips ground speed (m/s), heading (deg, unwrapped, about +Y), and foot contacts
    (ankle low and slow) for the BVH's Left/Right feet."""
    if G is None: G, X = b.fk()
    H = b.index("Hips"); h = X[:, H] / 100; k = 9
    hs = np.array([np.convolve(np.pad(h[:, i], k // 2, mode="edge"), np.ones(k) / k, mode="valid") for i in (0, 2)]).T
    v = np.r_[0, np.linalg.norm(np.diff(hs, axis=0), axis=1)] * b.fps
    f = G[:, H] @ np.array([0, 0, 1.0]); yaw = np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 2])))
    con = {}
    for s in ("Left", "Right"):
        a = X[:, b.index(s + "Foot")] / 100; toe = X[:, b.index(s + "ToeBase")] / 100
        sp = np.r_[0, np.linalg.norm(np.diff(a[:, [0, 2]], axis=0), axis=1)] * b.fps
        low = np.minimum(a[:, 1], toe[:, 1]); floor = np.percentile(low, 5)
        con[s[0]] = (low < floor + 0.05) & (sp < 0.35)
    return dict(v=v, yaw=yaw, contact=con)


# ---------------------------------------------------------------- the retarget map (rig bone <- BVH joint, aim child)
MAP = {
    "root": ("Hips", None), "pelvis.L": ("Hips", "LeftLeg"), "pelvis.R": ("Hips", "RightLeg"),
    "spine05": ("Hips", "Spine1"), "spine04": ("Spine1", "Spine2"), "spine03": ("Spine1", "Spine2"),
    "spine02": ("Spine2", "Chest"), "spine01": ("Chest", "Neck1"),
    "neck01": ("Neck1", "Neck2"), "neck02": ("Neck1", "Neck2"), "neck03": ("Neck2", "Head"), "head": ("Head", "HeadEnd"),
}
for _s, _S in (("L", "Left"), ("R", "Right")):
    MAP.update({f"upperleg01.{_s}": (f"{_S}Leg", f"{_S}Shin"), f"upperleg02.{_s}": (f"{_S}Leg", f"{_S}Shin"),
                f"lowerleg01.{_s}": (f"{_S}Shin", f"{_S}Foot"), f"lowerleg02.{_s}": (f"{_S}Shin", f"{_S}Foot"),
                f"foot.{_s}": (f"{_S}Foot", f"{_S}ToeBase"),
                f"clavicle.{_s}": (f"{_S}Shoulder", f"{_S}Arm"), f"shoulder01.{_s}": (f"{_S}Shoulder", f"{_S}Arm"),
                f"upperarm01.{_s}": (f"{_S}Arm", f"{_S}ForeArm"), f"upperarm02.{_s}": (f"{_S}Arm", f"{_S}ForeArm"),
                f"lowerarm01.{_s}": (f"{_S}ForeArm", f"{_S}Hand"), f"lowerarm02.{_s}": (f"{_S}ForeArm", f"{_S}Hand"),
                f"wrist.{_s}": (f"{_S}Hand", f"{_S}HandMiddle1")})
REF = ("Neutral_ID", 2.0)          # calibration: a relaxed standing frame of the same performer/skeleton


def smooth(x, sigma):
    """Gaussian smoothing along axis 0 with edge padding (sigma in samples)."""
    if sigma <= 0: return x
    r = int(3 * sigma) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    xp = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)])
    return np.stack([np.convolve(xp[:, i], k, mode="valid") for i in range(x.shape[1])], 1) if x.ndim > 1 else np.convolve(xp, k, mode="valid")


# ---------------------------------------------------------------- Blender side
_CLIPS = {}


def clip(name):
    """(BVH, G, X, analysis) for a library clip, cached per process."""
    if name not in _CLIPS:
        b = BVH(fetch(name)); G, X = b.fk(); _CLIPS[name] = (b, G, X, analyse(b, G, X))
    return _CLIPS[name]


def _q(m):
    from mathutils import Matrix
    return Matrix(m.tolist()).to_quaternion()


def _qpow(q, w):
    """q^w (w may be < 0 or > 1: anticipation and overshoot extrapolate the rotation)."""
    from mathutils import Quaternion
    ax, ang = q.to_axis_angle()
    if ang > math.pi: ang -= 2 * math.pi
    return Quaternion(ax, ang * w)


def _Rz(h):
    from mathutils import Matrix
    return Matrix.Rotation(h, 3, "Z")


class Retarget:
    """Calibration of one MPFB rig against the BVH library. Rotation transfer: every rig bone takes its BVH
    joint's change of global rotation since a relaxed standing reference frame, applied to the rig bone
    swung onto the joint's reference direction (so A-pose vs T-pose rest poses do not matter and twist is
    kept). Hips translation scales by the hip-height ratio, so stride length matches leg length."""

    def __init__(self, rig, fps=24):
        from mathutils import Vector, Matrix
        self.rig, self.fps = rig, fps
        B = rig.data.bones
        depth = lambda n: 0 if B[n].parent is None else 1 + depth(B[n].parent.name)
        self.order = sorted(MAP, key=depth)
        self.parent = {n: B[n].parent.name if B[n].parent else None for n in self.order}
        self.R0 = {n: B[n].matrix_local.to_3x3() for n in self.order}
        self.Q0 = {n: self.R0[n].to_quaternion() for n in self.order}
        self.H0 = {n: B[n].head_local.copy() for n in self.order}; self.T0 = {n: B[n].tail_local.copy() for n in self.order}
        self.opp = {n: n[:-2] + (".R" if n.endswith(".L") else ".L") if n[-2:] in (".L", ".R") else n for n in self.order}
        b, G, X, _ = clip(REF[0]); r = int(REF[1] * b.fps)
        Xs = (C @ X[r].T).T / 100.0
        H = b.index("Hips"); self.scale = self.T0["root"].z / Xs[H][2]
        left = Xs[b.index("LeftLeg")] - Xs[b.index("RightLeg")]; fwd = np.cross(left, [0, 0, 1.0])
        self.yaw0 = math.atan2(fwd[0], -fwd[1])                          # Rz(-yaw0) turns the performer to face -Y
        Y0 = np.array(_Rz(-self.yaw0))
        self.K = {}
        for n, (j, c) in MAP.items():
            Bm = self.R0[n]
            if c is not None:
                ds = Vector(Y0 @ (Xs[b.index(c)] - Xs[b.index(j)])).normalized(); dt = (self.T0[n] - self.H0[n]).normalized()
                Bm = dt.rotation_difference(ds).to_matrix() @ Bm
            self.K[n] = np.linalg.inv(C @ G[r][b.index(j)]) @ np.linalg.inv(Y0) @ np.array(Bm)

    # -- one clip segment -> per-frame object-local pose + root-motion deltas
    def bake(self, name, t0, t1, rate=1.0, mirror=False, smooth_s=0.3):
        """Segment [t0, t1] s of a clip at playback rate (number, or (r0, r1) ramped linearly) ->
        Track dict: G [{bone: Quaternion}] (object-local), P [Vector] (hips point, object-local),
        D [(dx, dy, dh)] root motion per frame, C [(left, right) contact], speed [m/s]."""
        from mathutils import Vector
        b, G, X, an = clip(name); H = b.index("Hips"); fps = self.fps
        r0, r1 = (rate, rate) if not isinstance(rate, (tuple, list)) else rate
        ts, t = [], t0
        while t <= t1 + 1e-9:
            ts.append(t); u = (t - t0) / max(1e-6, t1 - t0); t += (r0 + (r1 - r0) * u) / fps
        Gw, Pw, Cs = [], [], []
        for t in ts:
            x = min(t * b.fps, len(X) - 1.001); a = int(x); u = x - a
            row = {}
            for n, (j, _) in MAP.items():
                J = b.index(j); qa = _q(C @ G[a][J] @ self.K[n]); qb = _q(C @ G[a + 1][J] @ self.K[n])
                row[n] = qa.slerp(qb, u)
            Gw.append(row); Pw.append(Vector(C @ (X[a][H] * (1 - u) + X[a + 1][H] * u) / 100 * self.scale))
            k = int(round(x)); Cs.append((bool(an["contact"]["L"][k]), bool(an["contact"]["R"][k])))
        # gaze belongs to the acting layer: remove the clip's mean head-vs-chest yaw (performers glance at the
        # operator in idles), keep its head micro-motion
        fwd = lambda q, n: q @ self.Q0[n].inverted() @ Vector((0, -1, 0))
        yaw = lambda v: math.atan2(v.x, -v.y)
        d = [yaw(fwd(g["head"], "head")) - yaw(fwd(g["spine01"], "spine01")) for g in Gw]
        m = math.atan2(sum(math.sin(x) for x in d), sum(math.cos(x) for x in d))
        Rm = _Rz(-m).to_quaternion()
        for g in Gw:
            for n in ("neck01", "neck02", "neck03", "head"): g[n] = Rm @ g[n]
        # root motion: smoothed hips ground track + smoothed heading drive the object; the rest stays on the bones
        fw = [Gw[i]["root"] @ self.Q0["root"].inverted() @ Vector((0, -1, 0)) for i in range(len(ts))]
        h = smooth(np.unwrap([math.atan2(f.x, -f.y) for f in fw]), smooth_s * fps)
        xy = smooth(np.array([[p.x, p.y] for p in Pw]), smooth_s * fps)
        T = dict(G=[], P=[], D=[], C=Cs, speed=[])
        for i in range(len(ts)):
            Ri = _Rz(-h[i]).to_quaternion()
            T["G"].append({n: Ri @ q for n, q in Gw[i].items()})
            T["P"].append(Ri @ (Pw[i] - Vector((xy[i][0], xy[i][1], 0))))
            j = min(i, len(ts) - 2); d = Vector((xy[j + 1][0] - xy[j][0], xy[j + 1][1] - xy[j][1], 0))
            d = _Rz(-h[j]) @ d; T["D"].append((d.x, d.y, h[j + 1] - h[j])); T["speed"].append(d.length * fps)
        return self.mirror(T) if mirror else T

    def mirror(self, T):
        """Left/right mirror of a track (a right turn becomes a left turn)."""
        from mathutils import Matrix
        M = Matrix.Diagonal((-1, 1, 1))
        G = [{n: (M @ g[self.opp[n]].to_matrix() @ M).to_quaternion() for n in g} for g in T["G"]]
        return dict(G=G, P=[p.__class__((-p.x, p.y, p.z)) for p in T["P"]], D=[(-dx, dy, -dh) for dx, dy, dh in T["D"]],
                    C=[(r, l) for l, r in T["C"]], speed=list(T["speed"]))

    # -- states -> one blended performance
    def compose(self, segs, start=(0.0, 0.0, 0.0)):
        """segs: [dict(clip, t0, t1, rate=1, mirror=False, blend=0.4 (s crossfade from the previous state),
        turn=1.0 (scales its heading change), steer=0 (deg/s added))]. start: (x, y, heading rad) of the
        object at frame 0. Returns Perf: per frame G, P, obj (x, y, h), C."""
        from mathutils import Quaternion, Vector
        tr, at, cur = [], [], 0
        for k, s in enumerate(segs):
            T = self.bake(s["clip"], s["t0"], s["t1"], s.get("rate", 1.0), s.get("mirror", False))
            ov = 0 if k == 0 else int(round(s.get("blend", 0.4) * self.fps))
            st = cur - ov if k else 0; tr.append((T, st, ov, s)); cur = st + len(T["G"])
        N = cur; out = dict(G=[], P=[], obj=[], C=[])
        x, y, h = start
        for i in range(N):
            ws = []
            for k, (T, st, ov, s) in enumerate(tr):
                j = i - st
                if not 0 <= j < len(T["G"]): continue
                up = 1.0 if ov == 0 else min(1.0, (j + 1) / (ov + 1))
                up = up * up * (3 - 2 * up)
                nxt = tr[k + 1] if k + 1 < len(tr) else None
                if nxt and i >= nxt[1]:
                    dn = min(1.0, (i - nxt[1] + 1) / (nxt[2] + 1)); up *= 1 - dn * dn * (3 - 2 * dn)
                ws.append((up, T, j, s))
            tot = sum(w for w, *_ in ws) or 1.0; ws = [(w / tot, T, j, s) for w, T, j, s in ws]
            g = {}
            for n in self.order:
                acc = None
                for w, T, j, _ in ws:
                    q = T["G"][j][n].copy()
                    if acc is None: acc = Quaternion((0, 0, 0, 0)); ref = q
                    if q.dot(ref) < 0: q.negate()
                    acc = Quaternion([acc[c] + w * q[c] for c in range(4)])
                g[n] = acc.normalized()
            P = sum((T["P"][j] * w for w, T, j, _ in ws), Vector())
            dx = sum(w * T["D"][j][0] for w, T, j, _ in ws); dy = sum(w * T["D"][j][1] for w, T, j, _ in ws)
            dh = sum(w * (T["D"][j][2] * s.get("turn", 1.0) + math.radians(s.get("steer", 0.0)) / self.fps) for w, T, j, s in ws)
            c = tuple(sum(w * T["C"][j][f] for w, T, j, _ in ws) > 0.5 for f in (0, 1))
            out["G"].append(g); out["P"].append(P); out["obj"].append((x, y, h)); out["C"].append(c)
            d = _Rz(h) @ Vector((dx, dy, 0)); x += d.x; y += d.y; h += dh
        return out

    @staticmethod
    def place(perf, frame, point, heading):
        """Rigidly move a composed path so that at `frame` the character stands at point (x, y) facing
        `heading` (rad; 0 = facing -Y, pi/2 = facing +X)."""
        x, y, h = perf["obj"][frame]; dh = heading - h
        c, s = math.cos(dh), math.sin(dh); px, py = point
        perf["obj"] = [(px + c * (a - x) - s * (b - y), py + s * (a - x) + c * (b - y), k + dh) for a, b, k in perf["obj"]]
        return perf

    # -- forward kinematics in object space
    def fk(self, g, P):
        """Bone heads/tails (object-local) for globals g and hips point P."""
        R = {n: g[n].to_matrix() @ self.R0[n].transposed() for n in self.order}
        head, tail = {}, {}
        for n in self.order:
            p = self.parent[n]
            if p is None: head[n] = P - R[n] @ (self.T0[n] - self.H0[n])
            else: head[n] = head[p] + R[p] @ (self.H0[n] - self.H0[p])
            tail[n] = head[n] + R[n] @ (self.T0[n] - self.H0[n])
        return head, tail

    def bases(self, g):
        out = {}
        for n in self.order:
            p = self.parent[n]
            out[n] = (self.Q0[n].inverted() @ g[n]) if p is None else (self.Q0[n].inverted() @ self.Q0[p] @ g[p].inverted() @ g[n])
        return out

    def globals_from(self, bs):
        g = {}
        for n in self.order:
            p = self.parent[n]
            g[n] = (self.Q0[n] @ bs[n]) if p is None else (g[p] @ self.Q0[p].inverted() @ self.Q0[n] @ bs[n])
        return g

    # -- keying
    def key(self, perf, f0, bases=None):
        """Key the object (root motion: x, y, heading) and every mapped bone (quaternions; root location)
        from frame f0. bases: per-frame {bone: Quaternion} overrides (layers); default from perf G."""
        rig = self.rig; prev = {}
        for i, g in enumerate(perf["G"]):
            f = f0 + i; x, y, h = perf["obj"][i]
            rig.location = (x, y, rig.location.z); rig.rotation_euler = (0, 0, h)
            rig.keyframe_insert("location", frame=f); rig.keyframe_insert("rotation_euler", frame=f)
            bs = bases[i] if bases else self.bases(g)
            head, _ = self.fk(self.globals_from(bs), perf["P"][i])
            for n, q in bs.items():
                pb = rig.pose.bones[n]; pb.rotation_mode = "QUATERNION"
                if n in prev and q.dot(prev[n]) < 0: q = -q
                prev[n] = q; pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
            pb = rig.pose.bones["root"]
            pb.location = self.R0["root"].transposed() @ (head["root"] - self.H0["root"]); pb.keyframe_insert("location", frame=f)

    # -- foot locking
    def obj_matrix(self, perf, i):
        from mathutils import Matrix, Vector
        x, y, h = perf["obj"][i]
        return Matrix.Translation(Vector((x, y, 0))) @ _Rz(h).to_4x4()

    def leg_ik(self, g, P, side, T):
        """Analytic 2-bone leg IK on globals g: the ankle reaches T (object-local); the knee stays in its
        captured bend plane; the foot keeps its captured orientation."""
        from mathutils import Vector
        import acting
        head, tail = self.fk(g, P)
        H, K, A = head[f"upperleg01.{side}"], head[f"lowerleg01.{side}"], tail[f"lowerleg02.{side}"]
        pole = K - (H + A) / 2
        if pole.length < 1e-3: pole = g["root"] @ self.Q0["root"].inverted() @ Vector((0, -1, 0))
        E, T2 = acting.ik_elbow(tuple(H), tuple(T), (K - H).length, (A - K).length, tuple(pole))
        E, T2 = Vector(E), Vector(T2)
        D1 = (K - H).rotation_difference(E - H)
        D2 = (D1 @ (A - K)).rotation_difference(T2 - E)
        for n in ("upperleg01", "upperleg02"): g[f"{n}.{side}"] = D1 @ g[f"{n}.{side}"]
        for n in ("lowerleg01", "lowerleg02"): g[f"{n}.{side}"] = D2 @ D1 @ g[f"{n}.{side}"]

    def foot_lock(self, perf, ramp=3):
        """Pin every foot where it lands for its whole contact (world space), with `ramp`-frame blends in and
        out. Returns max world slide (m) of planted ankles before and after."""
        N = len(perf["G"]); worst = [0.0, 0.0]
        for si, s in enumerate(("L", "R")):
            W = [self.obj_matrix(perf, i) @ self.fk(perf["G"][i], perf["P"][i])[1][f"lowerleg02.{s}"] for i in range(N)]
            runs, i = [], 0
            while i < N:
                if perf["C"][i][si]:
                    j = i
                    while j + 1 < N and perf["C"][j + 1][si]: j += 1
                    runs.append((i, j)); i = j + 1
                else: i += 1
            tgt = list(W)
            for a, b in runs:
                lock = W[a].copy(); lock.z = min(W[k].z for k in range(a, b + 1))
                worst[0] = max([worst[0]] + [(W[k] - W[a]).xy.length for k in range(a, b + 1)])
                for k in range(a, b + 1): tgt[k] = lock
                for r in range(1, ramp + 1):
                    u = 1 - r / (ramp + 1); u = u * u * (3 - 2 * u)
                    if a - r >= 0 and not perf["C"][a - r][si]: tgt[a - r] = W[a - r].lerp(lock, u)
                    if b + r < N and not perf["C"][b + r][si]: tgt[b + r] = W[b + r].lerp(lock, u)
            for i in range(N):
                if (tgt[i] - W[i]).length > 1e-5:
                    self.leg_ik(perf["G"][i], perf["P"][i], s, self.obj_matrix(perf, i).inverted() @ tgt[i])
            for a, b in runs:
                Wn = [self.obj_matrix(perf, k) @ self.fk(perf["G"][k], perf["P"][k])[1][f"lowerleg02.{s}"] for k in range(a, b + 1)]
                worst[1] = max([worst[1]] + [(w - Wn[0]).xy.length for w in Wn])
        return worst

    # -- layers on top of the capture
    ADD_BONES = ("spine03", "spine02", "spine01", "neck01", "neck02", "neck03", "head", "clavicle.L", "clavicle.R",
                 "lowerarm01.L", "lowerarm01.R", "wrist.L", "wrist.R")

    def add_layer(self, bases, adds, bones=ADD_BONES):
        """acting.py offsets (pitch, roll, yaw deg in armature axes, applied like acting.perform) on top of the
        capture: look-at with head lead, emotion posture, speech nods, accents, leans. adds: per frame dict."""
        from mathutils import Euler
        for i, bs in enumerate(bases):
            if i >= len(adds): break
            g = {}
            for n in self.order:
                p = self.parent[n]
                A = self.Q0[n] if p is None else g[p] @ self.Q0[p].inverted() @ self.Q0[n]
                o = adds[i].get(n) if n in bones else None
                if o:
                    R = Euler([math.radians(v) for v in o], "XYZ").to_quaternion()
                    bs[n] = A.inverted() @ R @ A @ bs[n]
                g[n] = A @ bs[n]
        return bases

    ARM = ("clavicle", "shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")
    DELAY = {"clavicle": 0, "shoulder01": 0, "upperarm01": 1, "upperarm02": 1, "lowerarm01": 3, "lowerarm02": 3, "wrist": 5}
    REACH = {"point": 0.97, "point_up": 0.95, "present": 0.74, "carry": 0.985, "wave_off": 0.62, "hold": 0.98}
    RAISE = {"point": 4, "point_up": 14, "present": 2, "carry": -7, "wave_off": 2, "hold": 3}      # shoulder elevation (deg); carry = pulled down

    def arm_pose(self, g, P, side, kind, T=None):
        """Globals for one arm reaching a gesture: clavicle elevation, then 2-bone IK (shoulder -> elbow ->
        wrist) to a hand target, then the hand aligned. T: object-local point the gesture is about."""
        from mathutils import Vector, Quaternion
        import acting
        g = dict(g); sg = 1 if side == "L" else -1; ch = [f"{b}.{side}" for b in self.ARM]
        Rc = Quaternion((0, 1, 0), math.radians(-sg * self.RAISE[kind]))
        for n in ch: g[n] = Rc @ g[n]
        head, tail = self.fk(g, P)
        S, E0, W0 = head[ch[2]], head[ch[4]], head[ch[6]]; L = (E0 - S).length + (W0 - E0).length
        if kind == "carry":
            d = Vector((sg * 0.14, 0.03, -1)); pole = Vector((sg * 0.3, 1, 0))
        elif kind == "hold":                                                 # hand AT a point (phone held up), not toward it
            d = T - S; pole = Vector((sg * 0.6, 0.25, -1))
        elif kind == "point_up":
            d = Vector((sg * 0.22, -0.6, 0.8)); pole = Vector((sg * 0.7, 0.2, -1))
        else:
            d = (T - S); d.z = min(d.z, 0.15 * d.xy.length) if kind != "point" else d.z
            if kind in ("present", "wave_off"): d = d.normalized() + Vector((0, 0, -0.55))
            pole = Vector((sg * 0.7, 0.3, -1))
        Tt = S + d.normalized() * (min(d.length, L * self.REACH[kind]) if kind == "hold" else L * self.REACH[kind])
        E, T2 = acting.ik_elbow(tuple(S), tuple(Tt), (E0 - S).length, (W0 - E0).length, tuple(pole))
        E, T2 = Vector(E), Vector(T2)
        D1 = (E0 - S).rotation_difference(E - S); D2 = (D1 @ (W0 - E0)).rotation_difference(T2 - E)
        for n in ch[2:4]: g[n] = D1 @ g[n]
        for n in ch[4:7]: g[n] = D2 @ D1 @ g[n]
        fore = (T2 - E).normalized()
        want = {"carry": Vector((0, 0, -1)), "point": fore, "point_up": fore, "hold": fore,
                "present": (fore + Vector((0, 0, 0.35))).normalized(), "wave_off": (fore + Vector((0, 0, 0.5))).normalized()}[kind]
        hd = g[ch[6]] @ self.Q0[ch[6]].inverted() @ (self.T0[ch[6]] - self.H0[ch[6]]).normalized()
        g[ch[6]] = hd.rotation_difference(want) @ g[ch[6]]
        if kind in ("present", "wave_off"):                                  # palm turns up (supination)
            tw = Quaternion(fore, math.radians(sg * 70))
            for n in ch[5:7]: g[n] = tw @ g[n]
        return g

    def arm_layer(self, perf, bases, gestures, fps=24):
        """gestures: [dict(side, kind, on (s, the move LANDS), off (s, release starts; None = hold), target
        (world xyz or None), dur=0.42, ant=0.12, zeta=0.6)] - each arm joint follows with its own delay
        kind "hold": the hand goes to hand=(x, y, z) from bone at="head" (object space, body faces -Y), turned
        toward aim=(world xyz) by up to 60 deg of yaw - a phone held up for a selfie or aimed at someone; sway=m adds a
        slow drift so the held hand is never locked.
        (clavicle, upper arm, forearm, hand: successive breaking of joints), anticipates and overshoots."""
        import acting
        from mathutils import Vector, Quaternion
        for i, bs in enumerate(bases):
            g = self.globals_from(bs); P = perf["P"][i]; Mi = self.obj_matrix(perf, i).inverted(); changed = False
            for ge in gestures:
                dur = round(ge.get("dur", 0.42) * fps); T = 1.35 * dur
                on = ge["on"] * fps - T; off = None if ge.get("off") is None else ge["off"] * fps
                if i < on - 1 or (off is not None and i > off + dur + 8): continue
                tgt = Mi @ Vector(ge["target"]) if ge.get("target") is not None else None
                if ge["kind"] == "hold":
                    hp = self.fk(g, P)[0][ge.get("at", "head")]; ho = Vector(ge["hand"])
                    if ge.get("aim") is not None:
                        a = Mi @ Vector(ge["aim"]) - hp; yaw = max(-1.05, min(1.05, math.atan2(a.x, -a.y)))
                        ho = Quaternion((0, 0, 1), yaw) @ ho
                    tgt = hp + ho
                    if ge.get("sway"):                                         # a held phone is never still: slow wrist/elbow drift
                        t = i / fps; a_ = ge["sway"]; ph_ = 3 if ge["side"] == "R" else 0
                        tgt = tgt + Vector((a_ * math.sin(1.9 * t + ph_), 0.5 * a_ * math.sin(1.1 * t + 2 * ph_), 0.8 * a_ * math.sin(1.4 * t + ph_ + 1)))
                gp = self.arm_pose(g, P, ge["side"], ge["kind"], tgt)
                for b in self.ARM:
                    n = f"{b}.{ge['side']}"; dl = self.DELAY[b]
                    w = 1.0 if ge.get("hold_in") else acting.transition(i - on - dl, T, ge.get("ant", 0.12), ge.get("zeta", 0.6))
                    if off is not None: w -= acting.transition(i - off - dl, dur, 0.0, 0.8)
                    if abs(w) < 1e-4: continue
                    g[n] = g[n] @ _qpow(g[n].inverted() @ gp[n], w); changed = True
            if changed: bases[i] = self.bases(g)
        return bases

    def bag_swing(self, perf, bases, side, L=0.34, damp=6.0, grip=0.5):
        """Pendulum angles (forward, sideways; rad) of a bag hanging from a hand: driven by the hand's
        acceleration in the walker's frame (grip: the fist resists part of it). Returns [(world handle pos, heading, ax, ay)] per frame."""
        from mathutils import Vector
        fps = self.fps; out = []; pos = []
        for i, bs in enumerate(bases):
            M = self.obj_matrix(perf, i); head, tail = self.fk(self.globals_from(bs), perf["P"][i])
            pos.append(M @ tail[f"wrist.{side}"])
        th = [0.0, 0.0]; om = [0.0, 0.0]; sub = 4; dt = 1 / fps / sub
        for i in range(len(pos)):
            a = pos[min(i + 1, len(pos) - 1)] - 2 * pos[i] + pos[max(i - 1, 0)] if 0 < i < len(pos) - 1 else Vector(); a = a * fps * fps
            h = perf["obj"][i][2]; al = _Rz(-h) @ a                                  # in the walker's frame
            for _ in range(sub):
                for k, ak in ((0, al.y), (1, al.x)):
                    om[k] += (-(9.81 / L) * math.sin(th[k]) - damp * om[k] - grip * ak / L * math.cos(th[k])) * dt; th[k] += om[k] * dt
            out.append((pos[i], h, th[0], th[1]))
        return out


def key_hand(rig, side, shape, spans, fps=24, ramp=4):
    """Finger shape (acting.HANDS) on one hand over spans [(t_on, t_off)] s, blending from whatever the
    fingers had (relaxed) in `ramp` frames. Call after acting.perform (it keys the relaxed hand)."""
    import acting
    for t0, t1 in spans:
        f0, f1 = round(t0 * fps), round(t1 * fps)
        for f in range(f0 - ramp, f1 + ramp + 1):
            w = min(1.0, (f - f0 + ramp) / ramp, (f1 + ramp - f) / ramp)
            for fk, curls in acting.HANDS[shape].items():
                for b, c in zip(acting.FINGER_BONES[fk], curls):
                    pb = rig.pose.bones.get(f"{b}.{side}")
                    if pb is None: continue
                    base = acting.HANDS["relaxed"][fk][acting.FINGER_BONES[fk].index(b)]
                    pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(base + (c - base) * w), 0, 0)
                    pb.keyframe_insert("rotation_euler", frame=f)


def block(rig, segs, at, f0=1, at_frame=-1, fps=24, lock=True):
    """Blocking pass: animation states composed (Retarget.compose), placed so that at `at_frame` the
    character stands at at = (x, y, heading rad), feet locked, root motion keyed on the object. Block every
    character before performing anyone: eye lines aim at where the others actually are.
    Returns (Retarget, perf, slide (before, after))."""
    R = Retarget(rig, fps); perf = R.compose(segs); R.place(perf, at_frame, at[:2], at[2])
    slide = R.foot_lock(perf) if lock else (0, 0)
    for i in range(len(perf["G"])):
        x, y, h = perf["obj"][i]; rig.location = (x, y, 0); rig.rotation_euler = (0, 0, h)
        rig.keyframe_insert("location", frame=f0 + i); rig.keyframe_insert("rotation_euler", frame=f0 + i)
    return R, perf, slide


def perform(rig, R, perf, f0=1, spec=None, gestures=(), rigs=None, speech=None, lean=None, fps=24):
    """Performance pass on a blocked character: acting layer (look-at with head lead, eyes, blinks, face,
    emotion posture, listening nods, speech nods; tools/acting.py spec with body=False) -> lean
    {bone: (pitch, roll, yaw)} -> arm gestures / carrying (staggered joints, anticipation, overshoot) -> keys.
    Returns (bases, acting plan)."""
    import acting
    bases = [R.bases(g) for g in perf["G"]]; pl = None
    if spec:
        pl = acting.perform(rig, spec, f0, f0 + len(bases) - 1, rigs or {}, speech=speech, fps=fps, body=False)
        adds = [dict(a) for a in pl["add"]]
    else:
        adds = [{} for _ in bases]
    for a in adds:
        for b, v in (lean or {}).items():
            o = a.get(b, (0.0, 0.0, 0.0)); a[b] = (o[0] + v[0], o[1] + v[1], o[2] + v[2])
    bones = R.ADD_BONES + tuple(lean or ()); arm = tuple(b for b in bones if b.startswith(R.ARM))
    R.add_layer(bases, adds, tuple(b for b in bones if b not in arm))
    R.arm_layer(perf, bases, gestures, fps)
    R.add_layer(bases, adds, arm)   # after the gestures: their IK used to overwrite breathing, re-grips and wrist accents (stiff held phones)
    R.key(perf, f0, bases)
    return bases, pl


def _selftest():
    import tempfile
    bvh = """HIERARCHY
ROOT Hips
{
  OFFSET 0 100 0
  CHANNELS 6 Xposition Yposition Zposition Zrotation Yrotation Xrotation
  JOINT Leg
  {
    OFFSET 10 0 0
    CHANNELS 3 Zrotation Yrotation Xrotation
    End Site
    {
      OFFSET 0 -45 0
    }
  }
  JOINT Spine
  {
    OFFSET 0 20 0
    CHANNELS 3 Zrotation Yrotation Xrotation
  }
}
MOTION
Frames: 2
Frame Time: 0.0333333
0 100 0 0 0 0 0 0 0 0 0 0
0 100 10 0 90 0 0 0 90 0 0 0
"""
    p = os.path.join(tempfile.mkdtemp(), "t.bvh"); open(p, "w").write(bvh)
    b = BVH(p); assert b.names == ["Hips", "Leg", "Spine"] and b.parents == [-1, 0, 0], (b.names, b.parents)
    assert abs(b.fps - 30) < 0.01 and b.R.shape == (2, 3, 3, 3)
    G, X = b.fk()
    assert np.allclose(X[0, 1], [10, 100, 0]) and np.allclose(X[1, 0], [0, 100, 10])
    assert np.allclose(X[1, 1], [0, 100, 0]), X[1, 1]                    # hips yawed 90 deg about Y: +X offset -> -Z
    assert np.allclose(G[1, 1] @ [0, 1, 0], [1, 0, 0], atol=1e-9)         # leg X-rotation composes under the hips yaw
    s = smooth(np.r_[np.zeros(10), np.ones(10)], 2.0); assert abs(s[0]) < 1e-9 and abs(s[-1] - 1) < 1e-9 and 0 < s[10] < 1, s
    assert np.allclose(C @ [0, 1, 0], [0, 0, 1]) and np.allclose(C @ [0, 0, 1], [0, -1, 0])   # Y-up -> Z-up, faces -Y
    for n, (j, c) in MAP.items():
        if n.endswith(".L"): assert MAP[n[:-2] + ".R"][0] == j.replace("Left", "Right")
    print("mocap.py self-test OK")


if __name__ == "__main__":
    _selftest()
