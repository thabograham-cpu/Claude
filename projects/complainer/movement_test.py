"""10-second movement test (motion capture + acting layers) in the Grand Aurelia lobby, before animation.
INF walks in, slows, stops and pivots to the desk, then plays his line ("Desk boy. Bags. Ninth floor.
Elevators for VIPs.") with pointing and presenting gestures; CLK listens behind the desk and reacts; F1, a
guest, carries two heavy suitcases across the lobby.
  $PY tools/bl.py run projects/complainer/movement_test.py --blend /tmp/mt.blend --save   (PLAN=1: print paths only)
then render frames with projects/complainer/render_range.py-style workers (see main)."""
import os, sys, math, json, runpy, bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sb = runpy.run_path(os.path.join(HERE, "storyboard.py"), run_name="storyboard_lib")
import camera as C, acting as A, hotelkit as HK, lipsync as LS, mocap as M, castlist
RIGS, OBJ = sb["RIGS"], sb["OBJ"]
sc = bpy.context.scene; FPS = 24; N = 240; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
for n, r in RIGS.items():                                               # clothes tint like env_preview
    for ob in r.children_recursive:
        if ob.type == "MESH" and any(c in ob.name for c in castlist.CAST[n]["clothes"]):
            col = next(v for k, v in castlist.CAST[n]["colors"].items() if k in ob.name.lower())
            lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in castlist.lin(col)]
            sb["cast"].tint_clothes(ob, ob.name.split(".", 1)[1], lin)
for n in ("F2", "MGR"): RIGS[n].location = (0, -200, 0)
for n in ("open_case", "roach_box", "roach", "small_box", "lawbook", "bill", "bugbox"):
    if n in OBJ: OBJ[n].location = (0, -200, 0)
CART = (-3.4, -1.9, 0); OBJ["cart"].location = CART; OBJ["cart"].rotation_euler = (0, 0, math.radians(35))   # clear of INF's entrance
LINE = 5.2                                                              # INF's line starts here (s)
ELEV = (8.5, 1.6, 1.3); CARTP = (CART[0], CART[1], 1.0)

# ---------------------------------------------------------------- INF: idle -> start -> walk -> slow -> stop + pivot -> talk
ph = json.load(open(os.path.join(HERE, "audio/q_deskboy.phones.json")))
track = LS.plan(ph, "arrogant", FPS, LINE, "INF")
inf_spec = dict(name="INF", preset="arrogant", role="primary", intent="get the staff to carry his bags",
                look=[(0.0, None), (3.6, "CLK"), (LINE + 0.75, CARTP), (LINE + 1.45, "CLK"), (LINE + 2.6, ELEV), (LINE + 3.3, "CLK")],
                beats=[(LINE + 3.7, "accent", "scoff")])
inf_gest = [dict(side="R", kind="wave_off", on=LINE + 0.4, off=LINE + 0.75, target=(0.0, 2.6, 1.0), dur=0.32),
            dict(side="L", kind="point", on=LINE + 1.0, off=LINE + 1.55, target=CARTP, dur=0.36),
            dict(side="R", kind="point_up", on=LINE + 1.8, off=LINE + 2.35, dur=0.36),
            dict(side="R", kind="present", on=LINE + 2.85, off=LINE + 3.95, target=ELEV, dur=0.45)]
INF_SEGS = [dict(clip="Neutral_ID", t0=3.0, t1=3.7),
            dict(clip="Neutral_FW", t0=16.0, t1=20.25, blend=0.5),
            dict(clip="Neutral_ID", t0=6.0, t1=12.5, blend=0.5)]
# ---------------------------------------------------------------- CLK: behind the desk, listening
clk_spec = dict(name="CLK", preset="annoyed", role="listener", intent="get this guest upstairs without a scene",
                look=[(0.0, (-3.5, -3.0, 1.5)), (1.4, "INF"), (LINE + 0.9, CARTP), (LINE + 1.5, "INF")],
                beats=[(LINE + 3.6, "react", "disbelief"), (LINE + 0.55, "accent", "nod")])
CLK_SEGS = [dict(clip="Neutral_ID", t0=0.5, t1=11.0)]
# ---------------------------------------------------------------- F1: a guest carrying two heavy suitcases
f1_spec = dict(name="F1", preset="exhausted", role="background", intent="get these bags to the elevator", look=[(0.0, None)])
F1_SEGS = [dict(clip="BentKnees_FW", t0=48.8, t1=57.2, rate=0.78)]
CARRY = [dict(side=s, kind="carry", on=0.0, hold_in=True) for s in ("L", "R")]
LEAN = {"spine03": (3.0, 0, 0), "spine02": (3.0, 0, 0), "neck02": (-2.5, 0, 0), "head": (-2.5, 0, 0)}   # forward lean, eyes level

BLOCK = {"INF": M.block(RIGS["INF"], INF_SEGS, (0.05, 0.82, math.pi)),            # everyone blocked first,
         "CLK": M.block(RIGS["CLK"], CLK_SEGS, (0.05, 2.62, 0.0), at_frame=0),      # then performed: eye lines
         "F1": M.block(RIGS["F1"], F1_SEGS, (1.6, -1.8, math.radians(-75)), at_frame=0)}   # see real positions
