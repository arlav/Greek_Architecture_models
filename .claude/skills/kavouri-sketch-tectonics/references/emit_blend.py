"""Blender emitter.  Blender -b --python emit_blend.py -- parts.json out.blend [render_dir]
One collection per grammar class; every object carries zk_* custom properties (rule, group, confidence, parameters)."""
import sys, json, math, os
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
data = json.load(open(argv[0])); out = argv[1]; rdir = argv[2] if len(argv) > 2 else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_cams as C

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

MATS = {  # name: (rgba, roughness, metallic, alpha)
    "concrete": ((0.62, 0.61, 0.58, 1), 0.85, 0, 1), "concrete_dark": ((0.40, 0.39, 0.37, 1), 0.9, 0, 1),
    "concrete_board": ((0.70, 0.69, 0.65, 1), 0.8, 0, 1), "steel": ((0.07, 0.08, 0.09, 1), 0.45, 0.8, 1),
    "steel_plate": ((0.46, 0.48, 0.47, 1), 0.55, 0.3, 1), "timber": ((0.55, 0.36, 0.20, 1), 0.7, 0, 1),
    "glass": ((0.55, 0.75, 0.85, 1), 0.05, 0, 0.25), "wall_white": ((0.86, 0.85, 0.80, 1), 0.9, 0, 1),
    "terrain": ((0.52, 0.50, 0.38, 1), 1.0, 0, 1)}
mats = {}
for k, (c, r, m, a) in MATS.items():
    mt = bpy.data.materials.new(k); mt.use_nodes = True; b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = m
    if a < 1: b.inputs["Alpha"].default_value = a
    mats[k] = mt
# terrain: contour bands every 0.5 m (object-space Z)
t = mats["terrain"].node_tree; N, L = t.nodes, t.links
tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); mo = N.new("ShaderNodeMath"); mo.operation = "PINGPONG"; mo.inputs[1].default_value = 0.5
mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.22; mr.inputs[2].default_value = 0.28; mr.inputs[3].default_value = 0.0; mr.inputs[4].default_value = 1.0
mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.36, 0.38, 0.28, 1); mx.inputs[7].default_value = (0.50, 0.48, 0.36, 1)
L.new(tc.outputs["Object"], sp.inputs[0]); L.new(sp.outputs["Z"], mo.inputs[0]); L.new(mo.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], mx.inputs[0])
L.new(mx.outputs[2], N["Principled BSDF"].inputs["Base Color"])

colls = {}
def coll(name):
    if name not in colls:
        c = bpy.data.collections.new(name); sc.collection.children.link(c); colls[name] = c
    return colls[name]

for p in data["parts"]:
    me = bpy.data.meshes.new(p["name"]); me.from_pydata([tuple(v) for v in p["V"]], [], [tuple(f) for f in p["F"]]); me.update()
    ob = bpy.data.objects.new(p["name"], me); coll(p["group"]).objects.link(ob)
    ob.data.materials.append(mats[p["mat"]])
    for poly in me.polygons: poly.use_smooth = False
    ob["zk_status"] = "AI-generated concept"; ob["zk_ifc_class"] = p["cls"]; ob["zk_rule"] = p["rule"]; ob["zk_confidence"] = p["tag"]
    for k, v in p["props"].items():
        if isinstance(v, (int, float, str)): ob["zk_" + k] = v
    if p["group"] == "50 Context": ob.display_type = "TEXTURED"
sc["zk_status"] = "AI-generated concept"; sc["zk_note"] = "AI-generated concept (Claude) interpreting a 1959 Zenetos sketch; not a documented design, dimensions assumed."
for k, v in data["metrics"].items():
    if isinstance(v, (int, float)): sc[f"zk_metric_{k}"] = v

# world + light
w = bpy.data.worlds.new("W"); w.use_nodes = True; sc.world = w
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.80, 0.86, 0.94, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(3)
so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(52), 0, math.radians(C.SUN_AZ))

def cam(name, loc, target, lens=35, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return co
cams = [cam(n, l, t, **k) for n, l, t, k in C.CAMERAS]
sc.camera = cams[0]
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
sc.render.engine = "CYCLES"; sc.cycles.samples = int(os.environ.get("SAMPLES", 32)); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"
bpy.ops.wm.save_as_mainfile(filepath=out)
if rdir:
    os.makedirs(rdir, exist_ok=True)
    for co in cams:
        sc.camera = co; sc.render.filepath = os.path.join(rdir, co.name.replace(" ", "_") + ".png")
        bpy.ops.render.render(write_still=True); print("rendered", co.name)
