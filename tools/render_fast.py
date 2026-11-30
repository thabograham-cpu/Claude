"""Faster production render for CPU EEVEE: render_range.py with ray tracing off and shadows only on the key
lights (CPU EEVEE pays per shadowed light). FAST_KEEP: comma list of light-name fragments that keep shadows.
  FS=1 FE=100 $PY bl.py run render_fast.py --blend scene.blend"""
import os, runpy, bpy
sc = bpy.context.scene; ee = sc.eevee
ee.use_raytracing = False
keep = os.environ.get("FAST_KEEP", "chandelier,window1,pendant_+0.0,stair").split(",")
for o in sc.objects:
    if o.type == "LIGHT" and o.data.type != "SUN":
        o.data.use_shadow = any(k in o.name for k in keep)
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_range.py"))
