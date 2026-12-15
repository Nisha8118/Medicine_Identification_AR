r"""
Blender 5.2 LTS — Redesigned Premium Pharmaceutical Animations (Phase 1: Acemiz)

Creates two cinema-grade scientific animations for Acemiz:
  1) Animations/Acemiz/Blender/Acemiz_Composition.blend  (+ GLB)
  2) Animations/Acemiz/Blender/Acemiz_CrossSection.blend (+ GLB)

Visual design features:
  - Dark obsidian stage with animated overhead dramatic Spotlight + Rim + Internal Cavity lighting
  - Hollowed real-wall film-coating shells (Boolean EXACT difference) instead of solid half-blocks
  - Chamfered hexagonal active-ingredient carrier wafers inside luminous calibration rings (no plain spheres)
  - 2-segment scientific elbow leader lines with endpoint reticle dots
  - Stepped precision 3D quarter-wedge cutaway revealing outer film coat vs. matte granular tablet matrix
  - Translucent glowing Fresnel-style X-ray shell transition & luminous laser scanning ring
  - 18 lightweight micro-granule particles drifting during scan/explosion and converging on reassembly
  - Unified GLB animation clip compatible with Three.js AnimationMixer

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_acemiz_redesign.py
"""

import math
import os
import sys
import bpy
import bmesh
import mathutils

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR   = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga

FPS = 30
FRAME_START = 1
FRAME_END   = 360


