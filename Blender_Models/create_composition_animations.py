r"""
Blender 5.2 LTS — 3D Tablet Composition Explorer Animations (All 5 Medicines)

Generates separate educational exploded-view composition .blend files and unified animated GLBs:
  Animations/Acemiz/Blender/Acemiz_Composition.blend
  Animations/Meftal_250_DT/Blender/Meftal_250_DT_Composition.blend
  Animations/Melecobalamine/Blender/Melecobalamine_Composition.blend
  Animations/Montair/Blender/Montair_Composition.blend
  Animations/Zincovit/Blender/Zincovit_Composition.blend

And corresponding GLBs in Animations/<Folder>/GLB/<Name>_Composition.glb.

Educational visualization disclaimer:
  Uses clearly labelled exploded-view layers (Outer Coating / Shell, Active Ingredient Section,
  and Inactive Excipients Carrier) without fabricating microscopic chemical structures.

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_composition_animations.py
"""

import math
import os
import sys
import bpy
import bmesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR   = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
GALLERY_ROOT = os.path.join(ROOT_DIR, "Animations")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga

FPS = 30
FRAME_START = 1
FRAME_END   = 300

COMPOSITION_SPECS = [
    {
        "key": "acemiz",
        "folder": "Acemiz",
        "file_prefix": "Acemiz",
        "active_label": "ACTIVE: Aceclofenac 100mg + Paracetamol 325mg*",
        "coating_label": "COATING: Film Coat (Sunset Yellow FCF, TiO2 IP)",
        "excipient_label": "EXCIPIENTS (q.s.): Inactive Tablet Matrix & Binders",
        "active_hex": 0x06B6D4,
        "excipient_hex": 0xE2D5BE,
        "two_actives": True,
    },
    {
        "key": "meftal",
        "folder": "Meftal_250_DT",
        "file_prefix": "Meftal_250_DT",
        "active_label": "ACTIVE: Mefenamic Acid IP (250 mg)",
        "coating_label": "SURFACE: Dispersible Uncoated (Tartrazine)",
        "excipient_label": "EXCIPIENTS (q.s.): Sweeteners, Flavours & Matrix",
        "active_hex": 0x0EA5E9,
        "excipient_hex": 0xEDE5CF,
        "two_actives": False,
    },
    {
        "key": "melecobalamine",
        "folder": "Melecobalamine",
        "file_prefix": "Melecobalamine",
        "active_label": "ACTIVE: Mecobalamin IP (500 mcg Vit B12)",
        "coating_label": "COATING: Sugar Coat (Titanium Dioxide IP)",
        "excipient_label": "EXCIPIENTS (q.s.): Sugar-Coat & Tablet Base",
        "active_hex": 0xEC4899,
        "excipient_hex": 0xF1E8DC,
        "two_actives": False,
    },
    {
        "key": "montair",
        "folder": "Montair",
        "file_prefix": "Montair",
        "active_label": "ACTIVE: Montelukast 10mg + Levocetirizine 5mg",
        "coating_label": "BILAYER TINT: Yellow & Red Oxide of Iron",
        "excipient_label": "EXCIPIENTS (q.s.): Uncoated Bilayered Matrix",
        "active_hex": 0x38BDF8,
        "excipient_hex": 0xF0EBE3,
        "two_actives": True,
    },
    {
        "key": "zincovit",
        "folder": "Zincovit",
        "file_prefix": "Zincovit",
        "active_label": "ACTIVE: 12 Vitamins + 7 Minerals + Grape Seed 50mg",
        "coating_label": "COAT: Glazing (901/903), Colours (171, 124)",
        "excipient_label": "EXCIPIENTS: Sugar, Lactose, Starch, Carriers",
        "active_hex": 0x22C55E,
        "excipient_hex": 0xE7DFC8,
        "two_actives": True,
    },
]


