"""Boot Blender (bpy module) with the Bonsai add-on enabled, headless."""
import os, sys
os.environ.setdefault("BLENDER_USER_SCRIPTS", "/home/claude/blender_user/scripts")
import bpy, _bpy, addon_utils, _bpy_restrict_state as _R

ADDONS = "/home/claude/blender_user/scripts/addons"
if ADDONS not in sys.path:
    sys.path.insert(0, ADDONS)

def enable_bonsai():
    # Emulate Blender's GUI start-up, where add-ons register under a restricted context
    with _R.RestrictBlend():
        saved = (bpy.context, bpy.data)
        bpy.context, bpy.data = _R._bpy.context, _R._bpy.data
        try:
            mod = addon_utils.enable("bonsai", default_set=True, persistent=True)
        finally:
            bpy.context, bpy.data = saved
    if mod is None or not hasattr(bpy.ops.bim, "create_project"):
        raise RuntimeError("Bonsai failed to register")
    return mod
