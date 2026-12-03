"""The Complainer remake, segment A (0-5.9 s): "This influencer stays at five-star hotels for free. His trick?
He finds a problem." One continuous performance on motion capture (tools/mocap.py) in the relit Grand Aurelia
(hotelkit.lighting), covered by three cameras like a real crew would (camera_plan.md, section "Remake A").
  $PY tools/bl.py run projects/complainer/remake.py --blend projects/complainer/remake.blend --save   (PLAN=1: blocking only)
Render: FS/FE render_range workers on remake.blend (ray tracing + every shadow on: render_fast's cuts caused the harsh look) -> frames/f_####.png; END_S=5 TAG=_remake python3 finish.py."""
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
SELFIE_A = dict(side="R", kind="hold", at="head", hand=(-0.17, -0.4, -0.16), sway=0.012)   # arm's length, just under eye level
SELFIE_B = dict(side="R", kind="hold", at="head", hand=(-0.22, -0.36, -0.08), sway=0.014)  # re-framed: higher, wider (the lobby behind him)
LOW = dict(side="R", kind="hold", at="head", hand=(-0.1, -0.3, -0.45), sway=0.008)        # lowered to the chest, screen still in view
FILM_R, FILM_L = (-0.05, -0.34, -0.12), (0.02, -0.33, -0.17)                              # acting.POSES phone_film

# ---------------------------------------------------------------- blocking (100STYLE motion capture, retargeted to the MPFB rigs)
# Each walker has his own capture style, take and stopping time - nobody moves in sync. Straight stretches of each take,
# spliced on left-foot strikes; turn=0.25 keeps the path straight without killing the body's own sway.
W = lambda clip, t0, t1, rate=1.0, blend=0.12: dict(clip=clip, t0=t0, t1=t1, rate=rate, turn=0.25, blend=blend)
SEGS = {"INF": [W("Proud_FW", 19.17, 20.43), W("Proud_FW", 2.8, 5.33), dict(clip="Proud_ID", t0=0.5, t1=7.0, blend=0.7)],    # confident, chest-out stride ~1.1 m/s
        "F1": [W("OnPhoneRight_BW", 4.6, 8.0, 1.15), dict(clip="OnPhoneRight_ID", t0=2.0, t1=9.0, blend=0.6)],                  # backs in ahead of him, filming
        "F2": [W("OnPhoneRight_FW", 14.07, 15.6), W("OnPhoneRight_FW", 3.33, 5.9), dict(clip="OnPhoneRight_ID", t0=8.0, t1=15.0, blend=0.7)]}
STOP = {"INF": (0.15, -3.9, math.pi), "F1": (-0.45, -1.95, 0.05), "F2": (-1.1, -4.45, math.pi - 0.2)}
BLOCK = {n: M.block(RIGS[n], SEGS[n], STOP[n], at_frame=N - 1) for n in SEGS}
if os.environ.get("PLAN"):
    for i in range(0, N, 12):
        print(f"t={i / FPS:4.1f}", " ".join(f"{n}=({b[1]['obj'][min(i, len(b[1]['obj']) - 1)][0]:5.2f},{b[1]['obj'][min(i, len(b[1]['obj']) - 1)][1]:5.2f})" for n, b in BLOCK.items()))
    raise SystemExit