def build_horizontal_z_half(name, spec, scale, keep_side, mats):
    """Slices tablet geometry horizontally at Z=0 into upper/lower shell halves."""
    raw = ctm.build_tablet_mesh(name + "_raw", spec, scale=scale)
    if len(mats) > 1:
        ca.assign_tablet_materials(raw, mats, spec["is_bilayer"])
    else:
        raw.materials.append(mats[0])

    bm = bmesh.new()
    bm.from_mesh(raw)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    clear_outer = (keep_side == "bottom")
    clear_inner = (keep_side == "top")
    bmesh.ops.bisect_plane(
        bm, geom=geom, plane_co=(0.0, 0.0, 0.0), plane_no=(0.0, 0.0, 1.0),
        clear_outer=clear_outer, clear_inner=clear_inner,
    )
    boundary = [e for e in bm.edges if e.is_boundary]
    created = []
    if boundary:
        res = bmesh.ops.contextual_create(bm, geom=boundary)
        created = res.get("faces", [])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in created:
        f.smooth = False

    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(mesh)
    bm.free()
    bpy.data.meshes.remove(raw)
    for m in mats:
        mesh.materials.append(m)
    mesh.update()
    return mesh


def make_component_material(name, hex_col, roughness=0.35, metallic=0.08, emit_strength=0.15):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgb = ctm.hex_to_linear_rgb(hex_col)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def create_floating_label(name, text_str, col, hex_col, align='LEFT', size=0.16):
    bpy.ops.object.text_add(location=(0.0, 0.0, 0.0))
    txt = bpy.context.active_object
    txt.data.body = text_str
    txt.data.align_x = align
    txt.data.align_y = 'CENTER'
    txt.data.size = size
    txt.data.resolution_u = 3
    txt.data.extrude = 0.008
    txt.data.bevel_depth = 0.0
    txt.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.select_all(action='DESELECT')
    txt.select_set(True)
    bpy.context.view_layer.objects.active = txt
    bpy.ops.object.convert(target='MESH')
    mesh_obj = bpy.context.active_object
    mesh_obj.name = name

    mat = make_component_material(name + "_Mat", hex_col, roughness=0.25, metallic=0.25, emit_strength=0.85)
    mesh_obj.data.materials.append(mat)
    ctm.link_to_collection(mesh_obj, col)
    return mesh_obj, mat


def create_leader_line(name, p1, p2, col, hex_col):
    """Creates a thin 3D connecting rod mesh between p1 and p2."""
    import mathutils
    v1 = mathutils.Vector(p1)
    v2 = mathutils.Vector(p2)
    diff = v2 - v1
    dist = max(diff.length, 0.001)
    mid = (v1 + v2) * 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.014, depth=dist, location=mid)
    rod = bpy.context.active_object
    rod.name = name
    rod.rotation_euler = diff.to_track_quat('Z', 'Y').to_euler()
    mat = make_component_material(name + "_Mat", hex_col, roughness=0.3, metallic=0.5, emit_strength=0.55)
    rod.data.materials.append(mat)
    ctm.link_to_collection(rod, col)
    return rod, mat


