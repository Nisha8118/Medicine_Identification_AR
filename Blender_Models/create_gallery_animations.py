r"""
Blender 5.2 LTS — Complete Gallery Animation Builder (All 5 Medicines × 5 Categories)

Organizes outputs cleanly into:
  Animations/<Medicine>/
    Blender/<Short>_TabletRotation.blend
    Blender/<Short>_StripAssembly.blend
    Blender/<Short>_FrontToBack.blend
    Blender/<Short>_CrossSection.blend
    Blender/<Short>_Cinematic.blend
    GLB/<Short>_TabletRotation.glb
    GLB/<Short>_StripAssembly.glb
    GLB/<Short>_FrontToBack.glb
    GLB/<Short>_CrossSection.glb
    GLB/<Short>_Cinematic.glb
    Previews/tablet_preview.png
    Previews/strip_preview.png

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_gallery_animations.py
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

FPS = 30

MEDICINE_CONFIGS = [
    ("acemiz",         "Acemiz",         "Acemiz",         "ACEMIZ"),
    ("meftal",         "Meftal_250_DT",  "Meftal",         "MEFTAL 250 DT"),
    ("melecobalamine", "Melecobalamine", "Melecobalamine", "MELECOBALAMINE"),
    ("montair",        "Montair",        "Montair",        "MONTAIR"),
    ("zincovit",       "Zincovit",       "Zincovit",       "ZINCOVIT"),
]


def ensure_med_dirs(folder_name):
    base = os.path.join(GALLERY_ROOT, folder_name)
    blend_dir = os.path.join(base, "Blender")
    glb_dir   = os.path.join(base, "GLB")
    prev_dir  = os.path.join(base, "Previews")
    for d in (blend_dir, glb_dir, prev_dir):
        os.makedirs(d, exist_ok=True)
    return blend_dir, glb_dir, prev_dir


def configure_eevee(frame_start, frame_end, res_x=1280, res_y=720):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.fps = FPS
    sc.frame_start = frame_start
    sc.frame_end = frame_end
    sc.frame_current = frame_start
    sc.eevee.taa_samples = 8
    sc.eevee.taa_render_samples = 16
    sc.eevee.use_shadows = True
    return sc


def set_markers(marker_list):
    sc = bpy.context.scene
    sc.timeline_markers.clear()
    for frame, name in marker_list:
        sc.timeline_markers.new(name, frame=frame)


def build_base_studio(ground_z=-2.8, bg_strength=1.15):
    sc = bpy.context.scene
    world = sc.world or bpy.data.worlds.new("StudioWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.07, 0.10, 0.16, 1.0)
        bg.inputs["Strength"].default_value = bg_strength

    studio_col = ctm.get_or_create_collection("STUDIO_LIGHTING")

    bpy.ops.object.light_add(type='AREA', location=(5.2, -7.2, 6.8))
    key_l = bpy.context.active_object
    key_l.name = "Key_Light"
    key_l.data.energy = 1750
    key_l.data.size = 5.5
    key_l.data.use_shadow = True
    key_l.rotation_euler = (math.radians(52), 0.0, math.radians(34))
    ctm.link_to_collection(key_l, studio_col)

    bpy.ops.object.light_add(type='AREA', location=(-6.2, -5.0, 3.8))
    fill_l = bpy.context.active_object
    fill_l.name = "Fill_Light"
    fill_l.data.energy = 780
    fill_l.data.size = 6.5
    fill_l.data.color = (0.90, 0.95, 1.0)
    fill_l.rotation_euler = (math.radians(50), 0.0, math.radians(-46))
    ctm.link_to_collection(fill_l, studio_col)

    bpy.ops.object.light_add(type='AREA', location=(0.0, 8.2, 4.6))
    back_l = bpy.context.active_object
    back_l.name = "Back_Foil_Light"
    back_l.data.energy = 1450
    back_l.data.size = 7.5
    back_l.rotation_euler = (math.radians(-56), 0.0, math.radians(180))
    ctm.link_to_collection(back_l, studio_col)

    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(0.0, 0.0, ground_z))
    ground = bpy.context.active_object
    ground.name = "Studio_Ground"
    gmat = bpy.data.materials.new("Ground_Mat")
    gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
    if gbsdf:
        gbsdf.inputs["Base Color"].default_value = (0.11, 0.14, 0.20, 1.0)
        gbsdf.inputs["Roughness"].default_value = 0.82
    ground.data.materials.append(gmat)
    ctm.link_to_collection(ground, studio_col)

    target = ca.create_empty("Camera_Target", studio_col, (0.0, 0.0, 0.0))
    bpy.ops.object.camera_add(location=(0.20, -4.15, 1.10))
    cam = bpy.context.active_object
    cam.name = "Studio_Camera"
    cam.data.lens = 45.0
    cam.data.clip_start = 0.05
    cam.data.clip_end = 150.0
    trk = cam.constraints.new(type='TRACK_TO')
    trk.target = target
    trk.track_axis = 'TRACK_NEGATIVE_Z'
    trk.up_axis = 'UP_Y'
    sc.camera = cam
    ctm.link_to_collection(cam, studio_col)
    return studio_col, cam, target, key_l, fill_l, back_l, bg


def save_and_export(col, blend_path, glb_path):
    try:
        bpy.ops.file.pack_all()
    except Exception as exc:
        print(f"  [WARN] pack_all: {exc}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action='DESELECT')
    for obj in col.objects:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=True,
        export_apply=False,
        export_materials='EXPORT',
        export_animations=True,
        export_animation_mode='SCENE',
        export_anim_scene_split_object=False,
        export_cameras=False,
        export_lights=False,
        export_nla_strips=False,
    )
    b_mb = os.path.getsize(blend_path) / (1024.0 * 1024.0)
    g_kb = os.path.getsize(glb_path) / 1024.0
    print(f"    Saved {os.path.basename(blend_path)} ({b_mb:.2f} MB) + {os.path.basename(glb_path)} ({g_kb:.1f} KB)")


def create_strip_assembly_parts(key, spec, col, layout):
    """Creates pocket tablets, domes, and foil components under STRIP_ROOT without keyframing."""
    pfx = spec["prefix"]
    is_melecob = (key == "melecobalamine")
    is_alu = bool(spec["is_alu_alu"])
    tab_mats = ca.create_medicine_tablet_materials(spec)

    strip_root = ca.create_empty(f"{pfx}_STRIP_ROOT", col, (0.0, 0.0, 0.0))

    pkt_mesh = ctm.build_tablet_mesh(f"{pfx}_PocketTablet", spec, scale=layout["tab_scale"])
    ca.assign_tablet_materials(pkt_mesh, tab_mats, spec["is_bilayer"])
    pkt_objs = []
    for idx, (_r, _c, px, py, pz) in enumerate(layout["pockets"]):
        p_obj = bpy.data.objects.new(f"{pfx}_TABLET_{idx:02d}", pkt_mesh)
        p_obj.location = (px, py, pz)
        p_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        p_obj.parent = strip_root
        ctm.link_to_collection(p_obj, col)
        pkt_objs.append((p_obj, (px, py, pz)))

    g = spec["geom"]
    dome_mesh = ctm.build_blister_dome_mesh(
        f"{pfx}_BlisterDome",
        layout["tab_len"] + 0.22,
        layout["tab_wid"] + 0.22,
        layout["tab_thick"] + 0.14,
        g["arc_segs"], g["line_segs"],
    )
    if is_alu:
        dome_mat = ctm.make_foil_material(
            f"{pfx}_AluDome_Mat", base_hex=spec["foil_hex"], metallic=0.90, roughness=0.20,
        )
        dome_target_alpha = 1.0
        carrier_mat = ctm.make_foil_material(
            f"{pfx}_AluCarrier_Mat", base_hex=spec["foil_hex"], metallic=0.88, roughness=0.22,
        )
    else:
        dome_target_alpha = 0.34 if not is_melecob else 0.30
        dome_mat = ctm.make_plastic_dome_material(
            f"{pfx}_PlasticDome_Mat", bubble_hex=spec["bubble_hex"], alpha=dome_target_alpha,
        )
        carrier_mat = ctm.make_plastic_dome_material(
            f"{pfx}_PlasticSheet_Mat", bubble_hex=spec["bubble_hex"], alpha=0.24,
        )
    dome_mesh.materials.append(dome_mat)

    dome_objs = []
    for idx, (_r, _c, px, _py, pz) in enumerate(layout["pockets"]):
        d_obj = bpy.data.objects.new(f"{pfx}_DOME_{idx:02d}", dome_mesh)
        d_obj.location = (px, layout["front_y"], pz)
        d_obj.parent = strip_root
        ctm.link_to_collection(d_obj, col)
        dome_objs.append((d_obj, (px, layout["front_y"], pz)))

    # Dedicated thermoformed plastic/alu carrier flange layer sealing around all blister domes
    carrier_sheet = bpy.data.objects.new(
        f"{pfx}_BLISTER_CARRIER_SHEET",
        ctm.build_rounded_foil_plate(
            f"{pfx}_BLISTER_CARRIER_SHEET",
            layout["foil_w"] - 0.03, layout["foil_h"] - 0.03,
            0.016, max(0.08, layout["corner_r"] - 0.015),
        ),
    )
    carrier_y = -(layout["foil_thick"] * 0.5 + 0.015)
    carrier_sheet.location = (0.0, carrier_y, 0.0)
    carrier_sheet.data.materials.append(carrier_mat)
    carrier_sheet.parent = strip_root
    ctm.link_to_collection(carrier_sheet, col)
    dome_objs.append((carrier_sheet, (0.0, carrier_y, 0.0)))

    base_foil_mat = ctm.make_foil_material(
        f"{pfx}_BaseFoil_Mat", base_hex=spec["foil_hex"],
        metallic=0.50 if is_melecob else 0.86, roughness=0.28 if is_melecob else 0.24,
    )
    foil_body = bpy.data.objects.new(
        f"{pfx}_FOIL_BODY",
        ctm.build_rounded_foil_plate(f"{pfx}_FOIL_BODY", layout["foil_w"], layout["foil_h"], layout["foil_thick"], layout["corner_r"]),
    )
    foil_body.data.materials.append(base_foil_mat)
    foil_body.parent = strip_root
    ctm.link_to_collection(foil_body, col)

    front_mat = ctm.make_foil_material(
        f"{pfx}_FrontFoil_Mat", tex_file=spec["front_tex"],
        metallic=0.45 if is_melecob else 0.85, roughness=0.28 if is_melecob else 0.22,
    )
    foil_front = bpy.data.objects.new(
        f"{pfx}_STRIP_FRONT_FACE",
        ctm.build_uv_face_plate(
            f"{pfx}_STRIP_FRONT_FACE", layout["face_w"], layout["face_h"], layout["face_r"],
            -(layout["foil_thick"] * 0.5 + 0.005), flip_u=False,
        ),
    )
    foil_front.data.materials.append(front_mat)
    foil_front.parent = strip_root
    ctm.link_to_collection(foil_front, col)

    back_mat = ctm.make_foil_material(
        f"{pfx}_BackFoil_Mat", tex_file=spec["back_tex"],
        metallic=0.82 if key in ("melecobalamine", "montair", "zincovit") else (0.78 if key == "meftal" else 0.72),
        roughness=0.24,
    )
    foil_back = bpy.data.objects.new(
        f"{pfx}_STRIP_BACK_FACE",
        ctm.build_uv_face_plate(
            f"{pfx}_STRIP_BACK_FACE", layout["face_w"], layout["face_h"], layout["face_r"],
            (layout["foil_thick"] * 0.5 + 0.005), flip_u=True,
        ),
    )
    foil_back.data.materials.append(back_mat)
    foil_back.parent = strip_root
    ctm.link_to_collection(foil_back, col)

    foil_objs = [(foil_body, base_foil_mat), (foil_front, front_mat), (foil_back, back_mat)]
    return strip_root, pkt_objs, dome_objs, dome_mat, dome_target_alpha, foil_objs, is_alu


# ── PREVIEW THUMBNAILS (Individual Tablet + Complete Strip) ───────────────────
def render_previews(key, spec, layout, prev_dir):
    ctm.clear_scene()
    sc = configure_eevee(1, 1, res_x=480, res_y=360)
    _, cam, _, _, _, _, _ = build_base_studio(ground_z=-1.35)
    col = ctm.get_or_create_collection(spec["collection"])
    pfx = spec["prefix"]

    # 1. Tablet preview
    tab_mats = ca.create_medicine_tablet_materials(spec)
    tab_mesh = ctm.build_tablet_mesh(f"{pfx}_PREV_TAB", spec, scale=1.12)
    ca.assign_tablet_materials(tab_mesh, tab_mats, spec["is_bilayer"])
    tab_obj = bpy.data.objects.new(f"{pfx}_PREV_TAB", tab_mesh)
    tab_obj.rotation_euler = (math.radians(32), 0.0, math.radians(-22))
    ctm.link_to_collection(tab_obj, col)
    cam.location = (0.35, -3.55, 0.92)
    sc.render.filepath = os.path.join(prev_dir, "tablet_preview.png")
    bpy.ops.render.render(write_still=True)

    # 2. Strip preview (lower ground plane cleanly below tall strip)
    bpy.data.objects.remove(tab_obj, do_unlink=True)
    ground_obj = bpy.data.objects.get("Studio_Ground")
    if ground_obj:
        ground_obj.location.z = -(layout["foil_h"] * 0.5 + 0.90)
    strip_root, pkt_objs, _, _, _, _, is_alu = create_strip_assembly_parts(key, spec, col, layout)
    if is_alu:
        for p_obj, _ in pkt_objs:
            p_obj.scale = (0.0001, 0.0001, 0.0001)
    strip_root.rotation_euler = (math.radians(-6), 0.0, math.radians(12))
    strip_cam_y = -max(8.0, layout["foil_w"] * 1.22, layout["foil_h"] * 2.45)
    strip_cam_z = max(1.3, layout["foil_h"] * 0.28)
    cam.location = (0.45, strip_cam_y, strip_cam_z)
    sc.render.filepath = os.path.join(prev_dir, "strip_preview.png")
    bpy.ops.render.render(write_still=True)


# ── ANIMATION 1: INDIVIDUAL TABLET ROTATION (Frames 1–90, 3.0s) ───────────────
def build_tablet_rotation(key, spec, short, layout, blend_dir, glb_dir):
    ctm.clear_scene()
    configure_eevee(1, 90)
    _, cam, _, _, _, _, _ = build_base_studio(ground_z=-1.35)
    col = ctm.get_or_create_collection(spec["collection"])
    pfx = spec["prefix"]

    tab_mats = ca.create_medicine_tablet_materials(spec)
    tab_mesh = ctm.build_tablet_mesh(f"{pfx}_TABLET", spec, scale=1.08)
    ca.assign_tablet_materials(tab_mesh, tab_mats, spec["is_bilayer"])
    tab_obj = bpy.data.objects.new(f"{pfx}_TABLET", tab_mesh)
    ctm.link_to_collection(tab_obj, col)

    # Full 360 rotation + edge + back inspection
    ca.key_transform(tab_obj, 1,  loc=(0, 0, 0), rot_deg=(22, 0, 0),     scale=1.0)
    ca.key_transform(tab_obj, 22, loc=(0, 0, 0), rot_deg=(36, 0, 85),    scale=1.0)
    ca.key_transform(tab_obj, 44, loc=(0, 0, 0), rot_deg=(82, 12, 175),  scale=1.0)
    ca.key_transform(tab_obj, 66, loc=(0, 0, 0), rot_deg=(-72, 0, 265),  scale=1.0)
    ca.key_transform(tab_obj, 90, loc=(0, 0, 0), rot_deg=(22, 0, 360),   scale=1.0)
    ca.apply_auto_bezier_interpolation(tab_obj.animation_data)

    # Gentle zoom-in & zoom-out camera (clip-free across 360 rotation)
    ca.key_transform(cam, 1,  loc=(0.25, -5.15, 1.25))
    ca.key_transform(cam, 40, loc=(0.20, -4.45, 1.08))
    ca.key_transform(cam, 90, loc=(0.25, -5.25, 1.28))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    set_markers([(1, "Individual Tablet"), (22, "Front & Side Edges"), (58, "Back Surface"), (90, "360 Complete")])
    save_and_export(col, os.path.join(blend_dir, f"{short}_TabletRotation.blend"), os.path.join(glb_dir, f"{short}_TabletRotation.glb"))


# ── ANIMATION 2: TABLET-TO-STRIP TRANSFORMATION (Frames 1–240, 8.0s) ──────────
def build_strip_assembly(key, spec, short, layout, blend_dir, glb_dir):
    ctm.clear_scene()
    configure_eevee(1, 240)
    _, cam, _, _, _, _, _ = build_base_studio(ground_z=-(layout["foil_h"] * 0.5 + 0.95))
    col = ctm.get_or_create_collection(spec["collection"])
    pfx = spec["prefix"]

    tab_mats = ca.create_medicine_tablet_materials(spec)
    hero_mesh = ctm.build_tablet_mesh(f"{pfx}_HERO_TABLET", spec, scale=1.08)
    ca.assign_tablet_materials(hero_mesh, tab_mats, spec["is_bilayer"])
    hero_obj = bpy.data.objects.new(f"{pfx}_HERO_TABLET", hero_mesh)
    ctm.link_to_collection(hero_obj, col)

    strip_root, pkt_objs, dome_objs, _dome_mat, _dome_alpha, foil_objs, is_alu = create_strip_assembly_parts(key, spec, col, layout)

    # 1. Hero Tablet 360 Spin -> Position into Pocket #0 (Frames 1–46)
    first_x, first_y, first_z = pkt_objs[0][1]
    hero_scale = layout["tab_scale"] / 1.08
    ca.key_transform(hero_obj, 1,   loc=(0, 0, 0), rot_deg=(22, 0, 0), scale=1.0)
    ca.key_transform(hero_obj, 32,  loc=(0, 0, 0), rot_deg=(90, 0, 360), scale=1.0)
    ca.key_transform(hero_obj, 44,  loc=(first_x, first_y, first_z), rot_deg=(90, 0, 360), scale=hero_scale)
    ca.key_transform(hero_obj, 46,  scale=0.0001)
    ca.key_transform(hero_obj, 240, scale=0.0001)
    ca.apply_auto_bezier_interpolation(hero_obj.animation_data)

    # 2. Pocket Tablets Appear & Arrange (Frames 36–88)
    num_tabs = len(pkt_objs)
    for idx, (p_obj, (px, py, pz)) in enumerate(pkt_objs):
        if idx == 0:
            ca.key_transform(p_obj, 1,   loc=(px, py, pz), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, 44,  loc=(px, py, pz), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, 46,  loc=(px, py, pz), rot_deg=(90, 0, 0), scale=1.0)
        else:
            sf = 36 + int(((idx - 1) / max(1, num_tabs - 1)) * 34)
            mf = sf + 9
            ef = sf + 18
            ca.key_transform(p_obj, 1,  loc=(0, py - 0.15, 0), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, sf, loc=(0, py - 0.15, 0), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, mf, loc=(px * 0.55, py - 0.35, pz * 0.55), rot_deg=(90, 0, 0), scale=0.85)
            ca.key_transform(p_obj, ef, loc=(px, py, pz), rot_deg=(90, 0, 0), scale=1.0)
        if is_alu:
            # Keep opaque Alu-Alu pocket tablets slightly tucked inside opaque cavities after sealing
            ca.key_transform(p_obj, 126, scale=1.0)
            ca.key_transform(p_obj, 134, scale=0.72)
        else:
            ca.key_transform(p_obj, 240, scale=1.0)
        ca.apply_auto_bezier_interpolation(p_obj.animation_data)

    # 3. Blister Cavities + Carrier Sheet Thermoform Around Tablets (Frames 88–132)
    # NOTE: Never key material Alpha=0 in glTF export (glTF does not animate BSDF Alpha);
    # animate genuine 3D scale + approach motion cleanly so cavities & foil remain 100% visible!
    cavity_objs = dome_objs[:-1]
    carrier_obj, (cx, cy, cz) = dome_objs[-1]
    for idx, (d_obj, (dx, dy, dz)) in enumerate(cavity_objs):
        ds = 88 + int((idx / max(1, num_tabs - 1)) * 26)
        dm = ds + 7
        de = ds + 16
        ca.key_transform(d_obj, 1,   loc=(dx, dy - 0.55, dz), rot_deg=(0, 0, 0), scale=0.0001)
        ca.key_transform(d_obj, ds,  loc=(dx, dy - 0.55, dz), rot_deg=(0, 0, 0), scale=0.0001)
        ca.key_transform(d_obj, dm,  loc=(dx, dy - 0.18, dz), rot_deg=(0, 0, 0), scale=(1.0, 0.35, 1.0))
        ca.key_transform(d_obj, de,  loc=(dx, dy, dz),        rot_deg=(0, 0, 0), scale=(1.0, 1.0, 1.0))
        ca.key_transform(d_obj, 240, loc=(dx, dy, dz),        rot_deg=(0, 0, 0), scale=(1.0, 1.0, 1.0))
        ca.apply_auto_bezier_interpolation(d_obj.animation_data)

    ca.key_transform(carrier_obj, 1,   loc=(cx, cy - 0.45, cz), scale=0.0001)
    ca.key_transform(carrier_obj, 98,  loc=(cx, cy - 0.45, cz), scale=0.0001)
    ca.key_transform(carrier_obj, 114, loc=(cx, cy - 0.15, cz), scale=(1.0, 1.0, 1.0))
    ca.key_transform(carrier_obj, 132, loc=(cx, cy, cz),        scale=(1.0, 1.0, 1.0))
    ca.key_transform(carrier_obj, 240, loc=(cx, cy, cz),        scale=(1.0, 1.0, 1.0))
    ca.apply_auto_bezier_interpolation(carrier_obj.animation_data)

    # 4. Metallic Aluminium Foil Backing Approaches from Behind & Seals Flush (Frames 130–168)
    for f_obj, _f_mat in foil_objs:
        ca.key_transform(f_obj, 1,   loc=(0, 1.45, 0), rot_deg=(0, 0, 0), scale=0.0001)
        ca.key_transform(f_obj, 128, loc=(0, 1.45, 0), rot_deg=(0, 0, 0), scale=0.0001)
        ca.key_transform(f_obj, 138, loc=(0, 0.95, 0), rot_deg=(0, 0, 0), scale=(0.98, 0.98, 0.98))
        ca.key_transform(f_obj, 166, loc=(0, 0.0, 0),  rot_deg=(0, 0, 0), scale=(1.0, 1.0, 1.0))
        ca.key_transform(f_obj, 240, loc=(0, 0.0, 0),  rot_deg=(0, 0, 0), scale=(1.0, 1.0, 1.0))
        ca.apply_auto_bezier_interpolation(f_obj.animation_data)

    # 5. Completed Blister Strip Rotation: Front Pockets -> Side Profile -> Back Foil -> 360 Reveal
    ca.key_transform(strip_root, 1,   rot_deg=(0, 0, 0))
    ca.key_transform(strip_root, 168, rot_deg=(-8, 0, -24))
    ca.key_transform(strip_root, 188, rot_deg=(4, 0, 68))     # Side edge profile showing layers
    ca.key_transform(strip_root, 212, rot_deg=(-4, 0, 180))   # Back metallic printed foil
    ca.key_transform(strip_root, 240, rot_deg=(-6, 0, 342))   # Front hero finale
    ca.apply_auto_bezier_interpolation(strip_root.animation_data)

    strip_cam_y = -max(12.2, layout["foil_w"] * 1.85, layout["foil_h"] * 3.15)
    strip_cam_z = max(1.85, layout["foil_h"] * 0.36)
    ca.key_transform(cam, 1,   loc=(0.25, -5.15, 1.25))
    ca.key_transform(cam, 26,  loc=(0.25, -5.15, 1.25))
    ca.key_transform(cam, 58,  loc=(0.35, strip_cam_y, strip_cam_z))
    ca.key_transform(cam, 148, loc=(-0.55, strip_cam_y * 1.02, strip_cam_z * 1.06))
    ca.key_transform(cam, 240, loc=(0.35, strip_cam_y, strip_cam_z))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    set_markers([
        (1,   "Individual Tablet"),
        (36,  "Tablet Array Layout"),
        (88,  "Blister Cavities & Plastic Cover"),
        (130, "Foil Backing & Sealing"),
        (170, "Front, Side & Back Reveal"),
    ])
    save_and_export(col, os.path.join(blend_dir, f"{short}_StripAssembly.blend"), os.path.join(glb_dir, f"{short}_StripAssembly.glb"))


# ── ANIMATION 3: FRONT-TO-BACK ROTATION (Frames 1–120, 4.0s) ──────────────────
def build_front_to_back(key, spec, short, layout, blend_dir, glb_dir):
    ctm.clear_scene()
    configure_eevee(1, 120)
    _, cam, _, _, _, _, _ = build_base_studio(ground_z=-(layout["foil_h"] * 0.5 + 0.85))
    col = ctm.get_or_create_collection(spec["collection"])

    strip_root, pkt_objs, _, _, _, _, is_alu = create_strip_assembly_parts(key, spec, col, layout)
    if is_alu:
        for p_obj, _ in pkt_objs:
            p_obj.scale = (0.0001, 0.0001, 0.0001)

    ca.key_transform(strip_root, 1,   rot_deg=(0, 0, 0))
    ca.key_transform(strip_root, 20,  rot_deg=(0, 0, 0))
    ca.key_transform(strip_root, 60,  rot_deg=(6, 0, 180))
    ca.key_transform(strip_root, 85,  rot_deg=(-7, 0, 204))
    ca.key_transform(strip_root, 105, rot_deg=(5, 0, 162))
    ca.key_transform(strip_root, 120, rot_deg=(0, 0, 180))
    ca.apply_auto_bezier_interpolation(strip_root.animation_data)

    strip_cam_y = -max(11.6, layout["foil_w"] * 1.75, layout["foil_h"] * 3.05)
    strip_cam_z = max(1.80, layout["foil_h"] * 0.35)
    ca.key_transform(cam, 1,   loc=(0.35, strip_cam_y, strip_cam_z))
    ca.key_transform(cam, 60,  loc=(-0.35, strip_cam_y * 1.02, strip_cam_z))
    ca.key_transform(cam, 120, loc=(0.25, strip_cam_y, strip_cam_z))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    set_markers([(1, "Front Packaging"), (20, "180 Flip Start"), (60, "Back Foil Reveal"), (85, "3D Depth Turn")])
    save_and_export(col, os.path.join(blend_dir, f"{short}_FrontToBack.blend"), os.path.join(glb_dir, f"{short}_FrontToBack.glb"))


# ── ANIMATION 4: TABLET CROSS-SECTION (Frames 1–240, 8.0s) ────────────────────
def build_bisected_half(name, spec, scale, side, mats):
    """Slices exact medicine tablet geometry at x=0 and caps a crisp planar cut face."""
    raw = ctm.build_tablet_mesh(name + "_raw", spec, scale=scale)
    if len(mats) > 1:
        ca.assign_tablet_materials(raw, mats, spec["is_bilayer"])
    else:
        raw.materials.append(mats[0])

    bm = bmesh.new()
    bm.from_mesh(raw)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    clear_outer = (side == "left")
    clear_inner = (side == "right")
    bmesh.ops.bisect_plane(
        bm, geom=geom, plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0),
        clear_outer=clear_outer, clear_inner=clear_inner,
    )
    boundary_edges = [e for e in bm.edges if e.is_boundary]
    created_faces = []
    if boundary_edges:
        res = bmesh.ops.contextual_create(bm, geom=boundary_edges)
        created_faces = res.get("faces", [])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in created_faces:
        f.smooth = False

    out_mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(out_mesh)
    bm.free()
    bpy.data.meshes.remove(raw)

    for m in mats:
        out_mesh.materials.append(m)
    out_mesh.update()
    return out_mesh


def build_cross_section(key, spec, short, layout, blend_dir, glb_dir):
    ctm.clear_scene()
    configure_eevee(1, 240)
    _, cam, _, _, _, _, _ = build_base_studio(ground_z=-1.45)
    col = ctm.get_or_create_collection(spec["collection"])
    pfx = spec["prefix"]

    root = ca.create_empty(f"{pfx}_CROSSSECTION_ROOT", col, (0.0, 0.0, 0.0))

    outer_mats = ca.create_medicine_tablet_materials(spec)
    # Illustrative matte inner core material (distinct visual contrast from outer coating)
    core_hex = 0xE8D8B5 if key in ("meftal", "montair") else 0xFAF4E4
    core_mat = bpy.data.materials.new(f"{pfx}_InnerCore_Mat")
    cbsdf = core_mat.node_tree.nodes.get("Principled BSDF")
    cbsdf.inputs["Base Color"].default_value = (*ctm.hex_to_linear_rgb(core_hex), 1.0)
    cbsdf.inputs["Roughness"].default_value = 0.80
    cbsdf.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in cbsdf.inputs:
        cbsdf.inputs["Coat Weight"].default_value = 0.0

    half_l = bpy.data.objects.new(f"{pfx}_HALF_LEFT",  build_bisected_half(f"{pfx}_HALF_LEFT",  spec, 1.08, "left",  outer_mats))
    half_r = bpy.data.objects.new(f"{pfx}_HALF_RIGHT", build_bisected_half(f"{pfx}_HALF_RIGHT", spec, 1.08, "right", outer_mats))
    core_l = bpy.data.objects.new(f"{pfx}_CORE_LEFT",  build_bisected_half(f"{pfx}_CORE_LEFT",  spec, 0.80, "left",  [core_mat]))
    core_r = bpy.data.objects.new(f"{pfx}_CORE_RIGHT", build_bisected_half(f"{pfx}_CORE_RIGHT", spec, 0.80, "right", [core_mat]))

    # Nudge inner core 0.0025 past the cut face so core & outer coating ring never z-fight
    core_l.location = (0.0025, 0.0, 0.0)
    core_r.location = (-0.0025, 0.0, 0.0)
    core_l.parent = half_l
    core_r.parent = half_r

    half_l.parent = root
    half_r.parent = root
    for o in (half_l, half_r, core_l, core_r):
        ctm.link_to_collection(o, col)

    # Subtle cyan laser-section guide beam active briefly during the cut
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    laser = bpy.context.active_object
    laser.name = f"{pfx}_SECTION_BEAM"
    lmat = bpy.data.materials.new(f"{pfx}_SectionBeam_Mat")
    lbsdf = lmat.node_tree.nodes.get("Principled BSDF")
    lbsdf.inputs["Base Color"].default_value = (0.20, 0.72, 1.0, 1.0)
    if "Emission Color" in lbsdf.inputs:
        lbsdf.inputs["Emission Color"].default_value = (0.22, 0.76, 1.0, 1.0)
        lbsdf.inputs["Emission Strength"].default_value = 3.5
    lbsdf.inputs["Alpha"].default_value = 0.0
    laser.data.materials.append(lmat)
    laser.parent = root
    ctm.link_to_collection(laser, col)

    # Timeline Animation:
    # 1–65: Closed tablet 360 rotation
    ca.key_transform(root, 1,   loc=(0, 0, 0), rot_deg=(24, 0, 0),   scale=1.0)
    ca.key_transform(root, 32,  loc=(0, 0, 0), rot_deg=(58, 0, 180), scale=1.0)
    ca.key_transform(root, 65,  loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(root, 84,  loc=(0, 0, 0), rot_deg=(22, 0, 360), scale=1.0)
    # 125–185: Rotate separated halves to showcase inner core & coating
    ca.key_transform(root, 125, loc=(0, 0, 0), rot_deg=(26, 0, 360), scale=1.0)
    ca.key_transform(root, 152, loc=(0, 0, 0), rot_deg=(42, 0, 392), scale=1.0)
    ca.key_transform(root, 175, loc=(0, 0, 0), rot_deg=(16, 0, 330), scale=1.0)
    ca.key_transform(root, 192, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(root, 240, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    # Section laser beam sweep (f=72..92)
    ca.key_material_alpha(lmat, 1, 0.0)
    ca.key_material_alpha(lmat, 70, 0.0)
    ca.key_material_alpha(lmat, 76, 0.72)
    ca.key_material_alpha(lmat, 88, 0.72)
    ca.key_material_alpha(lmat, 94, 0.0)
    ca.key_material_alpha(lmat, 240, 0.0)
    ca.apply_auto_bezier_interpolation(lmat.node_tree.animation_data)

    ca.key_transform(laser, 1,   loc=(0, 0, 0.85),  scale=(0.012, 1.5, 0.001))
    ca.key_transform(laser, 72,  loc=(0, 0, 0.85),  scale=(0.012, 1.5, 0.001))
    ca.key_transform(laser, 82,  loc=(0, 0, 0.0),   scale=(0.015, 1.65, 1.05))
    ca.key_transform(laser, 92,  loc=(0, 0, -0.85), scale=(0.012, 1.5, 0.001))
    ca.key_transform(laser, 240, loc=(0, 0, -0.85), scale=(0.012, 1.5, 0.001))
    ca.apply_auto_bezier_interpolation(laser.animation_data)

    # Separate & turn halves outward (f=85..122), hold (122..188), restore seamless tablet (188..224)
    ca.key_transform(half_l, 1,   loc=(-0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.key_transform(half_l, 85,  loc=(-0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.key_transform(half_l, 122, loc=(-0.62, -0.06, 0), rot_deg=(0, 0, 24))
    ca.key_transform(half_l, 188, loc=(-0.62, -0.06, 0), rot_deg=(0, 0, 24))
    ca.key_transform(half_l, 224, loc=(-0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.key_transform(half_l, 240, loc=(-0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.apply_auto_bezier_interpolation(half_l.animation_data)

    ca.key_transform(half_r, 1,   loc=(0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.key_transform(half_r, 85,  loc=(0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.key_transform(half_r, 122, loc=(0.62, -0.06, 0), rot_deg=(0, 0, -24))
    ca.key_transform(half_r, 188, loc=(0.62, -0.06, 0), rot_deg=(0, 0, -24))
    ca.key_transform(half_r, 224, loc=(0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.key_transform(half_r, 240, loc=(0.0005, 0, 0), rot_deg=(0, 0, 0))
    ca.apply_auto_bezier_interpolation(half_r.animation_data)

    # Camera closer during section cut & wide enough to keep both separated halves in frame
    ca.key_transform(cam, 1,   loc=(0.20, -4.35, 1.05))
    ca.key_transform(cam, 45,  loc=(0.15, -3.75, 0.92))
    ca.key_transform(cam, 88,  loc=(0.00, -3.85, 0.92))
    ca.key_transform(cam, 188, loc=(0.00, -3.95, 0.96))
    ca.key_transform(cam, 228, loc=(0.20, -4.25, 1.05))
    ca.key_transform(cam, 240, loc=(0.20, -4.25, 1.05))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    set_markers([
        (1,   "Individual Tablet"),
        (15,  "360 Rotation"),
        (50,  "Camera Zoom In"),
        (82,  "Section Cut & Separate"),
        (130, "Inspect Cross-Section"),
        (188, "Reassemble Tablet"),
    ])
    save_and_export(col, os.path.join(blend_dir, f"{short}_CrossSection.blend"), os.path.join(glb_dir, f"{short}_CrossSection.glb"))


# ── ANIMATION 5: CINEMATIC PRODUCT REVEAL (Frames 1–270, 9.0s) ────────────────
def create_3d_title_mesh(name, title_str, col, hex_col):
    bpy.ops.object.text_add(location=(0.0, 0.0, 0.0))
    txt = bpy.context.active_object
    txt.data.body = title_str
    txt.data.align_x = 'CENTER'
    txt.data.align_y = 'CENTER'
    txt.data.size = 0.56
    txt.data.extrude = 0.045
    txt.data.bevel_depth = 0.010
    txt.data.bevel_resolution = 2
    txt.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.select_all(action='DESELECT')
    txt.select_set(True)
    bpy.context.view_layer.objects.active = txt
    bpy.ops.object.convert(target='MESH')
    mesh_obj = bpy.context.active_object
    mesh_obj.name = name

    tmat = bpy.data.materials.new(name + "_Mat")
    bsdf = tmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.97, 1.0, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.20
    if "Emission Color" in bsdf.inputs:
        r, g, b = ctm.hex_to_linear_rgb(hex_col)
        bsdf.inputs["Emission Color"].default_value = (max(0.25, r), max(0.35, g), max(0.45, b), 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.45
    mesh_obj.data.materials.append(tmat)
    ctm.link_to_collection(mesh_obj, col)
    return mesh_obj, tmat


def build_cinematic_reveal(key, spec, short, display_title, layout, blend_dir, glb_dir):
    ctm.clear_scene()
    configure_eevee(1, 270)
    _, cam, cam_target, key_l, fill_l, back_l, bg = build_base_studio(
        ground_z=-(layout["foil_h"] * 0.5 + 1.35), bg_strength=0.04,
    )
    col = ctm.get_or_create_collection(spec["collection"])
    pfx = spec["prefix"]

    # Animate dark backdrop & soft studio lights fading up cleanly
    if bg:
        inp = bg.inputs["Strength"]
        inp.default_value = 0.04
        inp.keyframe_insert("default_value", frame=1)
        inp.default_value = 1.15
        inp.keyframe_insert("default_value", frame=42)
        inp.default_value = 1.15
        inp.keyframe_insert("default_value", frame=270)

    for light, target_e in ((key_l, 1850), (fill_l, 820), (back_l, 1500)):
        light.data.energy = 0.0
        light.data.keyframe_insert("energy", frame=1)
        light.data.energy = target_e
        light.data.keyframe_insert("energy", frame=38)
        light.data.energy = target_e
        light.data.keyframe_insert("energy", frame=270)

    # 1. Hero Individual Tablet
    tab_mats = ca.create_medicine_tablet_materials(spec)
    hero_mesh = ctm.build_tablet_mesh(f"{pfx}_CIN_TABLET", spec, scale=1.10)
    ca.assign_tablet_materials(hero_mesh, tab_mats, spec["is_bilayer"])
    hero_obj = bpy.data.objects.new(f"{pfx}_CIN_TABLET", hero_mesh)
    ctm.link_to_collection(hero_obj, col)

    ca.key_transform(hero_obj, 1,   loc=(0, 0, -0.35), rot_deg=(22, 0, 0),     scale=0.0001)
    ca.key_transform(hero_obj, 28,  loc=(0, 0, 0.0),   rot_deg=(24, 0, 35),    scale=1.0)
    ca.key_transform(hero_obj, 68,  loc=(0, 0, 0.0),   rot_deg=(48, 8, 185),   scale=1.0)
    ca.key_transform(hero_obj, 112, loc=(0, 0, 0.0),   rot_deg=(22, 0, 360),   scale=1.0)
    ca.key_transform(hero_obj, 134, loc=(0, 0, 0.15),  rot_deg=(22, 0, 405),   scale=0.0001)
    ca.key_transform(hero_obj, 270, scale=0.0001)
    ca.apply_auto_bezier_interpolation(hero_obj.animation_data)

    # 2. Complete Medicine Strip Reveal
    strip_root, pkt_objs, _, _, _, _, is_alu = create_strip_assembly_parts(key, spec, col, layout)
    if is_alu:
        for p_obj, _ in pkt_objs:
            p_obj.scale = (0.0001, 0.0001, 0.0001)

    ca.key_transform(strip_root, 1,   loc=(0, 0.65, -0.3), rot_deg=(0, 0, -25), scale=0.0001)
    ca.key_transform(strip_root, 122, loc=(0, 0.65, -0.3), rot_deg=(0, 0, -25), scale=0.0001)
    ca.key_transform(strip_root, 158, loc=(0, 0.0, 0.0),   rot_deg=(-6, 0, 12), scale=1.0)
    ca.key_transform(strip_root, 205, loc=(0, 0.0, 0.0),   rot_deg=(0, 0, -10), scale=1.0)
    ca.key_transform(strip_root, 240, loc=(0, 0.0, 0.0),   rot_deg=(-4, 0, 14), scale=1.0)
    ca.key_transform(strip_root, 270, loc=(0, 0.0, 0.0),   rot_deg=(0, 0, 0),   scale=1.0)
    ca.apply_auto_bezier_interpolation(strip_root.animation_data)

    # 3. Clean 3D Medicine Name Typography below strip
    title_z = -(layout["foil_h"] * 0.5 + 0.48)
    title_obj, title_mat = create_3d_title_mesh(f"{pfx}_TITLE_3D", display_title, col, spec["tablet_hex"])
    ca.key_material_alpha(title_mat, 1, 0.0)
    ca.key_material_alpha(title_mat, 165, 0.0)
    ca.key_material_alpha(title_mat, 195, 1.0)
    ca.key_material_alpha(title_mat, 270, 1.0)
    ca.apply_auto_bezier_interpolation(title_mat.node_tree.animation_data)

    ca.key_transform(title_obj, 1,   loc=(0, -0.15, title_z - 0.3), rot_deg=(90, 0, 0), scale=0.0001)
    ca.key_transform(title_obj, 168, loc=(0, -0.15, title_z - 0.3), rot_deg=(90, 0, 0), scale=0.0001)
    ca.key_transform(title_obj, 198, loc=(0, -0.15, title_z),       rot_deg=(90, 0, 0), scale=1.0)
    ca.key_transform(title_obj, 270, loc=(0, -0.15, title_z),       rot_deg=(90, 0, 0), scale=1.0)
    ca.apply_auto_bezier_interpolation(title_obj.animation_data)

    # Slightly lower camera target during strip+title reveal so both strip and title frame cleanly
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 130, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 185, loc=(0.0, 0.0, -0.28))
    ca.key_transform(cam_target, 270, loc=(0.0, 0.0, -0.28))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    # 4. Cinematic Camera Orbit & Packaging Zoom-Out
    strip_cam_y = -max(8.8, layout["foil_w"] * 1.28, (layout["foil_h"] + 1.2) * 2.55)
    strip_cam_z = max(1.4, layout["foil_h"] * 0.25)
    ca.key_transform(cam, 1,   loc=(-1.60, -3.50, 0.85))
    ca.key_transform(cam, 55,  loc=(0.20,  -3.25, 0.82))
    ca.key_transform(cam, 92,  loc=(2.10,  -3.35, 1.05))
    ca.key_transform(cam, 128, loc=(-0.85, -4.60, 1.10))
    ca.key_transform(cam, 185, loc=(0.65,  strip_cam_y, strip_cam_z))
    ca.key_transform(cam, 235, loc=(-0.45, strip_cam_y * 0.96, strip_cam_z * 0.95))
    ca.key_transform(cam, 270, loc=(0.15,  strip_cam_y, strip_cam_z * 0.90))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    set_markers([
        (1,   "Dark Stage"),
        (20,  "Lighting Reveal"),
        (45,  "Tablet 360 Orbit"),
        (122, "Strip Transition"),
        (170, "Title & Packaging Reveal"),
        (215, "Hero Center Finale"),
    ])
    save_and_export(col, os.path.join(blend_dir, f"{short}_Cinematic.blend"), os.path.join(glb_dir, f"{short}_Cinematic.glb"))


def main():
    only_strip = "--only-strip" in sys.argv
    os.makedirs(GALLERY_ROOT, exist_ok=True)
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building Gallery Animations" + (" (STRIP ASSEMBLY FIX ONLY)" if only_strip else ""))
    print("=" * 78)
    for key, folder_name, short, display_title in MEDICINE_CONFIGS:
        spec = ctm.MEDICINES[key]
        layout = ca.get_strip_layout(key, spec)
        blend_dir, glb_dir, prev_dir = ensure_med_dirs(folder_name)
        print(f"\n>>> Processing {spec['label']} ({folder_name}) ...")
        if only_strip:
            build_strip_assembly(key, spec, short, layout, blend_dir, glb_dir)
            continue
        render_previews(key, spec, layout, prev_dir)
        build_tablet_rotation(key, spec, short, layout, blend_dir, glb_dir)
        build_strip_assembly(key, spec, short, layout, blend_dir, glb_dir)
        build_front_to_back(key, spec, short, layout, blend_dir, glb_dir)
        build_cross_section(key, spec, short, layout, blend_dir, glb_dir)
        build_cinematic_reveal(key, spec, short, display_title, layout, blend_dir, glb_dir)

    print("\n" + "=" * 78)
    print("ALL 25 .BLEND FILES, 25 ANIMATED .GLB FILES, AND 10 PREVIEWS GENERATED!")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