# ---------------------------------------------------------------- performance: intentions, eye lines, face, hands
inf_eyes = lambda: (0.15, -4.6, 1.62)
DIRECT = {
    "INF": dict(spec=dict(name="INF", preset="arrogant", role="primary", pose="phone_selfie_R", intent="sell his free five-star life to the stream",
                          look=[(0.0, "self:phone"), (0.85, "F1"), (1.55, "self:phone"),
                                (3.95, (0.83, -2.53, 1.66)), (4.75, CHANDELIER), (5.25, (-4.5, -2.0, 1.4))],   # 'His trick?': a sideways knowing look, then the hunt
                          beats=[(0.35, "accent", "adjust_phone"), (1.05, "accent", "scoff"), (2.2, "accent", "adjust_phone"),   # re-grips: the selfie arm is never locked
                                 (2.95, "accent", "beat"), (4.05, "react", "mischief"), (4.25, "accent", "nod")]),
                gestures=[dict(SELFIE_A, on=0.0, off=1.75, hold_in=True), dict(SELFIE_B, on=2.05, off=3.55, dur=0.4),
                          dict(side="L", kind="point", on=1.05, off=1.45, target=(-0.4, -5.6, 1.45), dur=0.3),   # 'you getting this?' at F1's phone
                          dict(side="L", kind="present", on=3.0, off=3.6, target=(-2.5, -2.0, 3.0), dur=0.45),  # 'for free' - the lobby is his
                          dict(LOW, on=4.0, dur=0.55)]),                                                         # phone comes down for 'His trick?'
    "F1": dict(spec=dict(A.filmer("F1", "INF", END_S, seed=1, react=[(0.7, "phone_tap"), (1.3, "laugh"), (3.6, "phone_tap")]), preset="neutral", pose="phone_film"),  # taps zoom, own rhythm
               gestures=[dict(side="R", kind="hold", hand=FILM_R, aim=inf_eyes(), on=0.0, hold_in=True, sway=0.015),
                         dict(side="L", kind="hold", hand=FILM_L, aim=inf_eyes(), on=0.0, hold_in=True, sway=0.012)]),
    "F2": dict(spec=dict(A.filmer("F2", "INF", END_S, seed=2, react=[(2.75, "phone_tap"), (3.2, "nod")]), preset="neutral", pose="phone_film"),
               gestures=[dict(side="R", kind="hold", hand=(-0.12, -0.36, -0.1), aim=inf_eyes(), on=0.0, off=2.3, hold_in=True, sway=0.018),  # one-handed
                         dict(side="R", kind="hold", at="head", hand=(-0.08, -0.3, -0.42), sway=0.008, on=2.65, off=3.1, dur=0.4),  # drops it to check the clip
                         dict(side="R", kind="hold", hand=(-0.12, -0.36, -0.1), aim=inf_eyes(), on=3.5, sway=0.018, dur=0.4)]),      # and back up
}
for n, d in DIRECT.items(): d["spec"]["name"] = n
res = {}
for n, (R_, perf, slide) in BLOCK.items():
    bases, pl = M.perform(RIGS[n], R_, perf, rigs=RIGS, **DIRECT[n]); res[n] = (R_, perf, bases)
    print(f"ACT {n}: planted-foot slide {slide[0] * 100:.1f} -> {slide[1] * 100:.1f} cm")
M.key_hand(RIGS["INF"], "R", "phone", [(0, END_S)]); M.key_hand(RIGS["INF"], "L", "point", [(1.0, 1.5)]); M.key_hand(RIGS["INF"], "L", "open", [(2.9, 3.7)])
M.key_hand(RIGS["F1"], "R", "phone", [(0, END_S)]); M.key_hand(RIGS["F1"], "L", "phone", [(0, END_S)]); M.key_hand(RIGS["F2"], "R", "phone", [(0, END_S)])


# ---------------------------------------------------------------- phones ride the right hand, screen to the holder's eyes
def attach(ob, rig, bone, world):
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = bone; ob.matrix_parent_inverse = M_.Matrix()
    bpy.context.view_layer.update(); ob.matrix_world = world; bpy.context.view_layer.update()