def build_composition_scene(cfg):
    key = cfg["key"]
    spec = ctm.MEDICINES[key]
    pfx = spec["prefix"]
    folder = cfg["folder"]
    short = cfg["file_prefix"]

    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)

    ctm.clear_scene()
    cga.configure_eevee(FRAME_START, FRAME_END)
    _, cam, cam_target, _, _, _, _ = cga.build_base_studio(ground_z=-2.15, bg_strength=1.05)
    col = ctm.get_or_create_collection(spec["collection"])

    # Root empty for 360 rotation and inspection
    comp_root = ca.create_empty(f"{pfx}_COMP_ROOT", col, (0.0, 0.0, 0.0))

    # 1. Exact outer tablet shell split into Top & Bottom Coating Layers
    outer_mats = ca.create_medicine_tablet_materials(spec)
    top_coat = bpy.data.objects.new(
        f"{pfx}_COMP_COATING_TOP",
        build_horizontal_z_half(f"{pfx}_COAT_TOP", spec, 1.08, "top", outer_mats),
    )
    bot_coat = bpy.data.objects.new(
        f"{pfx}_COMP_COATING_BOT",
        build_horizontal_z_half(f"{pfx}_COAT_BOT", spec, 1.08, "bottom", outer_mats),
    )
    top_coat.parent = comp_root
    bot_coat.parent = comp_root
    ctm.link_to_collection(top_coat, col)
    ctm.link_to_collection(bot_coat, col)

    # 2. Inner Educational Exploded Layers (sized cleanly to fit inside closed shell when reassembled)
    g = spec["geom"]
    core_w = min(g["length"], g["width"]) * 0.44
    thick_s = g["thickness"] * 0.22

    # 2A. Active Pharmaceutical Ingredient Module (highlighted distinctly)
    act_mat = make_component_material(
        f"{pfx}_ActiveAPI_Mat", cfg["active_hex"], roughness=0.22, metallic=0.18, emit_strength=0.25,
    )
    if cfg["two_actives"]:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=core_w * 0.42, location=(0, 0, 0))
        act_a = bpy.context.active_object
        act_a.name = f"{pfx}_COMP_ACTIVE_PRIMARY"
        act_a.data.materials.append(act_mat)
        act_a.parent = comp_root
        ctm.link_to_collection(act_a, col)

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=core_w * 0.38, location=(0, 0, 0))
        act_b = bpy.context.active_object
        act_b.name = f"{pfx}_COMP_ACTIVE_SECONDARY"
        act_b.data.materials.append(act_mat)
        act_b.parent = comp_root
        ctm.link_to_collection(act_b, col)
        active_objs = [act_a, act_b]
    else:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=core_w * 0.50, location=(0, 0, 0))
        act_a = bpy.context.active_object
        act_a.name = f"{pfx}_COMP_ACTIVE_PRIMARY"
        act_a.data.materials.append(act_mat)
        act_a.parent = comp_root
        ctm.link_to_collection(act_a, col)
        active_objs = [act_a]

    # 2B. Inactive Excipient Carrier Disc (smaller compressed core inside tablet shell)
    exc_mat = make_component_material(
        f"{pfx}_Excipient_Mat", cfg["excipient_hex"], roughness=0.78, metallic=0.0, emit_strength=0.05,
    )
    exc_mesh = ctm.build_tablet_mesh(f"{pfx}_COMP_EXCIPIENTS", spec, scale=0.68)
    exc_mesh.materials.append(exc_mat)
    exc_obj = bpy.data.objects.new(f"{pfx}_COMP_EXCIPIENTS", exc_mesh)
    exc_obj.parent = comp_root
    ctm.link_to_collection(exc_obj, col)

    # 3. Floating Educational Labels & Connecting Leader Lines
    lbl_title, mat_title = create_floating_label(
        f"{pfx}_LABEL_TITLE", f"{spec['label'].upper()} — ILLUSTRATIVE COMPOSITION", col, 0xF8FAFC, align='CENTER', size=0.19,
    )
    lbl_coat, mat_coat = create_floating_label(
        f"{pfx}_LABEL_COATING", cfg["coating_label"], col, 0xFBBF24, align='LEFT', size=0.15,
    )
    lbl_act, mat_act = create_floating_label(
        f"{pfx}_LABEL_ACTIVE", cfg["active_label"], col, cfg["active_hex"], align='LEFT', size=0.15,
    )
    lbl_exc, mat_exc = create_floating_label(
        f"{pfx}_LABEL_EXCIPIENTS", cfg["excipient_label"], col, 0xCBD5E1, align='LEFT', size=0.15,
    )

    line_coat, _ = create_leader_line(f"{pfx}_LINE_COATING",    (0.45, 0.0, 0.88), (1.05, 0.0, 1.05), col, 0xFBBF24)
    line_act,  _ = create_leader_line(f"{pfx}_LINE_ACTIVE",     (0.35, 0.0, 0.34), (1.05, 0.0, 0.42), col, cfg["active_hex"])
    line_exc,  _ = create_leader_line(f"{pfx}_LINE_EXCIPIENTS", (0.45, 0.0, -0.24), (1.05, 0.0, -0.26), col, 0xCBD5E1)

    callout_objs = [
        (lbl_title, (1.65, -0.05, 1.56)),
        (lbl_coat,  (1.10, 0.0, 1.05)),
        (lbl_act,   (1.10, 0.0, 0.42)),
        (lbl_exc,   (1.10, 0.0, -0.26)),
        (line_coat, line_coat.location[:]),
        (line_act,  line_act.location[:]),
        (line_exc,  line_exc.location[:]),
    ]
    for obj, _ in callout_objs:
        obj.parent = comp_root

    # ── TIMELINE KEYFRAMING (Frames 1–300, 10.0s @ 30 FPS) ───────────────────
    # Stage 1 (1–65): Complete closed tablet rotates smoothly 360 deg
    ca.key_transform(comp_root, 1,   loc=(0, 0, 0), rot_deg=(24, 0, 0),   scale=1.0)
    ca.key_transform(comp_root, 32,  loc=(0, 0, 0), rot_deg=(48, 0, 180), scale=1.0)
    ca.key_transform(comp_root, 65,  loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
    # Stage 2 (65–195): Slight face-on orientation while exploded layers & labels inspect
    ca.key_transform(comp_root, 85,  loc=(0, 0, 0), rot_deg=(12, 0, 360), scale=1.0)
    ca.key_transform(comp_root, 150, loc=(0, 0, 0), rot_deg=(15, 0, 378), scale=1.0)
    ca.key_transform(comp_root, 182, loc=(0, 0, 0), rot_deg=(10, 0, 346), scale=1.0)
    # Stage 3 (195–300): Reassemble and finish with full 360 deg showcase rotation
    ca.key_transform(comp_root, 236, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(comp_root, 268, loc=(0, 0, 0), rot_deg=(46, 0, 540), scale=1.0)
    ca.key_transform(comp_root, 300, loc=(0, 0, 0), rot_deg=(24, 0, 720), scale=1.0)
    ca.apply_auto_bezier_interpolation(comp_root.animation_data)

    # Outer coating top & bottom Z separation (exploded f=75..120, hold 120..195, reassemble 195..235)
    ca.key_transform(top_coat, 1,   loc=(0, 0, 0.0), scale=1.0)
    ca.key_transform(top_coat, 75,  loc=(0, 0, 0.0), scale=1.0)
    ca.key_transform(top_coat, 118, loc=(0, 0, 0.88), scale=1.0)
    ca.key_transform(top_coat, 195, loc=(0, 0, 0.88), scale=1.0)
    ca.key_transform(top_coat, 235, loc=(0, 0, 0.0), scale=1.0)
    ca.apply_auto_bezier_interpolation(top_coat.animation_data)

    ca.key_transform(bot_coat, 1,   loc=(0, 0, 0.0), scale=1.0)
    ca.key_transform(bot_coat, 75,  loc=(0, 0, 0.0), scale=1.0)
    ca.key_transform(bot_coat, 118, loc=(0, 0, -0.82), scale=1.0)
    ca.key_transform(bot_coat, 195, loc=(0, 0, -0.82), scale=1.0)
    ca.key_transform(bot_coat, 235, loc=(0, 0, 0.0), scale=1.0)
    ca.apply_auto_bezier_interpolation(bot_coat.animation_data)

    # Inner Active Ingredient nodes (hidden inside closed shell until f=75, then separate cleanly at Z=+0.34)
    for idx, a_obj in enumerate(active_objs):
        ax = (-0.28 if idx == 0 else 0.28) if len(active_objs) > 1 else 0.0
        ca.key_transform(a_obj, 1,   loc=(0, 0, 0.0), scale=0.0001)
        ca.key_transform(a_obj, 75,  loc=(0, 0, 0.0), scale=0.0001)
        ca.key_transform(a_obj, 118, loc=(ax, 0, 0.34), rot_deg=(0, 0, 0), scale=1.0)
        ca.key_transform(a_obj, 165, loc=(ax, 0, 0.38), rot_deg=(0, 0, 180), scale=1.18)  # Highlight pulse
        ca.key_transform(a_obj, 195, loc=(ax, 0, 0.34), rot_deg=(0, 0, 360), scale=1.0)
        ca.key_transform(a_obj, 230, loc=(0, 0, 0.0), scale=0.0001)
        ca.key_transform(a_obj, 300, loc=(0, 0, 0.0), scale=0.0001)
        ca.apply_auto_bezier_interpolation(a_obj.animation_data)

    # Active ingredient emissive highlight keyframe during Highlight stage (f=145..190)
    absdf = act_mat.node_tree.nodes.get("Principled BSDF")
    if absdf and "Emission Strength" in absdf.inputs:
        es = absdf.inputs["Emission Strength"]
        for fr, val in ((1, 0.25), (140, 0.25), (165, 2.2), (192, 0.25), (300, 0.25)):
            es.default_value = val
            es.keyframe_insert("default_value", frame=fr)
        ca.apply_auto_bezier_interpolation(act_mat.node_tree.animation_data)

    # Inactive Excipient carrier (separates to Z=-0.24)
    ca.key_transform(exc_obj, 1,   loc=(0, 0, 0.0), scale=0.0001)
    ca.key_transform(exc_obj, 75,  loc=(0, 0, 0.0), scale=0.0001)
    ca.key_transform(exc_obj, 118, loc=(0, 0, -0.24), scale=0.90)
    ca.key_transform(exc_obj, 195, loc=(0, 0, -0.24), scale=0.90)
    ca.key_transform(exc_obj, 230, loc=(0, 0, 0.0), scale=0.0001)
    ca.key_transform(exc_obj, 300, loc=(0, 0, 0.0), scale=0.0001)
    ca.apply_auto_bezier_interpolation(exc_obj.animation_data)

    # Floating Labels & Leader Lines scale in once layers separate (f=108..126), hide before reassembly (f=190..204)
    for obj, target_loc in callout_objs:
        ca.key_transform(obj, 1,   loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 108, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 126, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 190, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 206, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 300, loc=target_loc, scale=0.0001)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    # Camera target shifts gently right during exploded view so tablet + labels stay centered
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 75,  loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 120, loc=(1.85, 0.0, 0.25))
    ca.key_transform(cam_target, 195, loc=(1.85, 0.0, 0.25))
    ca.key_transform(cam_target, 236, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(0.15, -4.30, 1.05))
    ca.key_transform(cam, 45,  loc=(0.10, -3.55, 0.86))
    ca.key_transform(cam, 120, loc=(1.85, -9.85, 1.25))
    ca.key_transform(cam, 195, loc=(1.85, -9.85, 1.25))
    ca.key_transform(cam, 240, loc=(0.15, -4.25, 1.02))
    ca.key_transform(cam, 300, loc=(0.15, -4.25, 1.02))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Complete Tablet"),
        (18,  "360 Rotation & Zoom"),
        (75,  "Exploded View Separation"),
        (120, "Labels & Active vs Excipients"),
        (150, "Highlight Active Ingredient"),
        (195, "Reassemble Tablet"),
        (245, "Final 360 Showcase"),
    ])

    blend_path = os.path.join(blend_dir, f"{short}_Composition.blend")
    glb_path   = os.path.join(glb_dir,   f"{short}_Composition.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building 3D Tablet Composition Animations (All 5 Medicines)")
    print("=" * 78)
    for cfg in COMPOSITION_SPECS:
        print(f"\n>>> Composition Animation: {ctm.MEDICINES[cfg['key']]['label']} ...")
        build_composition_scene(cfg)
    print("\n" + "=" * 78)
    print("ALL 5 COMPOSITION .BLEND & .GLB FILES GENERATED SUCCESSFULLY!")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
