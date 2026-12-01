"""Licensed external 3D assets: download into assets/cache/<name>/ (git-ignored) and import into Blender.
Sources must be CC0 or CC-BY; credits are listed in assets/CREDITS.md (CC-BY requires attribution in the video
description). Fetch: python3 tools/assets.py   (idempotent; prints what it downloaded)."""
import os, sys, json, urllib.request
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); CACHE = os.path.join(ROOT, "assets", "cache")
KHR = "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/{0}/glTF-Binary/{0}.glb"
ASSETS = {  # name: (url, license, author, what it is in the hotel)
    "GlamVelvetSofa": (KHR, "CC-BY-4.0", "Eric Chadwick (Wayfair)", "lobby sofa"),
    "SheenWoodLeatherSofa": (KHR, "CC-BY-4.0 / CC0-1.0", "Eric Chadwick, Fran Calvente", "lobby sofa (leather)"),
    "ChairDamaskPurplegold": (KHR, "CC-BY-4.0", "Eric Chadwick (Wayfair)", "lobby armchair"),
    "SheenChair": (KHR, "CC0-1.0", "Eric Chadwick (Wayfair)", "armchair"),
    "SpecularSilkPouf": (KHR, "CC-BY-4.0", "Eric Chadwick (Wayfair)", "pouf / footstool"),
    "GlassVaseFlowers": (KHR, "CC0-1.0", "Eric Chadwick, Rico Cilliers", "flowers on the reception desk"),
    "DiffuseTransmissionPlant": (KHR, "CC-BY-4.0 / CC0-1.0", "Eric Chadwick, Rico Cilliers", "potted plant"),
    "WaterBottle": (KHR, "CC0-1.0", "Microsoft", "bottle on the desk"),
}
# Poly Haven (polyhaven.com, all CC0): kind model | texture | hdri, what it is in the hotel
PH = {
    "modular_urban_apartments_facade": ("model", "James Ray Cock", "the apartment buildings across the street"),
    "street_lamp_01": ("model", "Poly Haven", "street lamps"),
    "fire_hydrant": ("model", "Poly Haven", "hydrant on the sidewalk"),
    "metal_trash_can": ("model", "Poly Haven", "sidewalk bin"),
    "planter_box_01": ("model", "Poly Haven", "planters by the entrance"),
    "concrete_pavers_02": ("texture", "Poly Haven", "sidewalk pavers"),
    "asphalt_02": ("texture", "Poly Haven", "road"),
    "large_sandstone_blocks_01": ("texture", "Poly Haven", "hotel facade stone"),
    "urban_street_04": ("hdri", "Poly Haven", "sky and outdoor ambient light"),
}
PH_API, PH_RES = "https://api.polyhaven.com/files/", "1k"
_op = urllib.request.build_opener(); _op.addheaders = [("User-Agent", "blender-shorts-asset-fetch/1.0")]
urllib.request.install_opener(_op)                                                   # Poly Haven refuses Python's default agent


def path(name):
    if name in PH:
        d = os.path.join(CACHE, "ph", name); k = PH[name][0]
        return os.path.join(d, f"{name}_{PH_RES}.gltf") if k == "model" else (os.path.join(d, f"{name}_2k.hdr") if k == "hdri" else d)
    return os.path.join(CACHE, name, f"{name}.glb")


def _get(url, p):
    if os.path.exists(p) and os.path.getsize(p) > 0: return 0
    os.makedirs(os.path.dirname(p), exist_ok=True)
    urllib.request.urlretrieve(url, p + ".part"); os.replace(p + ".part", p); return os.path.getsize(p)


def fetch_ph():
    """Poly Haven assets at PH_RES (models: glTF + its textures; textures: diffuse, GL normal, roughness; HDRI: 2k .hdr)."""
    out = []
    for name, (kind, *_) in PH.items():
        files = json.load(urllib.request.urlopen(PH_API + name)); d = os.path.join(CACHE, "ph", name)
        if kind == "model":
            g = files["gltf"][PH_RES]["gltf"]; n = _get(g["url"], path(name))
            for rel, f in g["include"].items(): n += _get(f["url"], os.path.join(d, rel))
        elif kind == "texture":
            n = sum(_get(files[m][PH_RES]["jpg"]["url"], os.path.join(d, f"{m}.jpg")) for m in ("Diffuse", "nor_gl", "Rough"))
        else:
            n = _get(files["hdri"]["2k"]["hdr"]["url"], path(name))
        if n: out.append((name, n))
    return out


