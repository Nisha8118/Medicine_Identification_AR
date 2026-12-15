"""
Blender Scene Setup Script — Organizes all 5 independent medicines into Blender Collections
and saves cleanly separated Tablet-only and Strip-only .blend scenes for every medicine:
  - <med>_tablet.blend  (ONLY <MED>_TABLET visible; strips kept hidden in collection)
  - <med>_strip.blend   (ONLY <MED>_STRIP_FRONT & <MED>_STRIP_BACK visible; loose tablet hidden)
  - tablet_scene.blend  (All 5 collections, ONLY individual tablets visible)
  - strip_scene.blend   (All 5 collections, ONLY blister strips visible)
  - all_medicines_scene.blend (Master 5-collection file)
"""
import math
import os
import sys
import bpy
import mathutils

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm

MEDICINE_KEYS = ["acemiz", "meftal", "melecobalamine", "montair", "zincovit"]


def setup_world():
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.06, 0.09, 0.14, 1.0)
        bg.inputs["Strength"].default_value = 1.2


def add_studio_lights(ground_z=-3.1):
    col = bpy.data.collections.get("STUDIO_LIGHTING")
    if col is None:
        col = bpy.data.collections.new("STUDIO_LIGHTING")
        bpy.context.scene.collection.children.link(col)

    def link_only(obj):
        ctm.link_to_collection(obj, col)

    bpy.ops.object.light_add(type='AREA', location=(5.0, -7.0, 7.0))
    key = bpy.context.active_object
    key.name = "Key_Light"
    key.data.energy = 1600
    key.data.size = 6.0
    key.rotation_euler = (math.radians(52), 0, math.radians(32))
    link_only(key)

    bpy.ops.object.light_add(type='AREA', location=(-6.0, -5.0, 4.0))
    fill = bpy.context.active_object
    fill.name = "Fill_Light"
    fill.data.energy = 700
    fill.data.size = 6.0
    fill.data.color = (0.92, 0.96, 1.0)
    fill.rotation_euler = (math.radians(48), 0, math.radians(-45))
    link_only(fill)

    bpy.ops.object.light_add(type='AREA', location=(0.0, 8.0, 5.0))
    back_light = bpy.context.active_object
    back_light.name = "Back_Foil_Light"
    back_light.data.energy = 1200
    back_light.data.size = 8.0
    back_light.rotation_euler = (math.radians(-50), 0, math.radians(180))
    link_only(back_light)

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, ground_z))
    plane = bpy.context.active_object
    plane.name = "Studio_Ground"
    mat = bpy.data.materials.new("Ground_Mat")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.12, 0.14, 0.18, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.85
    plane.data.materials.append(mat)
    link_only(plane)
    return col


def frame_camera(objects, dist_factor=1.6, pitch_offset=0.25, studio_col=None):
    mn = mathutils.Vector((1e9, 1e9, 1e9))
    mx = mathutils.Vector((-1e9, -1e9, -1e9))
    for obj in objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        for c in obj.bound_box:
            wc = obj.matrix_world @ mathutils.Vector(c)
            mn = mathutils.Vector(map(min, zip(mn, wc)))
            mx = mathutils.Vector(map(max, zip(mx, wc)))
    center = (mn + mx) * 0.5
    size = max((mx - mn).length, 1.0)
    d = size * dist_factor
    loc = mathutils.Vector((center.x + d * 0.12, center.y - d * 0.95, center.z + d * pitch_offset))
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.active_object
    cam.name = "Studio_Camera"
    cam.rotation_euler = (center - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 45
    bpy.context.scene.camera = cam
    if studio_col:
        ctm.link_to_collection(cam, studio_col)


def set_render():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080


def save_scene(blend_path):
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"  [OK] Saved -> {os.path.basename(blend_path)}")


def set_visible(obj, visible):
    obj.hide_set(not visible)
    obj.hide_viewport = not visible
    obj.hide_render = not visible