import mathutils as M_
for n in ("INF", "F1", "F2"):
    sc.frame_set(30); r = RIGS[n]; pb = r.pose.bones["wrist.R"]
    hand = r.matrix_world @ pb.tail; fwd = (r.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
    pos = hand + fwd * 0.035; eye = r.matrix_world @ A._eyes_point(r); n_ = (eye - pos).normalized()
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
def shot(t0, t1, name, keys, lens, subject, size, aim=None, **kw):
    f0, f1 = round(t0 * FPS) + 1, min(round(t1 * FPS), N)
    (_, p0), (_, p1) = keys[0], keys[-1]
    rg = C.rig(name, HK.keep_inside(p0, eyes(subject, f0)), eyes(subject, f0), lens)
    for t, p in keys:
        rg.cam.location = HK.keep_inside(p, eyes(subject, f0)); rg.cam.keyframe_insert("location", frame=f0 + round(t * FPS))
    if aim:                                                                              # a reveal frames the place, not the face
        for f in (f0, f1): rg.target.location = aim; rg.target.keyframe_insert("location", frame=f)
    else: follow(rg, subject, f0, f1, **kw)
    focus_on(rg, subject, f0, f1, size)
    m = sc.timeline_markers.new(name, frame=f0); m.camera = rg.cam; SHOTS.append((name, f0, f1, rg, subject, size))

# cuts on the narration (words.json): 'This influencer stays at' | 'five-star hotels' | 'for free.' | 'His trick? He finds a problem.'
# 1  0.00-1.36  medium-wide three-quarter tracking from inside the lobby: he comes in off the street, unmistakably the subject
shot(0.0, 1.36, "A1_track", [(0, (1.55, -5.05, 1.5)), (1.36, (1.45, -3.75, 1.5))], 28, "INF", "wide", lead=0.2, drop=0.3)
# 2  1.36-2.56  the reveal, motivated by following them in: from behind on the red carpet, the camera rises with them and the
#    doorway opens on the lobby - chandelier, columns, the desk and the gold lettering
#    He stays the subject (~half the frame height): the camera follows him through the brass doors and rises, the aim held
#    above his head so the chandelier and the walnut wall with the gold lettering open up ahead of him.
shot(1.36, 2.56, "A2_reveal", [(0, (0.85, -9.3, 1.4)), (1.2, (0.7, -8.0, 1.85))], 24, "INF", "wide", lead=0.15, drop=-0.45, lag=0.15)
# 3  2.56-3.90  medium side-tracking from his right: 'for free' - the arm sweep while he strides, then he slows
shot(2.56, 3.9, "A3_side", [(0, (2.3, -4.15, 1.5)), (1.34, (2.15, -3.2, 1.5))], 35, "INF", "med", lead=0.12, drop=0.22)
# 4  3.90-5.90  controlled facial close-up, slight push-in: the phone comes down, the knowing smirk, the eyes go hunting
shot(3.9, 5.9, "A4_cu", [(0, (1.1, -2.75, 1.62)), (2.0, (0.98, -2.9, 1.62))], 45, "INF", "cu", lag=0.12, drop=0.0)  # 1.5 -> 1.3 m push-in
sc.camera = SHOTS[0][3].cam
# close-up fill: the lobby windows backlit his face; a soft bounce from camera side, as if off the marble (A4 only)
fl = bpy.data.lights.new("LGT_cu_fill", "AREA"); fl.size = 1.2; fl.color = (1.0, 0.93, 0.86)
fo = bpy.data.objects.new("LGT_cu_fill", fl); sc.collection.objects.link(fo); fo.location = (1.05, -2.55, 1.45)
fo.rotation_euler = (Vector(eyes("INF", N)) - fo.location).to_track_quat("-Z", "Y").to_euler()
for f, e in ((1, 0.0), (SHOTS[3][1] - 1, 0.0), (SHOTS[3][1], float(os.environ.get("FILL", 18)))): fl.energy = e; fl.keyframe_insert("energy", frame=f)

# ---------------------------------------------------------------- render setup: relit hotel, only what the cameras see
HK.eevee_quality(sc, int(os.environ.get("SAMPLES", 6)), raytrace=True); HK.lighting(os.environ.get("LOOK", "shtf"), sc)
for c in ("HOTEL_floors", "HOTEL_suite", "HOTEL_petstore", "HOTEL_stairs", "HOTEL_elevators"):
    bpy.data.collections[c].hide_render = True
for o in sc.objects:
    p = o.matrix_world.translation
    if o.type == "LIGHT" and o.data.type != "SUN" and (p.z > 5.5 or abs(p.x) > 9 or p.y > 6 or p.y < -14): o.hide_render = True
sc.eevee.shadow_resolution_scale = 0.5; sc.render.film_transparent = False   # shadows: measured same look as 1.0 at half the time
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in os.environ.get("RES", "432x768").split("x"))
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = os.path.join(HERE, "frames", "f_")

# ---------------------------------------------------------------- shot list, lint, face boxes for captions
rows = []
for name, f0, f1, rg, subj, size in SHOTS:
    rows.append(dict(id=len(rows) + 1, f0=f0, f1=f1, type=name, subject=subj, purpose=name + (" - his expression is the beat" if size == "cu" else ""), size=size, character=True,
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