# ── Material & Shader Builders ────────────────────────────────────────────────
def make_emissive_mat(name, hex_col, roughness=0.25, metallic=0.20, emit_strength=0.4, alpha=1.0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgb = ctm.hex_to_linear_rgb(hex_col)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_granular_matrix_mat(name, base_hex=0xEFE7D5):
    """Matte compressed-powder tablet core material with subtle procedural micro-grain bump."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    rgb = ctm.hex_to_linear_rgb(base_hex)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 48.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.008

    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_xray_hologram_mat(name, base_hex=0x22D3EE, alpha=0.22):
    """Translucent X-ray rim-glow material (Fresnel Layer Weight in Blender, clean translucent cyan in GLB)."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    rgb = ctm.hex_to_linear_rgb(base_hex)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85

    # Procedural Fresnel rim highlight for Blender EEVEE
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (rgb[0] * 0.25, rgb[1] * 0.45, rgb[2] * 0.55, 1.0)
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = (0.35, 0.92, 1.0, 1.0)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.65
    return mat


# ── Geometry Helpers ──────────────────────────────────────────────────────────
def apply_boolean(target_obj, cutter_obj, operation='DIFFERENCE'):
    mod = target_obj.modifiers.new(name=f"Bool_{operation}", type='BOOLEAN')
    mod.operation = operation
    mod.object = cutter_obj
    mod.solver = 'EXACT'
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def build_hollow_coating_caps(spec, col, mat_outer):
    """Builds true hollow top & bottom outer coating caps via EXACT Boolean shell extraction."""
    pfx = spec["prefix"]
    # Outer shell 1.08 minus inner cavity 0.935 -> real 0.075mm film-coating wall
    outer = bpy.data.objects.new(f"{pfx}_COAT_OUTER", ctm.build_tablet_mesh(f"{pfx}_CO_O", spec, 1.08))
    inner = bpy.data.objects.new(f"{pfx}_COAT_INNER", ctm.build_tablet_mesh(f"{pfx}_CO_I", spec, 0.935))
    bpy.context.scene.collection.objects.link(outer)
    bpy.context.scene.collection.objects.link(inner)
    outer.data.materials.append(mat_outer)
    apply_boolean(outer, inner, 'DIFFERENCE')
    bpy.data.objects.remove(inner, do_unlink=True)

    # Duplicate into Top & Bottom and split horizontally at Z=0
    bpy.ops.mesh.primitive_cube_add(size=4.0, location=(0.0, 0.0, -2.0))
    cut_bot = bpy.context.active_object
    bpy.ops.mesh.primitive_cube_add(size=4.0, location=(0.0, 0.0, 2.0))
    cut_top = bpy.context.active_object

    top_mesh = outer.data.copy()
    top_obj = bpy.data.objects.new(f"{pfx}_COMP_COATING_TOP", top_mesh)
    bpy.context.scene.collection.objects.link(top_obj)
    apply_boolean(top_obj, cut_bot, 'DIFFERENCE')

    bot_obj = outer
    bot_obj.name = f"{pfx}_COMP_COATING_BOT"
    apply_boolean(bot_obj, cut_top, 'DIFFERENCE')

    bpy.data.objects.remove(cut_bot, do_unlink=True)
    bpy.data.objects.remove(cut_top, do_unlink=True)

    ctm.link_to_collection(top_obj, col)
    ctm.link_to_collection(bot_obj, col)
    return top_obj, bot_obj


def build_beveled_hex_wafer(name, radius, height, col, mat):
    """Precision chamfered hexagonal pharmaceutical active-carrier wafer (no plain sphere)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=radius, depth=height, location=(0.0, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    bev = obj.modifiers.new("Bevel", 'BEVEL')
    bev.width = height * 0.22
    bev.segments = 3
    bev.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bev.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    ctm.link_to_collection(obj, col)
    return obj


def build_calibration_ring(name, major_r, minor_r, col, mat):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48, minor_segments=10,
        major_radius=major_r, minor_radius=minor_r, location=(0.0, 0.0, 0.0),
    )
    ring = bpy.context.active_object
    ring.name = name
    for p in ring.data.polygons:
        p.use_smooth = True
    ring.data.materials.append(mat)
    ctm.link_to_collection(ring, col)
    return ring


def build_stadium_scan_ring(name, spec, scale, col, mat):
    """Creates a glowing slim elliptical/stadium perimeter scan loop matching tablet contour."""
    g = spec["geom"]
    perim = ctm.stadium_perimeter(g["length"] * scale, g["width"] * scale, 24, 8)
    pts_3d = [(px, py, 0.0) for px, py, _ in perim]

    curve_data = bpy.data.curves.new(name + "_curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = 0.016
    curve_data.bevel_resolution = 2
    spline = curve_data.splines.new('POLY')
    spline.points.add(len(pts_3d) - 1)
    for i, co in enumerate(pts_3d):
        spline.points[i].co = (co[0], co[1], co[2], 1.0)
    spline.use_cyclic_u = True

    c_obj = bpy.data.objects.new(name + "_tmp", curve_data)
    bpy.context.scene.collection.objects.link(c_obj)
    bpy.ops.object.select_all(action='DESELECT')
    c_obj.select_set(True)
    bpy.context.view_layer.objects.active = c_obj
    bpy.ops.object.convert(target='MESH')
    mesh_obj = bpy.context.active_object
    mesh_obj.name = name
    mesh_obj.data.materials.append(mat)
    ctm.link_to_collection(mesh_obj, col)
    return mesh_obj


def create_scientific_label(name, title_line, sub_line, col, title_hex, sub_hex=0xCBD5E1, align='LEFT'):
    """Two-tier scientific HUD typography mesh: main ingredient header + verified purpose subline."""
    objs = []
    for idx, (text_str, hex_col, sz, dz) in enumerate((
        (title_line, title_hex, 0.118, 0.060),
        (sub_line,   sub_hex,   0.078, -0.075),
    )):
        bpy.ops.object.text_add(location=(0.0, 0.0, dz))
        t = bpy.context.active_object
        t.data.body = text_str
        t.data.align_x = align
        t.data.align_y = 'CENTER'
        t.data.size = sz
        t.data.resolution_u = 3
        t.data.extrude = 0.006
        t.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        bpy.ops.object.select_all(action='DESELECT')
        t.select_set(True)
        bpy.context.view_layer.objects.active = t
        bpy.ops.object.convert(target='MESH')
        m_obj = bpy.context.active_object
        m_obj.name = f"{name}_{idx}"
        mat = make_emissive_mat(f"{name}_{idx}_Mat", hex_col, roughness=0.25, metallic=0.25, emit_strength=0.95 if idx == 0 else 0.55)
        m_obj.data.materials.append(mat)
        objs.append(m_obj)

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    ctm.link_to_collection(joined, col)
    return joined


def create_elbow_callout(name, p_target, p_knee, p_end, col, hex_col):
    """Creates a clean two-segment L-elbow leader line + glowing endpoint target node."""
    mat = make_emissive_mat(name + "_Mat", hex_col, roughness=0.2, metallic=0.4, emit_strength=0.9)
    parts = []
    for a, b in ((p_target, p_knee), (p_knee, p_end)):
        v1, v2 = mathutils.Vector(a), mathutils.Vector(b)
        diff = v2 - v1
        dist = max(diff.length, 0.001)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.009, depth=dist, location=(v1 + v2) * 0.5)
        seg = bpy.context.active_object
        seg.rotation_euler = diff.to_track_quat('Z', 'Y').to_euler()
        seg.data.materials.append(mat)
        parts.append(seg)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.026, location=p_target)
    dot = bpy.context.active_object
    dot.data.materials.append(mat)
    parts.append(dot)

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    ctm.link_to_collection(joined, col)
    return joined, mat


def setup_dramatic_stage(ground_z=-2.25):
    """Dark obsidian pharmaceutical stage with dramatic animated overhead Spotlight & Teal Rim."""
    sc = bpy.context.scene
    cga.configure_eevee(FRAME_START, FRAME_END)

    world = sc.world or bpy.data.worlds.new("CinematicDarkWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.015, 0.025, 0.048, 1.0)
        bg.inputs["Strength"].default_value = 0.02

    studio_col = ctm.get_or_create_collection("CINEMATIC_STUDIO")

    # Overhead dramatic Spotlight
    bpy.ops.object.light_add(type='SPOT', location=(0.45, -1.8, 6.2))
    spot = bpy.context.active_object
    spot.name = "Dramatic_Spotlight"
    spot.data.energy = 0.0
    spot.data.spot_size = math.radians(46.0)
    spot.data.spot_blend = 0.55
    spot.data.shadow_soft_size = 0.65
    spot.data.use_shadow = True
    spot.rotation_euler = (math.radians(16.0), math.radians(4.0), 0.0)
    ctm.link_to_collection(spot, studio_col)

    # Cool Cyan Scientific Rim Light
    bpy.ops.object.light_add(type='AREA', location=(-4.8, 3.6, 3.2))
    rim = bpy.context.active_object
    rim.name = "Cyan_Rim_Light"
    rim.data.energy = 0.0
    rim.data.size = 4.5
    rim.data.color = (0.45, 0.85, 1.0)
    rim.rotation_euler = (math.radians(-52), 0.0, math.radians(-140))
    ctm.link_to_collection(rim, studio_col)

    # Soft Warm Front Fill Light
    bpy.ops.object.light_add(type='AREA', location=(4.2, -5.2, 2.4))
    fill = bpy.context.active_object
    fill.name = "Soft_Fill_Light"
    fill.data.energy = 0.0
    fill.data.size = 5.5
    fill.data.color = (1.0, 0.97, 0.94)
    fill.rotation_euler = (math.radians(64), 0.0, math.radians(38))
    ctm.link_to_collection(fill, studio_col)

    # Glossy dark-slate reflection floor
    bpy.ops.mesh.primitive_plane_add(size=42.0, location=(0.0, 0.0, ground_z))
    ground = bpy.context.active_object
    ground.name = "Obsidian_Floor"
    gmat = bpy.data.materials.new("ObsidianFloor_Mat")
    gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
    gbsdf.inputs["Base Color"].default_value = (0.018, 0.028, 0.052, 1.0)
    gbsdf.inputs["Roughness"].default_value = 0.34
    gbsdf.inputs["Metallic"].default_value = 0.25
    ground.data.materials.append(gmat)
    ctm.link_to_collection(ground, studio_col)

    target = ca.create_empty("Camera_Target", studio_col, (0.0, 0.0, 0.0))
    bpy.ops.object.camera_add(location=(0.15, -4.8, 0.95))
    cam = bpy.context.active_object
    cam.name = "Studio_Camera"
    cam.data.lens = 48.0
    cam.data.clip_start = 0.05
    cam.data.clip_end = 150.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 4.5
    trk = cam.constraints.new(type='TRACK_TO')
    trk.target = target
    trk.track_axis = 'TRACK_NEGATIVE_Z'
    trk.up_axis = 'UP_Y'
    sc.camera = cam
    ctm.link_to_collection(cam, studio_col)

    return studio_col, cam, target, spot, rim, fill, bg


def animate_stage_lighting(bg, spot, rim, fill):
    """Dark intro -> dramatic spotlight emerge -> full scientific reveal -> clean macro finale."""
    if bg:
        s = bg.inputs["Strength"]
        for fr, val in ((1, 0.01), (18, 0.04), (48, 0.22), (300, 0.22), (360, 0.16)):
            s.default_value = val
            s.keyframe_insert("default_value", frame=fr)

    for lgt, keys in (
        (spot, ((1, 0.0), (14, 180.0), (42, 2200.0), (320, 2200.0), (360, 1800.0))),
        (rim,  ((1, 0.0), (22, 120.0), (54, 950.0),  (320, 950.0),  (360, 750.0))),
        (fill, ((1, 0.0), (30, 80.0),  (60, 520.0),  (320, 520.0),  (360, 480.0))),
    ):
        for fr, e in keys:
            lgt.data.energy = e
            lgt.data.keyframe_insert("energy", frame=fr)
        ca.apply_auto_bezier_interpolation(lgt.data.animation_data)


# ══════════════════════════════════════════════════════════════════════════════
#  ANIMATION 1: ADVANCED 3D TABLET COMPOSITION EXPLORER — ACEMIZ
# ══════════════════════════════════════════════════════════════════════════════
def build_acemiz_composition():
    key = "acemiz"
    spec = ctm.MEDICINES[key]
    pfx  = spec["prefix"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = setup_dramatic_stage(ground_z=-2.30)
    animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(spec["collection"])

    root = ca.create_empty(f"{pfx}_COMP_ROOT", col, (0.0, 0.0, 0.0))

    # 1. Intact Film-Coated Hero Tablet + Translucent X-Ray Shell + Perimeter Scan Ring
    outer_mat = ctm.make_tablet_material(f"{pfx}_HeroCoat_Mat", spec["tablet_hex"], spec["surface"])
    hero_intact = bpy.data.objects.new(f"{pfx}_HERO_INTACT", ctm.build_tablet_mesh(f"{pfx}_HI", spec, 1.08))
    hero_intact.data.materials.append(outer_mat)
    hero_intact.parent = root
    ctm.link_to_collection(hero_intact, col)

    xray_mat = make_xray_hologram_mat(f"{pfx}_XRayShell_Mat", 0x22D3EE, alpha=0.22)
    xray_shell = bpy.data.objects.new(f"{pfx}_XRAY_SHELL", ctm.build_tablet_mesh(f"{pfx}_XR", spec, 1.095))
    xray_shell.data.materials.append(xray_mat)
    xray_shell.parent = root
    ctm.link_to_collection(xray_shell, col)

    scan_mat = make_emissive_mat(f"{pfx}_ScanLaser_Mat", 0x38BDF8, roughness=0.1, metallic=0.1, emit_strength=3.6)
    scan_ring = build_stadium_scan_ring(f"{pfx}_SCAN_RING", spec, 1.16, col, scan_mat)
    scan_ring.parent = root

    # 2. Hollow Top & Bottom Film-Coating Caps (Exact Boolean hollowed shell)
    top_coat, bot_coat = build_hollow_coating_caps(spec, col, outer_mat)
    top_coat.parent = root
    bot_coat.parent = root

    # 3. Chamfered Hexagonal Active Ingredient Carrier Wafers + Calibration Rings
    act_mat_a = make_emissive_mat(f"{pfx}_Aceclofenac_Mat", 0x06B6D4, roughness=0.20, metallic=0.28, emit_strength=0.45)
    act_mat_b = make_emissive_mat(f"{pfx}_Paracetamol_Mat", 0x38BDF8, roughness=0.20, metallic=0.28, emit_strength=0.45)
    ring_mat  = make_emissive_mat(f"{pfx}_CalibRing_Mat",   0x7DD3FC, roughness=0.18, metallic=0.65, emit_strength=1.4)

    act_a = build_beveled_hex_wafer(f"{pfx}_COMP_ACTIVE_PRIMARY",   0.26, 0.14, col, act_mat_a)
    act_b = build_beveled_hex_wafer(f"{pfx}_COMP_ACTIVE_SECONDARY", 0.28, 0.16, col, act_mat_b)
    ring_a = build_calibration_ring(f"{pfx}_RING_ACTIVE_A", 0.34, 0.011, col, ring_mat)
    ring_b = build_calibration_ring(f"{pfx}_RING_ACTIVE_B", 0.36, 0.011, col, ring_mat)
    ring_a.parent = act_a
    ring_b.parent = act_b
    act_a.parent = root
    act_b.parent = root

    # 4. Compressed Matte Excipient Matrix Tablet + Containment Ring
    exc_mat = make_granular_matrix_mat(f"{pfx}_ExcipientMatrix_Mat", 0xEAE2CE)
    exc_obj = bpy.data.objects.new(f"{pfx}_COMP_EXCIPIENTS", ctm.build_tablet_mesh(f"{pfx}_EXC", spec, 0.78))
    exc_obj.data.materials.append(exc_mat)
    exc_obj.parent = root
    ctm.link_to_collection(exc_obj, col)

    exc_ring_mat = make_emissive_mat(f"{pfx}_ExcipRing_Mat", 0x94A3B8, roughness=0.28, metallic=0.72, emit_strength=0.65)
    exc_ring = build_stadium_scan_ring(f"{pfx}_RING_EXCIPIENTS", spec, 0.86, col, exc_ring_mat)
    exc_ring.parent = exc_obj

    # 5. Central Vertical Alignment Axis Spine
    axis_mat = make_emissive_mat(f"{pfx}_AxisSpine_Mat", 0x38BDF8, roughness=0.2, metallic=0.3, emit_strength=1.2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.008, depth=2.30, location=(0.0, 0.0, 0.0))
    axis_spine = bpy.context.active_object
    axis_spine.name = f"{pfx}_CENTRAL_AXIS"
    axis_spine.data.materials.append(axis_mat)
    axis_spine.parent = root
    ctm.link_to_collection(axis_spine, col)

    # 6. 18 Subtle Scientific Micro-Particles (lightweight octahedral specks orbiting gently)
    p_mat = make_emissive_mat(f"{pfx}_MicroParticle_Mat", 0x7DD3FC, roughness=0.1, metallic=0.1, emit_strength=2.8)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.018, location=(0, 0, 0))
    p_base = bpy.context.active_object
    p_mesh = p_base.data
    p_mesh.materials.append(p_mat)
    bpy.data.objects.remove(p_base, do_unlink=True)

    particles = []
    for i in range(18):
        ang = (i / 18.0) * math.pi * 2.0
        rad = 1.05 + (i % 3) * 0.26
        z_off = ((i % 5) - 2) * 0.34
        p_obj = bpy.data.objects.new(f"{pfx}_PARTICLE_{i:02d}", p_mesh)
        p_obj.parent = root
        ctm.link_to_collection(p_obj, col)
        particles.append((p_obj, ang, rad, z_off))

    # 7. Scientific 2-Tier Labels & Elbow Leader Callouts
    lbl_coat = create_scientific_label(
        f"{pfx}_LABEL_COATING",
        "OUTER FILM COATING",
        "Sunset Yellow FCF & Titanium Dioxide IP",
        col, 0xFBBF24,
    )
    lbl_act_a = create_scientific_label(
        f"{pfx}_LABEL_ACTIVE_A",
        "ACECLOFENAC IP — 100 mg",
        "Active Ingredient · NSAID (COX Inhibitor)",
        col, 0x22D3EE,
    )
    lbl_act_b = create_scientific_label(
        f"{pfx}_LABEL_ACTIVE_B",
        "PARACETAMOL IP — 325 mg*",
        "Active Ingredient · Analgesic (Acemiz PLUS Strip)",
        col, 0x38BDF8,
    )
    lbl_exc = create_scientific_label(
        f"{pfx}_LABEL_EXCIPIENTS",
        "INACTIVE EXCIPIENTS MATRIX (q.s.)",
        "Illustrative Core Base · Non-Active Tablet Matrix",
        col, 0xE2E8F0,
    )
    lbl_title = create_scientific_label(
        f"{pfx}_LABEL_TITLE",
        "ACEMIZ® — COMPOSITION EXPLORER",
        "Educational Exploded Visualization (Not Microscopic Scale)",
        col, 0xF8FAFC, sub_hex=0x93C5FD, align='CENTER',
    )

    line_coat, _  = create_elbow_callout(f"{pfx}_LINE_COATING",    (0.62, 0.0, 1.05),   (0.96, 0.0, 1.24),  (1.16, 0.0, 1.24),  col, 0xFBBF24)
    line_act_a, _ = create_elbow_callout(f"{pfx}_LINE_ACTIVE_A",   (-0.52, 0.0, 0.44), (-0.96, 0.0, 0.66), (-1.16, 0.0, 0.66), col, 0x22D3EE)
    line_act_b, _ = create_elbow_callout(f"{pfx}_LINE_ACTIVE_B",   (0.52, 0.0, 0.44),  (0.96, 0.0, 0.48),  (1.16, 0.0, 0.48),  col, 0x38BDF8)
    line_exc, _   = create_elbow_callout(f"{pfx}_LINE_EXCIPIENTS", (0.54, 0.0, -0.34), (0.96, 0.0, -0.44), (1.16, 0.0, -0.44), col, 0xCBD5E1)

    callouts = [
        (lbl_title,  (0.0,  -0.05, 1.82)),
        (lbl_coat,   (1.22,  0.0,  1.24)),
        (lbl_act_a,  (-1.22, 0.0,  0.66)),  # Left-side callout for balance (align RIGHT below)
        (lbl_act_b,  (1.22,  0.0,  0.48)),
        (lbl_exc,    (1.22,  0.0, -0.44)),
        (line_coat,  line_coat.location[:]),
        (line_act_a, line_act_a.location[:]),
        (line_act_b, line_act_b.location[:]),
        (line_exc,   line_exc.location[:]),
    ]
    bpy.data.objects.remove(lbl_act_a, do_unlink=True)
    lbl_act_a = create_scientific_label(
        f"{pfx}_LABEL_ACTIVE_A",
        "ACECLOFENAC IP — 100 mg",
        "Active Ingredient · NSAID (COX Inhibitor)",
        col, 0x22D3EE, align='RIGHT',
    )
    callouts[2] = (lbl_act_a, (-1.22, 0.0, 0.66))

    for o, _ in callouts:
        o.parent = root

    # ── KEYFRAME ANIMATION (360 Frames = 12.0s @ 30 FPS) ──────────────────────
    # Scene 1 (1–65): Intact Hero emerges from darkness + 360 rotation
    ca.key_transform(root, 1,   loc=(0, 0, -0.35), rot_deg=(24, 0, 0),   scale=0.85)
    ca.key_transform(root, 24,  loc=(0, 0, 0.0),   rot_deg=(30, 0, 95),  scale=1.0)
    ca.key_transform(root, 65,  loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    # Scene 2–3 (65–215): Smooth tilt down to crisp scientific elevation + orbital inspection
    ca.key_transform(root, 115, loc=(0, 0, 0.0),   rot_deg=(12, 0, 360), scale=1.0)
    ca.key_transform(root, 165, loc=(0, 0, 0.0),   rot_deg=(16, 0, 382), scale=1.0)
    ca.key_transform(root, 215, loc=(0, 0, 0.0),   rot_deg=(10, 0, 344), scale=1.0)
    # Scene 4 (215–280): Ingredient highlight focus
    ca.key_transform(root, 250, loc=(0, 0, 0.0),   rot_deg=(12, 0, 362), scale=1.0)
    ca.key_transform(root, 280, loc=(0, 0, 0.0),   rot_deg=(14, 0, 360), scale=1.0)
    # Scene 5 (280–360): Reassembly + Final 360 showcase rotation
    ca.key_transform(root, 322, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(root, 342, loc=(0, 0, 0.0),   rot_deg=(44, 0, 540), scale=1.0)
    ca.key_transform(root, 360, loc=(0, 0, 0.0),   rot_deg=(24, 0, 720), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    # Intact Hero visible Frames 1–102 and 322–360 (clean switch with hollow caps + X-ray shell)
    for fr, sc_v in ((1, 1.0), (96, 1.0), (104, 0.0001), (318, 0.0001), (324, 1.0), (360, 1.0)):
        ca.key_transform(hero_intact, fr, scale=sc_v)
    ca.apply_auto_bezier_interpolation(hero_intact.animation_data)

    # Glowing Scan Ring (hidden in Scene 1 intro -> ignites smoothly for Scene 2 X-Ray sweep across Z)
    ca.key_transform(scan_ring, 1,   loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(scan_ring, 58,  loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(scan_ring, 68,  loc=(0, 0, -0.45), scale=1.04)
    ca.key_transform(scan_ring, 95,  loc=(0, 0,  0.48), scale=1.04)
    ca.key_transform(scan_ring, 118, loc=(0, 0, -0.42), scale=1.04)
    ca.key_transform(scan_ring, 132, loc=(0, 0, -0.42), scale=0.0001)
    ca.key_transform(scan_ring, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_ring.animation_data)

    # X-Ray Translucent Shell active Frames 72–134
    for fr, sc_v in ((1, 0.0001), (72, 0.0001), (86, 1.01), (126, 1.01), (138, 0.0001), (360, 0.0001)):
        ca.key_transform(xray_shell, fr, scale=sc_v)
    ca.apply_auto_bezier_interpolation(xray_shell.animation_data)

    # Hollow Coating Caps (emerge at f=102, explode to Z=±1.05 at f=135..280, reassemble f=322)
    for obj, z_exp in ((top_coat, 1.05), (bot_coat, -1.05)):
        ca.key_transform(obj, 1,   loc=(0, 0, 0.0),   scale=0.0001)
        ca.key_transform(obj, 100, loc=(0, 0, 0.0),   scale=0.0001)
        ca.key_transform(obj, 106, loc=(0, 0, 0.0),   scale=1.0)
        ca.key_transform(obj, 148, loc=(0, 0, z_exp), scale=1.0)
        ca.key_transform(obj, 282, loc=(0, 0, z_exp), scale=1.0)
        ca.key_transform(obj, 318, loc=(0, 0, 0.0),   scale=1.0)
        ca.key_transform(obj, 326, loc=(0, 0, 0.0),   scale=0.0001)
        ca.key_transform(obj, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    # Active Ingredient Hexagonal Wafers (appear inside X-ray f=84, spread f=148, highlight pulse f=220..275)
    for a_obj, x_exp in ((act_a, -0.52), (act_b, 0.52)):
        ca.key_transform(a_obj, 1,   loc=(0, 0, 0.0),       rot_deg=(0, 0, 0),   scale=0.0001)
        ca.key_transform(a_obj, 82,  loc=(0, 0, 0.0),       rot_deg=(0, 0, 0),   scale=0.0001)
        ca.key_transform(a_obj, 102, loc=(x_exp * 0.5, 0, 0.08), rot_deg=(0, 0, 45), scale=0.72)
        ca.key_transform(a_obj, 148, loc=(x_exp, 0, 0.44),  rot_deg=(0, 0, 120), scale=1.0)
        ca.key_transform(a_obj, 245, loc=(x_exp, 0, 0.48),  rot_deg=(0, 0, 260), scale=1.18)
        ca.key_transform(a_obj, 282, loc=(x_exp, 0, 0.44),  rot_deg=(0, 0, 360), scale=1.0)
        ca.key_transform(a_obj, 316, loc=(0, 0, 0.0),       rot_deg=(0, 0, 360), scale=0.0001)
        ca.key_transform(a_obj, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(a_obj.animation_data)

    # Active ingredient glow ramp during Scene 4 Highlight
    for mat in (act_mat_a, act_mat_b):
        es = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for fr, v in ((1, 0.4), (210, 0.5), (245, 2.6), (282, 0.5), (360, 0.4)):
            es.default_value = v
            es.keyframe_insert("default_value", frame=fr)
        ca.apply_auto_bezier_interpolation(mat.node_tree.animation_data)

    # Excipient Core Matrix
    ca.key_transform(exc_obj, 1,   loc=(0, 0, 0.0),   scale=0.0001)
    ca.key_transform(exc_obj, 82,  loc=(0, 0, 0.0),   scale=0.0001)
    ca.key_transform(exc_obj, 102, loc=(0, 0, -0.05), scale=0.82)
    ca.key_transform(exc_obj, 148, loc=(0, 0, -0.34), scale=0.96)
    ca.key_transform(exc_obj, 282, loc=(0, 0, -0.34), scale=0.96)
    ca.key_transform(exc_obj, 316, loc=(0, 0, 0.0),   scale=0.0001)
    ca.key_transform(exc_obj, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(exc_obj.animation_data)

    # Vertical Central Alignment Axis
    for fr, sc_t in ((1, (1, 1, 0.0001)), (118, (1, 1, 0.0001)), (148, (1, 1, 1.0)), (282, (1, 1, 1.0)), (312, (1, 1, 0.0001)), (360, (1, 1, 0.0001))):
        ca.key_transform(axis_spine, fr, scale=sc_t)
    ca.apply_auto_bezier_interpolation(axis_spine.animation_data)

    # Floating Particles: awaken at f=80, orbit softly during f=130..280, converge inward at f=315
    for p_obj, ang, rad, z_off in particles:
        ca.key_transform(p_obj, 1,   loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(p_obj, 78,  loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(p_obj, 115, loc=(rad * 0.6 * math.cos(ang), rad * 0.6 * math.sin(ang), z_off * 0.5), scale=0.8)
        ca.key_transform(p_obj, 175, loc=(rad * math.cos(ang + 0.7), rad * math.sin(ang + 0.7), z_off), scale=1.0)
        ca.key_transform(p_obj, 250, loc=(rad * math.cos(ang + 1.5), rad * math.sin(ang + 1.5), z_off * 0.85), scale=1.0)
        ca.key_transform(p_obj, 295, loc=(rad * 0.35 * math.cos(ang + 2.1), rad * 0.35 * math.sin(ang + 2.1), 0.0), scale=0.6)
        ca.key_transform(p_obj, 318, loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(p_obj, 360, loc=(0, 0, 0), scale=0.0001)
        ca.apply_auto_bezier_interpolation(p_obj.animation_data)

    # Scientific Callout Labels & Leader Lines (visible during Scan end, Exploded & Highlight f=138..286)
    for obj, target_loc in callouts:
        ca.key_transform(obj, 1,   loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 132, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 152, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 282, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 298, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 360, loc=target_loc, scale=0.0001)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    # Cinematic Camera Rig
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 130, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 165, loc=(0.10, 0.0, 0.35))
    ca.key_transform(cam_target, 245, loc=(0.05, 0.0, 0.45))  # Focus toward Active layer
    ca.key_transform(cam_target, 320, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(-0.9, -4.9, 1.05))
    ca.key_transform(cam, 45,  loc=(0.25, -4.15, 0.92))  # Macro close-up
    ca.key_transform(cam, 105, loc=(0.30, -3.75, 0.88))  # X-Ray sweep
    ca.key_transform(cam, 165, loc=(-1.10, -10.30, 1.55)) # Orbit wide for exploded stack + left/right callouts
    ca.key_transform(cam, 215, loc=(1.20,  -10.10, 1.45))
    ca.key_transform(cam, 255, loc=(0.15,  -9.20, 1.25))  # Push in for Active highlight keeping full callouts framed
    ca.key_transform(cam, 325, loc=(0.15,  -3.95, 0.90))  # Reassembled close-up
    ca.key_transform(cam, 360, loc=(-0.25, -3.75, 0.85))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Scene 1: Cinematic Intro"),
        (65,  "Scene 2: Scientific Scan"),
        (132, "Scene 3: Exploded Composition"),
        (215, "Scene 4: Ingredient Highlight"),
        (282, "Scene 5: Reassembly & Finale"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_Composition.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_Composition.glb")
    cga.save_and_export(col, blend_path, glb_path)


# ══════════════════════════════════════════════════════════════════════════════
#  ANIMATION 2: CINEMATIC 3D TABLET CROSS-SECTION — ACEMIZ
# ══════════════════════════════════════════════════════════════════════════════
def build_acemiz_cross_section():
    key = "acemiz"
    spec = ctm.MEDICINES[key]
    pfx  = spec["prefix"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    studio_col, cam, cam_target, spot, rim, fill, bg = setup_dramatic_stage(ground_z=-1.95)
    animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(spec["collection"])

    # Subtle internal cavity accent point light active during Cutaway Reveal
    bpy.ops.object.light_add(type='POINT', location=(0.65, -0.85, 0.45))
    core_light = bpy.context.active_object
    core_light.name = "Cavity_Accent_Light"
    core_light.data.color = (0.55, 0.90, 1.0)
    core_light.data.shadow_soft_size = 0.25
    for fr, e in ((1, 0.0), (145, 0.0), (175, 160.0), (285, 160.0), (310, 0.0), (360, 0.0)):
        core_light.data.energy = e
        core_light.data.keyframe_insert("energy", frame=fr)
    ca.apply_auto_bezier_interpolation(core_light.data.animation_data)
    ctm.link_to_collection(core_light, studio_col)

    root = ca.create_empty(f"{pfx}_CS_ROOT", col, (0.0, 0.0, 0.0))

    # 1. Intact Original Tablet (Scene 1 & Scene 5 Restoration)
    outer_mat = ctm.make_tablet_material(f"{pfx}_OuterCoat_Mat", spec["tablet_hex"], spec["surface"])
    hero_intact = bpy.data.objects.new(f"{pfx}_CS_INTACT", ctm.build_tablet_mesh(f"{pfx}_CSI", spec, 1.08))
    hero_intact.data.materials.append(outer_mat)
    hero_intact.parent = root
    ctm.link_to_collection(hero_intact, col)

    # 2. Translucent X-Ray Shell + Sweeping Blue Scanning Plane (Scene 2)
    xray_mat = make_xray_hologram_mat(f"{pfx}_CSXRay_Mat", 0x38BDF8, alpha=0.22)
    xray_shell = bpy.data.objects.new(f"{pfx}_CS_XRAY_SHELL", ctm.build_tablet_mesh(f"{pfx}_CSXR", spec, 1.095))
    xray_shell.data.materials.append(xray_mat)
    xray_shell.parent = root
    ctm.link_to_collection(xray_shell, col)

    scan_mat = make_emissive_mat(f"{pfx}_CSLaser_Mat", 0x38BDF8, roughness=0.1, metallic=0.1, emit_strength=4.0)
    scan_ring = build_stadium_scan_ring(f"{pfx}_CS_SCAN_RING", spec, 1.15, col, scan_mat)
    scan_ring.rotation_euler = (0.0, math.radians(90.0), 0.0)
    scan_ring.parent = root

    # 3. Stepped Precision 3D Cutaway Architecture (EXACT Boolean Cavity + Matching Removable Wedge)
    bpy.ops.mesh.primitive_cube_add(size=2.6, location=(0.95, -0.95, 0.72))
    wedge_cutter = bpy.context.active_object
    wedge_cutter.name = "_WedgeCutterTmp"

    # 3A. Outer Film-Coating Shell (hollow wall 1.08 minus 0.925) split into Main & Wedge
    coat_main = bpy.data.objects.new(f"{pfx}_CS_COAT_MAIN", ctm.build_tablet_mesh(f"{pfx}_CM", spec, 1.08))
    coat_inner = bpy.data.objects.new(f"{pfx}_CS_CI", ctm.build_tablet_mesh(f"{pfx}_CI", spec, 0.925))
    bpy.context.scene.collection.objects.link(coat_main)
    bpy.context.scene.collection.objects.link(coat_inner)
    coat_main.data.materials.append(outer_mat)
    apply_boolean(coat_main, coat_inner, 'DIFFERENCE')
    bpy.data.objects.remove(coat_inner, do_unlink=True)

    coat_wedge = bpy.data.objects.new(f"{pfx}_CS_COAT_WEDGE", coat_main.data.copy())
    bpy.context.scene.collection.objects.link(coat_wedge)
    apply_boolean(coat_main, wedge_cutter, 'DIFFERENCE')
    apply_boolean(coat_wedge, wedge_cutter, 'INTERSECT')

    # 3B. Illustrative Matte Granular Inner Core Matrix (0.925) split into Main & Wedge
    core_mat = make_granular_matrix_mat(f"{pfx}_MatrixCore_Mat", 0xF2EBD9)
    core_main = bpy.data.objects.new(f"{pfx}_CS_CORE_MAIN", ctm.build_tablet_mesh(f"{pfx}_KM", spec, 0.925))
    bpy.context.scene.collection.objects.link(core_main)
    core_main.data.materials.append(core_mat)

    core_wedge = bpy.data.objects.new(f"{pfx}_CS_CORE_WEDGE", core_main.data.copy())
    bpy.context.scene.collection.objects.link(core_wedge)
    apply_boolean(core_main, wedge_cutter, 'DIFFERENCE')
    apply_boolean(core_wedge, wedge_cutter, 'INTERSECT')

    bpy.data.objects.remove(wedge_cutter, do_unlink=True)

    # Group Main cutaway vs Removable Wedge under clean empties
    wedge_group = ca.create_empty(f"{pfx}_WEDGE_GROUP", col, (0.0, 0.0, 0.0))
    wedge_group.parent = root
    for o in (coat_main, core_main):
        o.parent = root
        ctm.link_to_collection(o, col)
    for o in (coat_wedge, core_wedge):
        o.parent = wedge_group
        ctm.link_to_collection(o, col)

    # Subtle glowing internal Active Component Highlight Core inside cutaway step
    active_core_mat = make_emissive_mat(f"{pfx}_CSActiveCore_Mat", 0x22D3EE, roughness=0.22, metallic=0.2, emit_strength=0.95)
    inner_active = build_beveled_hex_wafer(f"{pfx}_CS_ACTIVE_ZONE", 0.22, 0.14, col, active_core_mat)
    inner_active.parent = root

    # 4. Virtual Cutting Plane Guide (translucent cyan laser sheet sweeping the wedge cut)
    bpy.ops.mesh.primitive_plane_add(size=1.4, location=(0.0, 0.0, 0.0))
    vplane = bpy.context.active_object
    vplane.name = f"{pfx}_VIRTUAL_CUTTER"
    vp_mat = make_emissive_mat(f"{pfx}_VirtualPlane_Mat", 0x38BDF8, roughness=0.05, metallic=0.1, emit_strength=2.8, alpha=0.28)
    vplane.data.materials.append(vp_mat)
    vplane.rotation_euler = (math.radians(90.0), 0.0, math.radians(-45.0))
    vplane.parent = root
    ctm.link_to_collection(vplane, col)

    # 5. Floating Scientific Cutaway Callouts
    lbl_cs_title = create_scientific_label(
        f"{pfx}_CS_LABEL_TITLE",
        "ACEMIZ® — ILLUSTRATIVE CROSS-SECTION",
        "Sectional Cutaway Visualization (Not Microscopic Scale)",
        col, 0xF8FAFC, sub_hex=0x93C5FD, align='CENTER',
    )
    lbl_coat = create_scientific_label(
        f"{pfx}_CS_LABEL_COAT",
        "OUTER FILM COATING",
        "Sunset Yellow FCF & TiO2 IP",
        col, 0xFBBF24, align='RIGHT',
    )
    lbl_matx = create_scientific_label(
        f"{pfx}_CS_LABEL_MATRIX",
        "ILLUSTRATIVE TABLET MATRIX",
        "Compressed Excipients (Illustrative Only)",
        col, 0xE2E8F0,
    )
    lbl_act = create_scientific_label(
        f"{pfx}_CS_LABEL_ACTIVE",
        "ACTIVE INGREDIENT REGION",
        "Aceclofenac 100mg / Paracetamol 325mg*",
        col, 0x22D3EE,
    )
    line_coat, _ = create_elbow_callout(f"{pfx}_CS_LINE_COAT",   (-0.55, 0.0, 0.25),  (-0.88, 0.0, 0.78), (-1.08, 0.0, 0.78), col, 0xFBBF24)
    line_matx, _ = create_elbow_callout(f"{pfx}_CS_LINE_MATRIX", (0.22, -0.18, 0.14), (0.86, 0.0, 0.74),  (1.10, 0.0, 0.74),  col, 0xCBD5E1)
    line_act,  _ = create_elbow_callout(f"{pfx}_CS_LINE_ACTIVE", (0.12, -0.05, 0.02), (0.86, 0.0, 0.08),  (1.10, 0.0, 0.08),  col, 0x22D3EE)

    cs_callouts = [
        (lbl_cs_title, (0.0,   -0.05, 1.48)),
        (lbl_coat,     (-1.14,  0.0,  0.78)),
        (lbl_matx,     (1.16,   0.0,  0.74)),
        (lbl_act,      (1.16,   0.0,  0.08)),
        (line_coat,    line_coat.location[:]),
        (line_matx,    line_matx.location[:]),
        (line_act,     line_act.location[:]),
    ]
    for o, _ in cs_callouts:
        o.parent = root

    # ── KEYFRAME ANIMATION (360 Frames = 12.0s @ 30 FPS) ──────────────────────
    # Scene 1 (1–75): Macro Tablet Reveal floating in dark cinematic stage
    ca.key_transform(root, 1,   loc=(0, 0, -0.25), rot_deg=(24, 0, 0),   scale=0.88)
    ca.key_transform(root, 35,  loc=(0, 0, 0.0),   rot_deg=(36, 0, 120), scale=1.0)
    ca.key_transform(root, 75,  loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    # Scene 2–4 (75–290): Smooth rotation & orbital angle showcasing X-ray & 3D Cutaway
    ca.key_transform(root, 145, loc=(0, 0, 0.0),   rot_deg=(20, 0, 345), scale=1.0)
    ca.key_transform(root, 205, loc=(0, 0, 0.0),   rot_deg=(26, 0, 376), scale=1.0)
    ca.key_transform(root, 260, loc=(0, 0, 0.0),   rot_deg=(18, 0, 336), scale=1.0)
    ca.key_transform(root, 295, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    # Scene 5 (295–360): Restoration & final 360 showcase rotation
    ca.key_transform(root, 330, loc=(0, 0, 0.0),   rot_deg=(42, 0, 540), scale=1.0)
    ca.key_transform(root, 360, loc=(0, 0, 0.0),   rot_deg=(24, 0, 720), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    # Intact Hero visible f=1..102 and f=310..360
    for fr, s in ((1, 1.0), (96, 1.0), (104, 0.0001), (306, 0.0001), (314, 1.0), (360, 1.0)):
        ca.key_transform(hero_intact, fr, scale=s)
    ca.apply_auto_bezier_interpolation(hero_intact.animation_data)

    # Blue Scanning Ring sweeps left-to-right across tablet during Scene 2 (f=74..134)
    ca.key_transform(scan_ring, 1,   loc=(-1.3, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_ring, 66,  loc=(-1.3, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_ring, 74,  loc=(-1.3, 0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_ring, 118, loc=(1.3,  0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_ring, 134, loc=(1.4,  0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_ring, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_ring.animation_data)

    # Translucent X-Ray Shell active Scene 2 (f=78..148)
    for fr, s in ((1, 0.0001), (78, 0.0001), (92, 1.01), (138, 1.01), (150, 0.0001), (360, 0.0001)):
        ca.key_transform(xray_shell, fr, scale=s)
    ca.apply_auto_bezier_interpolation(xray_shell.animation_data)

    # Cutaway Body + Core + Active Zone visible f=102..312
    for o in (coat_main, core_main, inner_active):
        for fr, s in ((1, 0.0001), (98, 0.0001), (106, 1.0), (304, 1.0), (312, 0.0001), (360, 0.0001)):
            ca.key_transform(o, fr, scale=s)
        ca.apply_auto_bezier_interpolation(o.animation_data)

    # Virtual Cutting Plane sweeps through wedge boundary (f=138..178)
    ca.key_transform(vplane, 1,   loc=(0.2, -0.2, 0.6), scale=0.0001)
    ca.key_transform(vplane, 136, loc=(0.2, -0.2, 0.6), scale=0.0001)
    ca.key_transform(vplane, 152, loc=(0.05, -0.05, 0.10), scale=1.0)
    ca.key_transform(vplane, 174, loc=(0.05, -0.05, -0.15), scale=1.0)
    ca.key_transform(vplane, 190, loc=(0.05, -0.05, -0.35), scale=0.0001)
    ca.key_transform(vplane, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(vplane.animation_data)

    # Matching Cutaway Wedge slides out smoothly (f=150..192), holds/floats forward (192..276), closes cleanly (276..308)
    ca.key_transform(wedge_group, 1,   loc=(0, 0, 0),            rot_deg=(0, 0, 0),   scale=0.0001)
    ca.key_transform(wedge_group, 98,  loc=(0, 0, 0),            rot_deg=(0, 0, 0),   scale=0.0001)
    ca.key_transform(wedge_group, 106, loc=(0, 0, 0),            rot_deg=(0, 0, 0),   scale=1.0)
    ca.key_transform(wedge_group, 150, loc=(0, 0, 0),            rot_deg=(0, 0, 0),   scale=1.0)
    ca.key_transform(wedge_group, 192, loc=(0.45, -0.68, -0.64), rot_deg=(12, 0, -16), scale=0.88)
    ca.key_transform(wedge_group, 276, loc=(0.45, -0.68, -0.64), rot_deg=(12, 0, -16), scale=0.88)
    ca.key_transform(wedge_group, 306, loc=(0, 0, 0),            rot_deg=(0, 0, 0),   scale=1.0)
    ca.key_transform(wedge_group, 314, loc=(0, 0, 0),            rot_deg=(0, 0, 0),   scale=0.0001)
    ca.key_transform(wedge_group, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(wedge_group.animation_data)

    # Callout labels visible during Cutaway inspection (f=178..278)
    for obj, target_loc in cs_callouts:
        ca.key_transform(obj, 1,   loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 174, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 192, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 274, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 290, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 360, loc=target_loc, scale=0.0001)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    # Camera Macro & Orbital Sweep
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 170, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 210, loc=(0.05, 0.0, 0.16))
    ca.key_transform(cam_target, 285, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(-0.75, -4.55, 0.98))
    ca.key_transform(cam, 45,  loc=(0.20,  -3.65, 0.82))  # Close macro
    ca.key_transform(cam, 110, loc=(0.35,  -3.65, 0.86))  # X-Ray sweep angle
    ca.key_transform(cam, 185, loc=(-0.80, -7.85, 1.45))  # Cutaway orbital left (all labels clear)
    ca.key_transform(cam, 245, loc=(1.05,  -7.75, 1.40))  # Cutaway orbital right
    ca.key_transform(cam, 315, loc=(0.15,  -4.45, 1.05))  # Restoration zoom out
    ca.key_transform(cam, 360, loc=(-0.20, -3.95, 0.92))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Scene 1: Macro Tablet Reveal"),
        (74,  "Scene 2: X-Ray Transition"),
        (150, "Scene 3: Cutaway Reveal"),
        (215, "Scene 4: Cutaway Inspection"),
        (290, "Scene 5: Restoration"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_CrossSection.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_CrossSection.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building Redesigned Acemiz Composition & Cross-Section")
    print("=" * 78)
    build_acemiz_composition()
    build_acemiz_cross_section()
    print("\n" + "=" * 78)
    print("ACEMIZ REDESIGN COMPLETE!")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
