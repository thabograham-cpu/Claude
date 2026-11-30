"""The Complainer remake, segment A (0-5.9 s): "This influencer stays at five-star hotels for free. His trick?
He finds a problem." One continuous performance on motion capture (tools/mocap.py) in the relit Grand Aurelia
(hotelkit.lighting), covered by three cameras like a real crew would (camera_plan.md, section "Remake A").
  $PY tools/bl.py run projects/complainer/remake.py --blend projects/complainer/remake.blend --save   (PLAN=1: blocking only)
Render: FS/FE render_fast workers on remake.blend -> frames/f_####.png; END_S=5 TAG=_remake python3 finish.py."""
import os, math, json, runpy, bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sb = runpy.run_path(os.path.join(HERE, "storyboard.py"), run_name="storyboard_lib")
import camera as C, shotcraft as SC, acting as A, hotelkit as HK, mocap as M, castlist
RIGS, OBJ = sb["RIGS"], sb["OBJ"]
FPS, END_S = 24, float(os.environ.get("END_S", 5.9)); N = round(END_S * FPS)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
for n, r in RIGS.items():                                               # wardrobe colours (castlist)
    for ob in r.children_recursive:
        if ob.type == "MESH" and any(c in ob.name for c in castlist.CAST[n]["clothes"]):
            col = next(v for k, v in castlist.CAST[n]["colors"].items() if k in ob.name.lower())
            lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in castlist.lin(col)]
            sb["cast"].tint_clothes(ob, ob.name.split(".", 1)[1], lin)
for n in ("CLK", "MGR"): RIGS[n].location = (0, -200, 0)                # not in this segment
for n in ("open_case", "roach_box", "roach", "small_box", "lawbook", "bill", "bugbox", "cart"):
    if n in OBJ: OBJ[n].location = (0, -200, 0)

CHANDELIER, DESK, SOFA_E = (0, -2.5, 3.6), (0.0, 2.0, 1.2), (5.5, -4.1, 0.8)
SELFIE = dict(side="R", kind="hold", at="head", hand=(-0.17, -0.4, -0.16))            # at arm's length, just under eye level, to his right
FILM_R, FILM_L = (-0.05, -0.34, -0.12), (0.02, -0.33, -0.17)                        # acting.POSES phone_film

# ---------------------------------------------------------------- blocking: walk in from the street, F1 backs in ahead
# filming him, F2 at his left shoulder filming; INF slows and stops under the chandelier; friends settle around him.
# straight, full-pace stretches of the 100STYLE takes (measured: ~0.9 m/s, <10 deg/s drift), a touch faster for his stride
W = lambda clip, t0, t1, rate=1.35, blend=0.12: dict(clip=clip, t0=t0, t1=t1, rate=rate, turn=0.2, blend=blend)
SEGS = {"INF": [W("Neutral_FW", 43.33, 44.77), W("Neutral_FW", 2.87, 6.83), dict(clip="Neutral_ID", t0=6.0, t1=12.0, blend=0.6)],   # spliced on left-foot strikes
        "F1": [W("Neutral_BW", 8.7, 9.9, 1.5), W("Neutral_BW", 2.3, 6.2, 1.5), dict(clip="Neutral_ID", t0=20.0, t1=26.0, blend=0.6)],
        "F2": [W("Neutral_FW", 4.23, 5.57), W("Neutral_FW", 43.33, 44.77), W("Neutral_FW", 8.27, 11.07), dict(clip="Neutral_ID", t0=40.0, t1=46.0, blend=0.6)]}
STOP = {"INF": (0.15, -4.6, math.pi), "F1": (0.35, -2.7, -0.1), "F2": (-0.75, -5.1, math.pi - 0.15)}
BLOCK = {n: M.block(RIGS[n], SEGS[n], STOP[n], at_frame=N - 1) for n in SEGS}
if os.environ.get("PLAN"):
    for i in range(0, N, 12):
        print(f"t={i / FPS:4.1f}", " ".join(f"{n}=({b[1]['obj'][min(i, len(b[1]['obj']) - 1)][0]:5.2f},{b[1]['obj'][min(i, len(b[1]['obj']) - 1)][1]:5.2f})" for n, b in BLOCK.items()))
    raise SystemExit