DIRECT = {"INF": dict(spec=inf_spec, gestures=inf_gest, speech=[track]), "CLK": dict(spec=clk_spec),
          "F1": dict(spec=f1_spec, gestures=CARRY, lean=LEAN)}
res = {}
for n, (R_, perf, slide) in BLOCK.items():
    bases, pl = M.perform(RIGS[n], R_, perf, rigs=RIGS, **DIRECT[n]); res[n] = (R_, perf, bases, pl, slide)
inf, clk, f1 = res["INF"], res["CLK"], res["F1"]
LS.apply(RIGS["INF"], track, body=False)                                 # the mouth wins over the acting face
M.key_hand(RIGS["INF"], "L", "point", [(LINE + 0.95, LINE + 1.6)])
M.key_hand(RIGS["INF"], "R", "point", [(LINE + 1.75, LINE + 2.4)])
M.key_hand(RIGS["INF"], "R", "open", [(LINE + 0.3, LINE + 0.8), (LINE + 2.8, LINE + 4.0)])
M.key_hand(RIGS["F1"], "L", "grip", [(0, N / FPS)]); M.key_hand(RIGS["F1"], "R", "grip", [(0, N / FPS)])
for name, res in (("INF", inf), ("CLK", clk), ("F1", f1)):
    print(f"ACT {name}: frames {len(res[1]['G'])}, planted-foot slide {res[4][0] * 100:.1f} cm -> {res[4][1] * 100:.1f} cm")

# ---------------------------------------------------------------- F1's suitcases hang from the hands and swing
for side, kind, col in (("L", "large", (0.05, 0.08, 0.12)), ("R", "medium", (0.45, 0.06, 0.05))):
    R_, perf, bases = f1[0], f1[1], f1[2]
    bag = HK.suitcase(f"carry{side}", kind, col, None, sc.collection); w, d, h = HK.SUITCASE[kind]
    piv = bpy.data.objects.new(f"BAGPIV_{side}", None); sc.collection.objects.link(piv)
    bag.parent = piv; bag.location = (0, 0, -(h + 0.075)); bag.rotation_euler = (0, 0, math.radians(90))
    for i, (p, hd, ax, ay) in enumerate(R_.bag_swing(perf, bases, side)):
        piv.location = p - Vector((0, 0, 0.02)); piv.rotation_euler = (ax, -ay, hd)
        piv.keyframe_insert("location", frame=1 + i); piv.keyframe_insert("rotation_euler", frame=1 + i)

if os.environ.get("PLAN"):
    for i in range(0, N, 12):
        print(f"t={i / FPS:4.1f}", " ".join(f"{n}=({r[1]['obj'][min(i, len(r[1]['obj']) - 1)][0]:5.2f},{r[1]['obj'][min(i, len(r[1]['obj']) - 1)][1]:5.2f})"
                                          for n, r in (("INF", inf), ("CLK", clk), ("F1", f1))))
    raise SystemExit

# ---------------------------------------------------------------- cameras: a wide that pans with INF, then over CLK's shoulder
CUT = 112
wide = C.rig("MT_wide", HK.keep_inside((3.0, -4.6, 1.62), (-0.6, -0.3, 1.1)), (-0.6, -0.3, 1.1), 20)
for i in range(0, CUT + 1):
    x, y, _ = inf[1]["obj"][i]; aim = Vector((x * 0.6 - 0.25, y * 0.6 + 0.1, 1.15))
    wide.target.location = aim; wide.target.keyframe_insert("location", frame=1 + i)
ots = C.rig("MT_ots", HK.keep_inside((0.95, 3.45, 1.66), (0.0, 0.85, 1.5)), (0.0, 0.85, 1.48), 30)
C.dof(ots, 2.8, (0.05, 0.85, 1.55))
sc.camera = wide.cam
mk = sc.timeline_markers.new("wide", frame=1); mk.camera = wide.cam
mk = sc.timeline_markers.new("ots", frame=CUT + 1); mk.camera = ots.cam
HK.eevee_quality(sc, int(os.environ.get("SAMPLES", 6)), raytrace=False); HK.lighting(os.environ.get("LOOK", "cinematic"), sc)
for c in ("HOTEL_floors", "HOTEL_suite", "HOTEL_petstore", "HOTEL_stairs", "HOTEL_elevators"):   # sets no camera here sees
    bpy.data.collections[c].hide_render = True
for o in sc.objects:                                                     # and their lights (CPU EEVEE pays per shadowed light)
    p = o.matrix_world.translation
    if o.type == "LIGHT" and o.data.type != "SUN" and (p.z > 5 or p.x > 8 or abs(p.x) > 9 or p.y > 8): o.hide_render = True
sc.eevee.shadow_resolution_scale = float(os.environ.get("SHADOW", 0.5))
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in os.environ.get("RES", "432x768").split("x"))
sc.render.image_settings.file_format = "PNG"
print("MT ready", N, "frames")
