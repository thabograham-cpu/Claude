"""Visual-style approval stills for Shift Hits the Fan: 3 setups x 3 lighting looks, identical cameras and geometry.
  ONLY=A,B,C LOOKS=shtf_neutral,shtf_warm,shtf_game RES=1080x1920 SAMPLES=24 \
  $PY tools/bl.py run projects/complainer/style_stills.py --blend projects/complainer/remake.blend
Writes projects/complainer/style/<setup>_<look>.png.
A: outside on the red carpet, a selfie with the hotel behind him (he and F2 are moved out of the doorway for this still).
B: the lobby, the side-tracking camera of shot A3. C: medium close-up, the A4 camera pulled back to 40 mm."""
import os, math, bpy
from mathutils import Vector
import hotelkit as HK

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "style"); os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; r = sc.render
r.resolution_x, r.resolution_y = (int(v) for v in os.environ.get("RES", "1080x1920").split("x"))
ee = sc.eevee; ee.taa_render_samples = int(os.environ.get("SAMPLES", 24)); ee.shadow_resolution_scale = 1.0
for a, v in (("fast_gi_resolution", "1"),):
    try: setattr(ee, a, v)
    except (AttributeError, TypeError): pass
try: ee.ray_tracing_options.resolution_scale = "2"   # was "4": quarter-res reflections/GI were a grain source
except (AttributeError, TypeError): pass


def cam(name, loc, aim, lens, focus):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_fit = "VERTICAL"; c.sensor_height = 24
    c.dof.use_dof = True; c.dof.aperture_fstop = 5.6; c.dof.focus_distance = (Vector(focus) - Vector(loc)).length
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o


def setup_A():
    sc.frame_set(12)
    inf = bpy.data.objects["INF"]; pivot = (inf.matrix_world @ inf.pose.bones["head"].head).copy(); pivot.z = 0
    e = bpy.data.objects.get("STILL_pivot") or bpy.data.objects.new("STILL_pivot", None)
    if e.name not in sc.collection.objects: sc.collection.objects.link(e)
    e.location = pivot; e.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    for n in ("INF", "F2"):                                                 # keep their keyed motion, carry it on a parent
        o = bpy.data.objects[n]
        if o.parent != e: o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    e.location = (0.35, -11.2, 0); e.rotation_euler = (0, 0, math.pi)         # out on the carpet, facing the street: hotel behind
    return cam("CAM_still_A", (0.8, -14.7, 1.15), (0.25, -10.5, 2.35), 24, (0.35, -11.2, 1.5))


def setup_B():
    sc.frame_set(80); return bpy.data.objects["CAM_A3_side"]


def setup_C():
    sc.frame_set(118); a4 = bpy.data.objects["CAM_A4_cu"]; m = a4.matrix_world.copy()
    back = m.to_3x3() @ Vector((0, 0, 1)); loc = m.translation + back * 0.65
    head = bpy.data.objects["INF"].matrix_world @ bpy.data.objects["INF"].pose.bones["head"].head
    return cam("CAM_still_C", loc, head - Vector((0, 0, 0.12)), 40, head)


for mk in sc.timeline_markers: mk.camera = None   # markers would switch back to the shot cameras
only = os.environ.get("ONLY", "A,B,C").split(","); looks = os.environ.get("LOOKS", "shtf_neutral,shtf_warm,shtf_game").split(",")
for key in only:
    camera = {"A": setup_A, "B": setup_B, "C": setup_C}[key]()
    sc.camera = camera
    for lk in looks:
        HK.lighting(lk, sc)
        r.filepath = os.path.join(OUT, f"{key}_{lk}{os.environ.get('TAG', '')}.png"); bpy.ops.render.render(write_still=True)
        print("STILL", key, lk, r.filepath)