def material(name, scale=1.0, tint=(1, 1, 1)):
    """A box-projected PBR material from a Poly Haven texture (no UVs needed): `scale` metres per texture tile."""
    import bpy
    m = bpy.data.materials.get(f"PH_{name}")
    if m: return m
    m = bpy.data.materials.new(f"PH_{name}"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N["Principled BSDF"]; tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / scale,) * 3
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(m_, cs):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(path(name), f"{m_}.jpg"), check_existing=True)
        t.image.colorspace_settings.name = cs; t.projection = "BOX"; t.projection_blend = 0.25; Lk.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
    d = img("Diffuse", "sRGB"); mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
    Lk.new(d.outputs["Color"], mix.inputs["A"]); mix.inputs["B"].default_value = (*tint, 1); Lk.new(mix.outputs["Result"], b.inputs["Base Color"])
    Lk.new(img("Rough", "Non-Color").outputs["Color"], b.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); Lk.new(img("nor_gl", "Non-Color").outputs["Color"], nm.inputs["Color"]); Lk.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def fetch():
    out = []
    for name, (url, *_ ) in ASSETS.items():
        p = path(name)
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(url.format(name), p + ".part"); os.replace(p + ".part", p); out.append((name, os.path.getsize(p)))
    with open(os.path.join(ROOT, "assets", "CREDITS.md"), "w") as f:
        f.write("# 3D asset credits\n\nFrom the Khronos glTF-Sample-Assets repository (github.com/KhronosGroup/glTF-Sample-Assets).\n"
                "CC-BY assets need this attribution wherever the video is published.\n\n| asset | license | author | used as |\n|---|---|---|---|\n")
        for name, (_, lic, who, use) in ASSETS.items(): f.write(f"| {name} | {lic} | {who} | {use} |\n")
        f.write("\nFrom Poly Haven (polyhaven.com), CC0 - no attribution required, credited anyway.\n\n| asset | kind | author | used as |\n|---|---|---|---|\n")
        for name, (kind, who, use) in PH.items(): f.write(f"| {name} | {kind} | {who} | {use} |\n")
    return out + fetch_ph()


_LOADED = {}


def place(name, loc, rot_z=0.0, scale=1.0, coll=None, height=None):
    """Import a cached asset once (glTF), then place linked copies. height: rescale so it is that tall (m).
    Returns the root empty of this instance."""
    import bpy, math
    from mathutils import Vector
    if name not in _LOADED:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path(name))   # glb (Khronos) or gltf + textures (Poly Haven)
        objs = [o for o in bpy.data.objects if o not in before]
        tmpl = bpy.data.collections.new(f"ASSET_{name}")
        for o in objs:
            for c in list(o.users_collection): c.objects.unlink(o)
            tmpl.objects.link(o)
        meshes = [o for o in objs if o.type == "MESH"]
        bpy.context.view_layer.update()
        zs = [(o.matrix_world @ Vector(v)).z for o in meshes for v in o.bound_box]
        _LOADED[name] = (tmpl, max(zs) - min(zs), min(zs))
    tmpl, h, z0 = _LOADED[name]
    s = scale * (height / h if height else 1.0)
    e = bpy.data.objects.new(f"AST_{name}", None); (coll or bpy.context.scene.collection).objects.link(e)
    e.instance_type = "COLLECTION"; e.instance_collection = tmpl
    e.location = (loc[0], loc[1], loc[2] - z0 * s); e.rotation_euler = (0, 0, math.radians(rot_z)); e.scale = (s, s, s)
    return e


if __name__ == "__main__":
    got = fetch(); print("downloaded:", got or "nothing new"); print("cache:", sorted(os.listdir(CACHE)))
