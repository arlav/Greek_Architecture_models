"""Open the generated IFC in Bonsai (headless Blender), save it back through Bonsai, add a camera rig, save .blend."""
import sys, os, time, math
# Run inside the desktop Blender (5.x) that has the Bonsai extension installed:
#   Blender -b --python bonsai_project.py -- src.ifc out.ifc out.blend [--render dir [camera-name-fragments...]]
# (bonsai_boot.py is only needed when using the pip `bpy` module instead)
import bpy
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
sys.argv = [sys.argv[0]] + ARGV
src, ifc_out, blend_out = sys.argv[1:4]
t = time.time()
import bonsai.tool as tool
print("bonsai on", round(time.time() - t, 1))

# clean default scene, save the (empty) .blend first so the IFC link can be stored relative to it
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
import shutil
if os.path.abspath(src) != os.path.abspath(ifc_out):
    shutil.copy(src, ifc_out)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend_out))
bpy.ops.bim.load_project(filepath=os.path.abspath(ifc_out), use_relative_path=True, should_start_fresh_session=False)
f = tool.Ifc.get()
print("loaded", f.schema, "objects:", len(bpy.data.objects), round(time.time() - t, 1))

# save through Bonsai; store the IFC link relative to the .blend so the pair can be moved together
tool.Project.get_project_props().use_relative_project_path = True
tool.Ifc.set_path(os.path.basename(ifc_out))
bpy.ops.bim.save_project(filepath=os.path.abspath(ifc_out), use_relative_path=True)
print("bonsai saved ifc:", ifc_out, os.path.getsize(ifc_out))

# presentation rig (plain Blender objects, not IFC)
scene = bpy.context.scene
coll = bpy.data.collections.new("Presentation (not IFC)")
scene.collection.children.link(coll)

def look_at(ob, target):
    from mathutils import Vector
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

def add_cam(name, loc, target, lens=35, ortho=None):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.clip_end = 2000
    if ortho:
        cam.type = "ORTHO"; cam.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cam)
    coll.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob

# model frame: +X towards Leoforos Stratou (ENE), +Y towards 3is Septemvriou (NNW)
add_cam("Cam - axo match (from +u, as sheet SX1)", (95, 8, 95), (0, 0, 0), 38)
c1 = add_cam("Cam - aerial from Stratou (east)", (120, 35, 70), (2, 0, 2), 32)
add_cam("Cam - aerial from south-west", (-95, -105, 75), (2, -2, 2), 32)
add_cam("Cam - entrance court", (33.0, 22.0, 1.65), (16.0, 4.0, 3.4), 22)
add_cam("Cam - Stratou facade", (62, -20, 3.0), (36, 6, 4.5), 30)
add_cam("Cam - plan (top)", (2, 0, 200), (2, 0, 0), 35, ortho=128)
add_cam("Cam - Room 7 interior", (27.6, -31.6, 3.75), (36.5, -6.0, 6.2), 18)
# cameras matched to the Google Maps 3-D reference views (references/g3d_cameras.json): same position, heading, tilt, 35 deg FOV
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import g3d_camera
    for key, e in g3d_camera.load().items():
        loc, tgt, lens = g3d_camera.cam_from_g3d(e)
        cam_ob = add_cam("G3D " + key.replace("g3d_", "").replace(".png", ""), loc, tgt, lens)
        cam_ob.data.sensor_fit = "VERTICAL"; cam_ob.data.sensor_height = 24.0
except Exception as ex:
    print("g3d cameras skipped:", ex)
scene.camera = c1

sun = bpy.data.lights.new("Sun", "SUN")
sun.energy = 3.2
sun.angle = math.radians(1.5)
sob = bpy.data.objects.new("Sun", sun)
coll.objects.link(sob)
# afternoon sun from the south-west in true-north terms; model frame is rotated 29 deg
sob.rotation_euler = (math.radians(52), 0, math.radians(-29 + 220))

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.62, 0.74, 0.92, 1.0)
    bg.inputs[1].default_value = 0.55

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.unit_settings.system = "METRIC"

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(blend_out), relative_remap=True)
print("saved blend:", blend_out, os.path.getsize(blend_out), round(time.time() - t, 1))
print("BIM ifc link:", scene.BIMProperties.ifc_file)

mats = {m.name: (m.use_nodes, tuple(round(c, 2) for c in m.diffuse_color)) for m in bpy.data.materials}
print("materials:", mats)
if "--render" in sys.argv:
    out_dir = sys.argv[sys.argv.index("--render") + 1]
    os.makedirs(out_dir, exist_ok=True)
    cams = [o for o in bpy.data.objects if o.type == "CAMERA"]
    only = sys.argv[sys.argv.index("--render") + 2:] if len(sys.argv) > sys.argv.index("--render") + 2 else None
    # hide spaces / openings for rendering
    for o in bpy.data.objects:
        el = tool.Ifc.get_entity(o)
        if el and (el.is_a("IfcSpace") or el.is_a("IfcOpeningElement")):
            o.hide_render = True
    scene.cycles.samples = int(os.environ.get("SAMPLES", "32"))
    scene.render.resolution_percentage = int(os.environ.get("PCT", "100"))
    for cam in cams:
        if only and not any(k in cam.name for k in only):
            continue
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = (1280, 720) if cam.name.startswith("G3D") else (1600, 1000)
        scene.view_settings.exposure = 2.2 if "interior" in cam.name else 0.0
        scene.render.filepath = os.path.join(out_dir, cam.name.replace(" ", "_").replace("(", "").replace(")", "") + ".png")
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("rendered", cam.name, round(time.time() - t1, 1), "s")