# ---------------------------------------------------------------- performance: intentions, eye lines, hands
inf_eyes = lambda: (0.15, -4.35, 1.62)
DIRECT = {
    "INF": dict(spec=dict(name="INF", preset="arrogant", role="primary", pose="phone_selfie_R", intent="sell his free five-star life to the stream",
                          look=[(0.0, "self:phone"), (0.85, "F1"), (1.6, "self:phone"), (3.0, (-2.5, -2.5, 3.2)), (3.5, "self:phone"),
                                (4.15, CHANDELIER), (4.75, (-4.5, -2.0, 1.6)), (5.35, (2.2, -3.6, 0.1))],   # 'His trick?': eyes hunt the lobby for a problem
                          beats=[(1.05, "accent", "scoff"), (2.9, "accent", "beat"), (4.3, "accent", "lean_in")]),
                gestures=[dict(SELFIE, on=0.0, off=4.0, hold_in=True),
                          dict(side="L", kind="point", on=1.05, off=1.5, target=(-0.05, -4.8, 1.45), dur=0.3),   # 'you getting this?' at F1's phone
                          dict(side="L", kind="present", on=3.0, off=3.6, target=(-2.5, -2.5, 3.0), dur=0.45),  # 'for free' - the lobby is his
                          dict(side="R", kind="hold", at="head", hand=(-0.08, -0.3, -0.42), on=4.35, dur=0.5)]),   # phone drops to chest
    "F1": dict(spec=dict(A.filmer("F1", "INF", END_S, seed=1, react=[(1.3, "laugh")]), preset="neutral", pose="phone_film"),
               gestures=[dict(side="R", kind="hold", hand=FILM_R, aim=inf_eyes(), on=0.0, hold_in=True),
                         dict(side="L", kind="hold", hand=FILM_L, aim=inf_eyes(), on=0.0, hold_in=True)]),
    "F2": dict(spec=dict(A.filmer("F2", "INF", END_S, seed=2, react=[(3.2, "nod")]), preset="neutral", pose="phone_film"),
               gestures=[dict(side="R", kind="hold", hand=FILM_R, aim=inf_eyes(), on=0.0, hold_in=True),
                         dict(side="L", kind="hold", hand=FILM_L, aim=inf_eyes(), on=0.0, hold_in=True)]),
}
for n, d in DIRECT.items(): d["spec"]["name"] = n
res = {}
for n, (R_, perf, slide) in BLOCK.items():
    bases, pl = M.perform(RIGS[n], R_, perf, rigs=RIGS, **DIRECT[n]); res[n] = (R_, perf, bases)
    print(f"ACT {n}: planted-foot slide {slide[0] * 100:.1f} -> {slide[1] * 100:.1f} cm")
M.key_hand(RIGS["INF"], "R", "grip", [(0, END_S)]); M.key_hand(RIGS["INF"], "L", "point", [(1.0, 1.55)]); M.key_hand(RIGS["INF"], "L", "open", [(2.9, 3.7)])
for n in ("F1", "F2"):
    for s in "LR": M.key_hand(RIGS[n], s, "grip", [(0, END_S)])


# ---------------------------------------------------------------- phones ride the right hand, screen to the holder's eyes
def attach(ob, rig, bone, world):
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = bone; ob.matrix_parent_inverse = M_.Matrix()
    bpy.context.view_layer.update(); ob.matrix_world = world; bpy.context.view_layer.update()
