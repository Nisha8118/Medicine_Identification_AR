r"""
Blender 5.2 LTS — Independent 3D Animation Generator for All 5 Medicines

Generates separate animated .blend scenes inside Blender_Models/Animations/:
  - Acemiz_Animation.blend
  - Meftal_250_DT_Animation.blend
  - Melecobalamine_Animation.blend
  - Montair_Animation.blend
  - Zincovit_Animation.blend

And exports animated GLB files suitable for Three.js inside Frontend/models/animations/:
  - Acemiz_Animation.glb
  - Meftal_250_DT_Animation.glb
  - Melecobalamine_Animation.glb
  - Montair_Animation.glb
  - Zincovit_Animation.glb

Timeline (30 FPS, Frames 1–360, 12.0s total) with clearly named markers:
  1   : Individual Tablet   (Animation 1: 360 deg tablet spin + front/edges/back + camera zoom)
  15  : Tablet Rotation     (Animation 1 peak 3D edge & reverse surface showcase)
  115 : Tablet Duplication  (Animation 2: Hero 360 spin -> duplicate tablets into strip grid)
  145 : Strip Assembly      (Animation 2: Blister cavity domes form around tablets)
  195 : Foil Formation      (Animation 2: Metallic foil backing & front/back artwork materialize)
  230 : Complete Strip      (Animation 2: Slow 3D showcase rotation of assembled strip)
  266 : Front-to-Back View  (Animation 3: Smooth 180 deg flip front->back + slow 3D depth turn)

Usage:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_animations.py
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

ANIM_BLEND_DIR = os.path.join(SCRIPT_DIR, "Animations")
ANIM_GLB_DIR   = os.path.join(ctm.MODELS_DIR, "animations")
os.makedirs(ANIM_BLEND_DIR, exist_ok=True)
os.makedirs(ANIM_GLB_DIR, exist_ok=True)

MEDICINE_ORDER = ["acemiz", "meftal", "melecobalamine", "montair", "zincovit"]

BLEND_FILENAMES = {
    "acemiz":         "Acemiz_Animation.blend",
    "meftal":         "Meftal_250_DT_Animation.blend",
    "melecobalamine": "Melecobalamine_Animation.blend",
    "montair":        "Montair_Animation.blend",
    "zincovit":       "Zincovit_Animation.blend",
}

GLB_FILENAMES = {
    "acemiz":         "Acemiz_Animation.glb",
    "meftal":         "Meftal_250_DT_Animation.glb",
    "melecobalamine": "Melecobalamine_Animation.glb",
    "montair":        "Montair_Animation.glb",
    "zincovit":       "Zincovit_Animation.glb",
}

FPS = 30
FRAME_START = 1
FRAME_END   = 360


# ── Blender 5.2 Slotted Action Keyframe & Interpolation Helpers ───────────────
def apply_auto_bezier_interpolation(anim_data):
    """Ensure all F-Curves in a Blender 5.2 slotted Action use smooth Bezier AUTO_CLAMPED handles."""
    if not anim_data or not anim_data.action:
        return
    act = anim_data.action
    slot = anim_data.action_slot
    if not getattr(act, "layers", None) or not slot:
        return
    for layer in act.layers:
        for strip in layer.strips:
            cb = strip.channelbag(slot)
            if not cb:
                continue
            for fc in cb.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'


def key_transform(obj, frame, loc=None, rot_deg=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=frame)
    if rot_deg is not None:
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if scale is not None:
        if isinstance(scale, (int, float)):
            obj.scale = (scale, scale, scale)
        else:
            obj.scale = scale
        obj.keyframe_insert(data_path="scale", frame=frame)


def key_material_alpha(mat, frame, alpha):
    if not mat or not mat.node_tree:
        return
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if not bsdf or "Alpha" not in bsdf.inputs:
        return
    inp = bsdf.inputs["Alpha"]
    inp.default_value = alpha
    inp.keyframe_insert(data_path="default_value", frame=frame)


def create_empty(name, col, location=(0, 0, 0)):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = 'PLAIN_AXES'
    empty.empty_display_size = 0.25
    empty.location = location
    ctm.link_to_collection(empty, col)
    return empty


# ── Strip Layout Calculator (matches create_tablet_models.py 100%) ────────────
def get_strip_layout(key, spec):
    cols = spec["cols"]
    rows = spec["rows"]
    shape = spec["shape"]
    g = spec["geom"]

    if shape == "soft-oval":
        tab_scale = 0.56
        sp_x, sp_y = 1.22, 1.12
        foil_w = (cols - 1) * sp_x + 1.72
        foil_h = (rows - 1) * sp_y + 1.62
    elif shape.startswith("round"):
        tab_scale = 0.60
        sp_x, sp_y = 1.18, 1.18
        foil_w = (cols - 1) * sp_x + 1.85
        foil_h = (rows - 1) * sp_y + 1.56
    elif spec["pattern"] == "4-2-4":
        tab_scale = 0.52
        sp_x, sp_y = 1.48, 1.18
        foil_w = (cols - 1) * sp_x + 1.72
        foil_h = (rows - 1) * sp_y + 1.56
    else:
        tab_scale = 0.52
        sp_x, sp_y = 1.46, 1.18
        foil_w = (cols - 1) * sp_x + 1.95
        foil_h = (rows - 1) * sp_y + 1.56

    tab_len    = g["length"] * tab_scale
    tab_wid    = g["width"] * tab_scale
    tab_thick  = g["thickness"] * tab_scale
    total_w    = (cols - 1) * sp_x
    total_h    = (rows - 1) * sp_y
    foil_thick = 0.042
    corner_r   = 0.24
    face_w     = foil_w - 0.06
    face_h     = foil_h - 0.06
    face_r     = max(0.08, corner_r - 0.03)
    front_y    = -(foil_thick * 0.5 + 0.006)
    tab_half_h = tab_thick * 0.5

    pockets = []
    # Top-to-bottom, left-to-right visual appearance order
    for r in range(rows - 1, -1, -1):
        for c in range(cols):
            if spec["pattern"] == "4-2-4" and c == 1 and r in (1, 2):
                continue
            x = -total_w * 0.5 + c * sp_x
            z = -total_h * 0.5 + r * sp_y
            pockets.append((r, c, x, front_y - tab_half_h - 0.006, z))

    return {
        "tab_scale": tab_scale,
        "tab_len": tab_len,
        "tab_wid": tab_wid,
        "tab_thick": tab_thick,
        "foil_w": foil_w,
        "foil_h": foil_h,
        "foil_thick": foil_thick,
        "corner_r": corner_r,
        "face_w": face_w,
        "face_h": face_h,
        "face_r": face_r,
        "front_y": front_y,
        "pockets": pockets,
    }


# ── Studio Lighting, World & Tracked Camera (Intel iGPU Friendly) ─────────────
def setup_studio_and_camera(spec, layout):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    sc.render.fps = FPS
    sc.frame_start = FRAME_START
    sc.frame_end   = FRAME_END
    sc.frame_current = FRAME_START

    # Lightweight EEVEE settings for integrated Intel graphics
    eevee = sc.eevee
    eevee.taa_samples = 8
    eevee.taa_render_samples = 16
    eevee.use_shadows = True

    # World background: clean dark-slate medical-tech backdrop
    world = sc.world or bpy.data.worlds.new("StudioWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.07, 0.10, 0.16, 1.0)
        bg.inputs["Strength"].default_value = 1.15

    studio_col = ctm.get_or_create_collection("STUDIO_LIGHTING")

    # Key, Fill, Back Foil, and Top Rim lights for crisp reflections on front & back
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

    # Studio shadow-catcher ground plane positioned cleanly below tall strips
    ground_z = -(layout["foil_h"] * 0.5 + 0.85)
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

    # Camera target + Track To constraint for smooth optical zoom & framing
    target = create_empty("Camera_Target", studio_col, (0.0, 0.0, 0.0))
    bpy.ops.object.camera_add(location=(0.18, -3.55, 0.95))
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

    # Compute strip camera distance proportional to both width and 16:9 vertical height
    strip_cam_y = -max(7.8, layout["foil_w"] * 1.20, layout["foil_h"] * 2.40)
    strip_cam_z = max(1.4, layout["foil_h"] * 0.32)

    # Animate Camera across Stages 1, 2, 3
    key_transform(cam, 1,   loc=(0.20, -4.15, 1.10))
    key_transform(cam, 40,  loc=(0.14, -3.15, 0.82))   # Gentle zoom-in during individual tablet inspection
    key_transform(cam, 78,  loc=(0.22, -4.55, 1.22))   # Slow zoom-out to show complete tablet
    key_transform(cam, 95,  loc=(0.22, -4.55, 1.22))
    key_transform(cam, 138, loc=(0.45, strip_cam_y, strip_cam_z))  # Zoom out for strip assembly
    key_transform(cam, 265, loc=(0.35, strip_cam_y, strip_cam_z))
    key_transform(cam, 315, loc=(-0.35, strip_cam_y * 0.98, strip_cam_z * 0.92))
    key_transform(cam, 360, loc=(0.20, strip_cam_y, strip_cam_z))
    apply_auto_bezier_interpolation(cam.animation_data)

    # Add clearly named Timeline Markers
    sc.timeline_markers.clear()
    markers = [
        (1,   "Individual Tablet"),
        (15,  "Tablet Rotation"),
        (115, "Tablet Duplication"),
        (145, "Strip Assembly"),
        (195, "Foil Formation"),
        (230, "Complete Strip"),
        (266, "Front-to-Back View"),
    ]
    for f, m_name in markers:
        sc.timeline_markers.new(m_name, frame=f)

    return studio_col, cam


# ── Shared Materials Builder per Medicine ─────────────────────────────────────
def create_medicine_tablet_materials(spec):
    pfx = spec["prefix"]
    if spec["is_bilayer"]:
        mat_top = ctm.make_tablet_material(f"{pfx}_TopLayer_Mat", spec["tablet_hex"], spec["surface"])
        mat_bot = ctm.make_tablet_material(f"{pfx}_BotLayer_Mat", spec["tablet_hex2"], spec["surface"])
        return [mat_top, mat_bot]
    return [ctm.make_tablet_material(f"{pfx}_Tablet_Mat", spec["tablet_hex"], spec["surface"])]


def assign_tablet_materials(mesh, mats, is_bilayer):
    for m in mats:
        mesh.materials.append(m)
    if is_bilayer:
        for poly in mesh.polygons:
            poly.material_index = 0 if poly.center.z >= 0.0 else 1


# ── Per-Medicine Animated Scene Builder ───────────────────────────────────────
def build_animated_medicine_scene(key):
    spec = ctm.MEDICINES[key]
    pfx  = spec["prefix"]
    is_melecob = (key == "melecobalamine")
    is_alu     = bool(spec["is_alu_alu"])
    layout     = get_strip_layout(key, spec)

    ctm.clear_scene()
    setup_studio_and_camera(spec, layout)
    col = ctm.get_or_create_collection(spec["collection"])

    # Shared tablet materials for this medicine
    tab_mats = create_medicine_tablet_materials(spec)

    # 1. HERO INDIVIDUAL TABLET (Animation 1 + start of Animation 2)
    hero_mesh = ctm.build_tablet_mesh(f"{pfx}_HERO_TABLET", spec, scale=1.08)
    assign_tablet_materials(hero_mesh, tab_mats, spec["is_bilayer"])
    hero_obj = bpy.data.objects.new(f"{pfx}_HERO_TABLET", hero_mesh)
    ctm.link_to_collection(hero_obj, col)

    # 2. STRIP ROOT EMPTY (Parent for all strip parts, pockets, domes & foil)
    strip_root = create_empty(f"{pfx}_STRIP_ROOT", col, (0.0, 0.0, 0.0))

    # 3. POCKET TABLETS (distinct medicine geometry & count, sharing one mesh datablock)
    pkt_mesh = ctm.build_tablet_mesh(f"{pfx}_PocketTablet", spec, scale=layout["tab_scale"])
    assign_tablet_materials(pkt_mesh, tab_mats, spec["is_bilayer"])
    pkt_objs = []
    for idx, (r, c, px, py, pz) in enumerate(layout["pockets"]):
        p_obj = bpy.data.objects.new(f"{pfx}_TABLET_{idx:02d}", pkt_mesh)
        p_obj.parent = strip_root
        ctm.link_to_collection(p_obj, col)
        pkt_objs.append((p_obj, (px, py, pz)))

    # 4. BLISTER CAVITY DOMES (shared dome mesh, opaque Alu-Alu or transparent PVC)
    g = spec["geom"]
    pocket_len = layout["tab_len"] + 0.22
    pocket_wid = layout["tab_wid"] + 0.22
    pocket_h   = layout["tab_thick"] + 0.14
    dome_mesh = ctm.build_blister_dome_mesh(
        f"{pfx}_BlisterDome", pocket_len, pocket_wid, pocket_h,
        g["arc_segs"], g["line_segs"],
    )
    if is_alu:
        dome_mat = ctm.make_foil_material(
            f"{pfx}_AluDome_Mat",
            base_hex=spec["foil_hex"],
            metallic=0.88,
            roughness=0.22,
        )
        dome_target_alpha = 1.0
    else:
        dome_target_alpha = 0.16 if not is_melecob else 0.14
        dome_mat = ctm.make_plastic_dome_material(
            f"{pfx}_PlasticDome_Mat",
            bubble_hex=spec["bubble_hex"],
            alpha=dome_target_alpha,
        )
    dome_mesh.materials.append(dome_mat)

    dome_objs = []
    for idx, (r, c, px, _py, pz) in enumerate(layout["pockets"]):
        d_obj = bpy.data.objects.new(f"{pfx}_DOME_{idx:02d}", dome_mesh)
        d_obj.parent = strip_root
        ctm.link_to_collection(d_obj, col)
        dome_objs.append((d_obj, (px, layout["front_y"], pz)))

    # 5. METALLIC FOIL BACKING & PRINTED FRONT / BACK FACES
    base_foil_mat = ctm.make_foil_material(
        f"{pfx}_BaseFoil_Mat",
        base_hex=spec["foil_hex"],
        metallic=0.50 if is_melecob else 0.86,
        roughness=0.28 if is_melecob else 0.24,
    )
    foil_body = bpy.data.objects.new(
        f"{pfx}_FOIL_BODY",
        ctm.build_rounded_foil_plate(f"{pfx}_FOIL_BODY", layout["foil_w"], layout["foil_h"], layout["foil_thick"], layout["corner_r"]),
    )
    foil_body.data.materials.append(base_foil_mat)
    foil_body.parent = strip_root
    ctm.link_to_collection(foil_body, col)

    front_mat = ctm.make_foil_material(
        f"{pfx}_FrontFoil_Mat",
        tex_file=spec["front_tex"],
        metallic=0.45 if is_melecob else 0.85,
        roughness=0.28 if is_melecob else 0.22,
    )
    foil_front = bpy.data.objects.new(
        f"{pfx}_STRIP_FRONT_FACE",
        ctm.build_uv_face_plate(
            f"{pfx}_STRIP_FRONT_FACE",
            layout["face_w"], layout["face_h"], layout["face_r"],
            -(layout["foil_thick"] * 0.5 + 0.005), flip_u=False,
        ),
    )
    foil_front.data.materials.append(front_mat)
    foil_front.parent = strip_root
    ctm.link_to_collection(foil_front, col)

    back_mat = ctm.make_foil_material(
        f"{pfx}_BackFoil_Mat",
        tex_file=spec["back_tex"],
        metallic=0.82 if key in ("melecobalamine", "montair", "zincovit") else (0.78 if key == "meftal" else 0.72),
        roughness=0.24,
    )
    foil_back = bpy.data.objects.new(
        f"{pfx}_STRIP_BACK_FACE",
        ctm.build_uv_face_plate(
            f"{pfx}_STRIP_BACK_FACE",
            layout["face_w"], layout["face_h"], layout["face_r"],
            (layout["foil_thick"] * 0.5 + 0.005), flip_u=True,
        ),
    )
    foil_back.data.materials.append(back_mat)
    foil_back.parent = strip_root
    ctm.link_to_collection(foil_back, col)

    foil_objs = [
        (foil_body, base_foil_mat),
        (foil_front, front_mat),
        (foil_back, back_mat),
    ]

    # ── KEYFRAMING ANIMATION 1: INDIVIDUAL TABLET ROTATION (Frames 1–85) ──────
    key_transform(hero_obj, 1,   loc=(0.0, 0.0, 0.0), rot_deg=(22.0, 0.0, 0.0),   scale=1.0)
    key_transform(hero_obj, 15,  loc=(0.0, 0.0, 0.0), rot_deg=(28.0, 0.0, 35.0),  scale=1.0)
    key_transform(hero_obj, 36,  loc=(0.0, 0.0, 0.0), rot_deg=(78.0, 12.0, 130.0), scale=1.0)  # Side edge & thickness
    key_transform(hero_obj, 58,  loc=(0.0, 0.0, 0.0), rot_deg=(-72.0, 0.0, 250.0), scale=1.0)  # Back surface / bilayer bottom
    key_transform(hero_obj, 85,  loc=(0.0, 0.0, 0.0), rot_deg=(22.0, 0.0, 360.0), scale=1.0)

    # ── KEYFRAMING ANIMATION 2: HERO SPIN & HAND-OFF TO STRIP (Frames 86–128) ─
    first_x, first_y, first_z = pkt_objs[0][1]
    hero_to_pkt_scale = layout["tab_scale"] / 1.08
    key_transform(hero_obj, 112, loc=(0.0, 0.0, 0.0),        rot_deg=(90.0, 0.0, 720.0), scale=1.0)
    key_transform(hero_obj, 124, loc=(first_x, first_y, first_z), rot_deg=(90.0, 0.0, 720.0), scale=hero_to_pkt_scale)
    key_transform(hero_obj, 126, scale=0.0001)
    key_transform(hero_obj, FRAME_END, scale=0.0001)
    apply_auto_bezier_interpolation(hero_obj.animation_data)

    # ── KEYFRAMING ANIMATION 2: POCKET TABLETS DUPLICATION (Frames 115–175) ───
    num_tabs = len(pkt_objs)
    for idx, (p_obj, (px, py, pz)) in enumerate(pkt_objs):
        if idx == 0:
            # Slot 0 takes over seamlessly from hero_obj at frame 124
            key_transform(p_obj, 1,   loc=(0.0, py, 0.0), rot_deg=(90.0, 0.0, 0.0), scale=0.0001)
            key_transform(p_obj, 124, loc=(px, py, pz),   rot_deg=(90.0, 0.0, 0.0), scale=0.0001)
            key_transform(p_obj, 126, loc=(px, py, pz),   rot_deg=(90.0, 0.0, 0.0), scale=1.0)
        else:
            start_f = 116 + int(((idx - 1) / max(1, num_tabs - 1)) * 38)
            mid_f   = start_f + 9
            end_f   = start_f + 18
            key_transform(p_obj, 1,       loc=(0.0, py - 0.15, 0.0), rot_deg=(90.0, 0.0, 0.0), scale=0.0001)
            key_transform(p_obj, start_f, loc=(0.0, py - 0.15, 0.0), rot_deg=(90.0, 0.0, 0.0), scale=0.0001)
            key_transform(p_obj, mid_f,   loc=(px * 0.55, py - 0.30, pz * 0.55), rot_deg=(90.0, 0.0, 0.0), scale=0.85)
            key_transform(p_obj, end_f,   loc=(px, py, pz),          rot_deg=(90.0, 0.0, 0.0), scale=1.0)

        # For Alu-Alu strips (Montair/Zincovit), shrink sealed inner tablets cleanly once silver domes enclose them
        if is_alu:
            key_transform(p_obj, 204, scale=1.0)
            key_transform(p_obj, 210, scale=0.82)
        apply_auto_bezier_interpolation(p_obj.animation_data)

    # ── KEYFRAMING ANIMATION 2: BLISTER DOMES FORMATION (Frames 165–205) ──────
    key_material_alpha(dome_mat, 1,   0.0)
    key_material_alpha(dome_mat, 165, 0.0)
    key_material_alpha(dome_mat, 198, dome_target_alpha)
    key_material_alpha(dome_mat, FRAME_END, dome_target_alpha)
    apply_auto_bezier_interpolation(dome_mat.node_tree.animation_data)

    for idx, (d_obj, (dx, dy, dz)) in enumerate(dome_objs):
        d_start = 165 + int((idx / max(1, num_tabs - 1)) * 26)
        d_end   = d_start + 14
        key_transform(d_obj, 1,       loc=(dx, dy, dz), rot_deg=(0.0, 0.0, 0.0), scale=(0.75, 0.02, 0.75))
        key_transform(d_obj, d_start, loc=(dx, dy, dz), rot_deg=(0.0, 0.0, 0.0), scale=(0.75, 0.02, 0.75))
        key_transform(d_obj, d_end,   loc=(dx, dy, dz), rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0))
        apply_auto_bezier_interpolation(d_obj.animation_data)

    # ── KEYFRAMING ANIMATION 2: METALLIC FOIL FORMATION (Frames 195–230) ──────
    for f_obj, f_mat in foil_objs:
        key_material_alpha(f_mat, 1,   0.0)
        key_material_alpha(f_mat, 195, 0.0)
        key_material_alpha(f_mat, 226, 1.0)
        key_material_alpha(f_mat, FRAME_END, 1.0)
        apply_auto_bezier_interpolation(f_mat.node_tree.animation_data)

        key_transform(f_obj, 1,   loc=(0.0, 0.35, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(0.90, 0.12, 0.90))
        key_transform(f_obj, 195, loc=(0.0, 0.35, 0.0), rot_deg=(0.0, 0.0, 0.0), scale=(0.90, 0.12, 0.90))
        key_transform(f_obj, 230, loc=(0.0, 0.0, 0.0),  rot_deg=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0))
        apply_auto_bezier_interpolation(f_obj.animation_data)

    # ── KEYFRAMING COMPLETE STRIP + ANIMATION 3: FRONT-TO-BACK FLIP (230–360) ─
    key_transform(strip_root, 1,   loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0),   scale=1.0)
    key_transform(strip_root, 230, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 0.0),   scale=1.0)
    # Slow 3D showcase turn of assembled strip
    key_transform(strip_root, 244, rot_deg=(-8.0, 0.0, 24.0))
    key_transform(strip_root, 256, rot_deg=(6.0, 0.0, -20.0))
    key_transform(strip_root, 266, rot_deg=(0.0, 0.0, 0.0))
    # Pause cleanly on front packaging (266 -> 278)
    key_transform(strip_root, 278, rot_deg=(0.0, 0.0, 0.0))
    # Smooth 180-degree front-to-back rotation (around Z so back text stays upright)
    key_transform(strip_root, 314, rot_deg=(6.0, 0.0, 180.0))
    # Slow 3D depth turn on reverse side (314 -> 360)
    key_transform(strip_root, 330, rot_deg=(-6.0, 0.0, 202.0))
    key_transform(strip_root, 346, rot_deg=(5.0, 0.0, 166.0))
    key_transform(strip_root, 360, rot_deg=(0.0, 0.0, 180.0))
    apply_auto_bezier_interpolation(strip_root.animation_data)

    # Pack textures & save .blend file
    blend_path = os.path.join(ANIM_BLEND_DIR, BLEND_FILENAMES[key])
    try:
        bpy.ops.file.pack_all()
    except Exception as exc:
        print(f"  [WARN] pack_all failed: {exc}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    blend_mb = os.path.getsize(blend_path) / (1024.0 * 1024.0)

    # Export animated GLB for Three.js (medicine collection only, full scene timeline animation)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in col.objects:
        obj.select_set(True)

    glb_path = os.path.join(ANIM_GLB_DIR, GLB_FILENAMES[key])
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
    glb_kb = os.path.getsize(glb_path) / 1024.0

    print(
        f"[OK] {spec['label']:16s} | Tablets: {num_tabs:2d} | "
        f".blend: {os.path.basename(blend_path)} ({blend_mb:.2f} MB) | "
        f".glb: {os.path.basename(glb_path)} ({glb_kb:.1f} KB)"
    )


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Generating Independent Medicine Animations & Animated GLBs")
    print("=" * 78)
    for key in MEDICINE_ORDER:
        build_animated_medicine_scene(key)
    print("\n" + "=" * 78)
    print("ALL 5 ANIMATED BLEND FILES & ANIMATED GLBS GENERATED SUCCESSFULLY")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