def build_per_medicine_separated_scenes(key):
    spec = ctm.MEDICINES[key]

    # 1. TABLET-ONLY scene (<key>_tablet.blend): ONLY individual tablet visible
    ctm.clear_scene()
    setup_world()
    studio_col = add_studio_lights(ground_z=-1.1)
    tab_obj, front_obj, back_obj = ctm.build_medicine_collection(key, spec, base_x=0.0)
    tab_obj.location = (0.0, 0.0, 0.0)
    tab_obj.rotation_euler = (math.radians(22), 0.0, 0.0)
    set_visible(tab_obj, True)
    set_visible(front_obj, False)
    set_visible(back_obj, False)
    frame_camera([tab_obj], dist_factor=1.9, pitch_offset=0.38, studio_col=studio_col)
    set_render()
    save_scene(os.path.join(SCRIPT_DIR, f"{key}_tablet.blend"))

    # 2. STRIP-ONLY scene (<key>_strip.blend): ONLY blister strip visible
    ctm.clear_scene()
    setup_world()
    studio_col = add_studio_lights(ground_z=-3.1)
    tab_obj, front_obj, back_obj = ctm.build_medicine_collection(key, spec, base_x=0.0)
    set_visible(tab_obj, False)
    set_visible(front_obj, True)
    set_visible(back_obj, True)
    frame_camera([front_obj, back_obj], dist_factor=1.35, pitch_offset=0.22, studio_col=studio_col)
    set_render()
    save_scene(os.path.join(SCRIPT_DIR, f"{key}_strip.blend"))


def build_all_collections_scene(mode, blend_filename):
    """
    Creates a 5-collection Blender scene:
      mode='tablet': ONLY all 5 individual tablets visible (strips hidden in collection)
      mode='strip' : ONLY all 5 blister strips visible (loose tablets hidden in collection)
      mode='master': all 5 tablets & strips side-by-side
    """
    print(f"\nBuilding 5-collection scene ({mode}) -> {blend_filename} ...")
    ctm.clear_scene()
    setup_world()
    studio_col = add_studio_lights(ground_z=-1.2 if mode == "tablet" else -3.2)

    x_positions = [-17.0, -8.5, 0.0, 8.5, 17.0]
    focus_objs = []

    for idx, key in enumerate(MEDICINE_KEYS):
        spec = ctm.MEDICINES[key]
        bx = x_positions[idx]
        tab_obj, front_obj, back_obj = ctm.build_medicine_collection(key, spec, base_x=bx)

        if mode == "tablet":
            tab_obj.location = ((idx - 2) * 3.0, 0.0, 0.0)
            tab_obj.rotation_euler = (math.radians(24), 0.0, 0.0)
            set_visible(tab_obj, True)
            set_visible(front_obj, False)
            set_visible(back_obj, False)
            focus_objs.append(tab_obj)
        elif mode == "strip":
            set_visible(tab_obj, False)
            set_visible(front_obj, True)
            set_visible(back_obj, True)
            focus_objs.extend([front_obj, back_obj])
        else:
            tab_obj.location = (bx - 2.6, -1.5, -1.6)
            tab_obj.rotation_euler = (math.radians(22), 0.0, 0.0)
            set_visible(tab_obj, True)
            set_visible(front_obj, True)
            set_visible(back_obj, True)
            focus_objs.extend([tab_obj, front_obj, back_obj])

    dist = 1.05 if mode == "tablet" else 0.72
    pitch = 0.35 if mode == "tablet" else 0.25
    frame_camera(focus_objs, dist_factor=dist, pitch_offset=pitch, studio_col=studio_col)
    set_render()
    save_scene(os.path.join(SCRIPT_DIR, blend_filename))


def main():
    for key in MEDICINE_KEYS:
        build_per_medicine_separated_scenes(key)

    build_all_collections_scene("master", "all_medicines_scene.blend")
    build_all_collections_scene("tablet", "tablet_scene.blend")
    build_all_collections_scene("strip",  "strip_scene.blend")
    print("\n=== ALL SEPARATED BLENDER SCENES SAVED ===")


if __name__ == "__main__":
    main()