import mathutils as M_
for n in ("INF", "F1", "F2"):
    sc.frame_set(30); r = RIGS[n]; pb = r.pose.bones["wrist.R"]
    hand = r.matrix_world @ pb.tail; fwd = (r.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
    pos = hand + fwd * 0.05; eye = r.matrix_world @ A._eyes_point(r); n_ = (eye - pos).normalized()
    up = (Vector((0, 0, 1)) - n_ * n_.z).normalized()
    ph = HK.phone(n, sc.collection, sb["HOTEL"]["palette"])
    attach(ph, r, "wrist.R", M_.Matrix.Translation(pos) @ M_.Matrix(((-n_).cross(up), -n_, up)).transposed().to_4x4())


# ---------------------------------------------------------------- cameras (camera_plan.md, Remake A)
def eyes(n, f):
    sc.frame_set(f); r = RIGS[n]; return r.matrix_world @ A._eyes_point(r)


def follow(rg, n, f0, f1, lead=0.0, drop=0.0, lag=0.2):
    """Operator framing: aim keeps the subject's eyes with a little lag, leading his direction of travel."""
    prev = None
    for f in range(f0, f1 + 1):
        e = eyes(n, f); v = eyes(n, min(f + 6, N)) - e
        p = e + v * (lead * FPS / 6) - Vector((0, 0, drop)); prev = p if prev is None else prev.lerp(p, lag)
        rg.target.location = prev; rg.target.keyframe_insert("location", frame=f)


def focus_on(rg, n, f0, f1, size):
    sc.frame_set(f0); C.dof(rg, SC.fstop_for(rg.cam.data.lens, (eyes(n, f0) - rg.cam.matrix_world.translation).length, size))
    for f in range(f0, f1 + 1):
        rg.focus.location = eyes(n, f); rg.focus.keyframe_insert("location", frame=f)


SHOTS = []
def shot(t0, t1, name, keys, lens, subject, size, **kw):
    f0, f1 = round(t0 * FPS) + 1, min(round(t1 * FPS), N)
    (_, p0), (_, p1) = keys[0], keys[-1]
    rg = C.rig(name, HK.keep_inside(p0, eyes(subject, f0)), eyes(subject, f0), lens)
    for t, p in keys:
        rg.cam.location = HK.keep_inside(p, eyes(subject, f0)); rg.cam.keyframe_insert("location", frame=f0 + round(t * FPS))
    follow(rg, subject, f0, f1, **kw); focus_on(rg, subject, f0, f1, size)
    m = sc.timeline_markers.new(name, frame=f0); m.camera = rg.cam; SHOTS.append((name, f0, f1, rg, subject, size))

# 1  0.00-2.04  wide from inside the lobby, just behind F1 as he backs in filming (his phone up in the foreground): INF and
#    F2 come in off the street through the bright doorway; the camera retreats with F1 (east of the INF-F1 line)
shot(0.0, 2.04, "A1_entrance", [(0, (0.8, -2.55, 1.55)), (2.04, (0.85, -1.6, 1.55))], 24, "INF", "wide", lead=0.25, drop=0.3)
# 2  2.04-4.00  medium three-quarter from his right, panning with him as he slows: 'five-star hotels for free' - the sweep of
#    the lobby to his selfie camera; F2 filming behind him
shot(2.04, 4.0, "A2_med", [(0, (1.95, -4.45, 1.55)), (1.96, (1.85, -4.1, 1.55))], 35, "INF", "med", lead=0.15, drop=-0.08)
# 3  4.00-5.90  medium close-up, near-frontal from his right, held: 'His trick?' - the phone drops, his eyes hunt for a problem
shot(4.0, 5.9, "A3_mcu", [(0, (0.85, -3.4, 1.62)), (1.9, (0.85, -3.4, 1.62))], 45, "INF", "mcu", lag=0.12)
sc.camera = SHOTS[0][3].cam

# ---------------------------------------------------------------- render setup: relit hotel, only what the cameras see
HK.eevee_quality(sc, int(os.environ.get("SAMPLES", 6)), raytrace=False); HK.lighting(os.environ.get("LOOK", "cinematic"), sc)
for c in ("HOTEL_floors", "HOTEL_suite", "HOTEL_petstore", "HOTEL_stairs", "HOTEL_elevators"):
    bpy.data.collections[c].hide_render = True
for o in sc.objects:
    p = o.matrix_world.translation
    if o.type == "LIGHT" and o.data.type != "SUN" and (p.z > 5.5 or abs(p.x) > 9 or p.y > 6 or p.y < -14): o.hide_render = True
sc.eevee.shadow_resolution_scale = 0.5
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in os.environ.get("RES", "432x768").split("x"))
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = os.path.join(HERE, "frames", "f_")

# ---------------------------------------------------------------- shot list, lint, face boxes for captions
rows = []
for name, f0, f1, rg, subj, size in SHOTS:
    rows.append(dict(id=len(rows) + 1, f0=f0, f1=f1, type=name, subject=subj, purpose=name, size=size, character=True,
                     **C.describe(rg, f0, f1, subj)))
for w in SC.camera_lint(rows): print("CAMERA LINT:", w)
from bpy_extras.object_utils import world_to_camera_view
faces = {}
for name, f0, f1, rg, subj, size in SHOTS:
    for f in range(f0, f1 + 1, 2):
        sc.frame_set(f); boxes = []
        for n in ("INF", "F1", "F2"):
            h = RIGS[n].matrix_world @ RIGS[n].pose.bones["head"].head
            pts = [world_to_camera_view(sc, rg.cam, h + Vector(d)) for d in ((0, 0, 0.24), (0, 0, -0.14), (0.12, 0, 0.05), (-0.12, 0, 0.05))]
            if all(p.z > 0 for p in pts):
                xs, ys = [p.x for p in pts], [1 - p.y for p in pts]
                if max(xs) > 0 and min(xs) < 1 and max(ys) > 0 and min(ys) < 1:
                    boxes.append([round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)])
        for g in (f, f + 1): faces[str(g)] = boxes
json.dump(faces, open(os.path.join(HERE, "faces.json"), "w"))
sc.frame_set(1)
print("REMAKE A built:", len(SHOTS), "shots,", N, "frames")
