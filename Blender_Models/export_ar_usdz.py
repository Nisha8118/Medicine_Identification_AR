"""
Export realistic Apple AR Quick Look (.usdz) models for all 5 medicines
(individual tablets and complete blister strips) directly from the finalized
Blender-exported GLB files in Frontend/models/.

Each USDZ is normalized cleanly so:
  - Its base sits flush on Y = 0 (real-world table surface in Quick Look)
  - Its physical width matches realistic showcase scale (~8 cm tablet, ~14 cm strip)
  - Embedded foil textures and PBR materials are preserved and mobile-sized (<= 1024 px)
"""

import os
import zipfile
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODELS_DIR = os.path.join(ROOT, "Frontend", "models")
USDZ_DIR = os.path.join(MODELS_DIR, "usdz")
os.makedirs(USDZ_DIR, exist_ok=True)

TARGETS = [
    ("acemiz_tablet.glb",         "acemiz_tablet.usdz",         0.08, "tablet"),
    ("acemiz_strip.glb",          "acemiz_strip.usdz",          0.14, "strip"),
    ("meftal_tablet.glb",         "meftal_tablet.usdz",         0.08, "tablet"),
    ("meftal_strip.glb",          "meftal_strip.usdz",          0.14, "strip"),
    ("melecobalamine_tablet.glb", "melecobalamine_tablet.usdz", 0.08, "tablet"),
    ("melecobalamine_strip.glb",  "melecobalamine_strip.usdz",  0.14, "strip"),
    ("montair_tablet.glb",        "montair_tablet.usdz",        0.08, "tablet"),
    ("montair_strip.glb",         "montair_strip.usdz",         0.14, "strip"),
    ("zincovit_tablet.glb",       "zincovit_tablet.usdz",       0.08, "tablet"),
    ("zincovit_strip.glb",        "zincovit_strip.usdz",        0.14, "strip"),
]


def world_bounds(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    found = False
    for obj in objs:
        if obj.type != "MESH":
            continue
        found = True
        mat = obj.matrix_world
        for corner in obj.bound_box:
            wc = mat @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    if not found:
        return Vector((0, 0, 0)), Vector((0.08, 0.08, 0.08))
    return mins, maxs


def convert_one(glb_name, usdz_name, target_max_dim, kind):
    glb_path = os.path.join(MODELS_DIR, glb_name)
    usdz_path = os.path.join(USDZ_DIR, usdz_name)
    if not os.path.exists(glb_path):
        raise FileNotFoundError(glb_path)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)

    roots = [o for o in bpy.context.scene.objects if o.parent is None]
    wrapper = bpy.data.objects.new("AR_Root", None)
    bpy.context.scene.collection.objects.link(wrapper)
    for r in roots:
        r.parent = wrapper

    # Lay blister strips flat on the table (Blender Z-up) for Quick Look surface placement
    if kind == "strip":
        wrapper.rotation_euler = (-1.5707963, 0.0, 0.0)
    bpy.context.view_layer.update()

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    mins, maxs = world_bounds(meshes)
    size = maxs - mins
    max_span = max(size.x, size.y, size.z, 1e-4)
    s = target_max_dim / max_span
    wrapper.scale = (s, s, s)
    bpy.context.view_layer.update()

    mins, maxs = world_bounds(meshes)
    center_xy = Vector(((mins.x + maxs.x) * 0.5, (mins.y + maxs.y) * 0.5, 0.0))
    wrapper.location.x -= center_xy.x
    wrapper.location.y -= center_xy.y
    wrapper.location.z -= mins.z  # Rest flush on Z = 0 floor
    bpy.context.view_layer.update()

    bpy.ops.wm.usd_export(
        filepath=usdz_path,
        export_materials=True,
        generate_preview_surface=True,
        usdz_downscale_size="1024",
    )

    with zipfile.ZipFile(usdz_path, "r") as zf:
        entries = zf.namelist()
    kb = os.path.getsize(usdz_path) / 1024.0
    print(f"[OK] {usdz_name}: {kb:.1f} KB, entries={entries}")


def main():
    for glb_name, usdz_name, target_dim, kind in TARGETS:
        convert_one(glb_name, usdz_name, target_dim, kind)
    print(f"Exported {len(TARGETS)} USDZ files to {USDZ_DIR}")


if __name__ == "__main__":
    main()
