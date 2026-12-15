r"""
Blender 5.2 LTS — Phase 1 Acemiz Remaining Premium Visualizations:
  1. Acemiz_CinematicReveal.blend / .glb  (Part 1: Cinematic Tablet Reveal)
  2. Acemiz_XRay.blend / .glb             (Part 2: Advanced X-Ray Visualization)
  3. Acemiz_Manufacturing.blend / .glb    (Part 5: Tablet Manufacturing Simulation)

Together with Acemiz_Composition and Acemiz_CrossSection in create_acemiz_redesign.py,
these deliver all 5 redesigned pharmaceutical visualization experiences for Acemiz.

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_acemiz_suite.py
"""

import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr


def smooth_obj(obj):
    if obj and obj.type == 'MESH' and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def make_stainless_steel_mat(name, base_hex=0xE2E8F0, roughness=0.24, metallic=0.72):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*ctm.hex_to_linear_rgb(base_hex), 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def configure_300_frames(sc):
    sc.frame_start = 1
    sc.frame_end = 300
    sc.frame_current = 1


# ══════════════════════════════════════════════════════════════════════════════
#  PART 1: CINEMATIC TABLET REVEAL — ACEMIZ (300 Frames = 10.0s @ 30 FPS)
# ══════════════════════════════════════════════════════════════════════════════
def build_acemiz_cinematic_reveal():
    key = "acemiz"
    spec = ctm.MEDICINES[key]
    pfx = spec["prefix"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-1.65)
    sc = bpy.context.scene
    configure_300_frames(sc)
    cam.data.dof.aperture_fstop = 3.8

    col = ctm.get_or_create_collection(spec["collection"])
    root = ca.create_empty(f"{pfx}_REVEAL_ROOT", col, (0.0, 0.0, 0.0))

    # Hero Glossy Film-Coated Acemiz Tablet
    coat_mat = ctm.make_tablet_material(f"{pfx}_CR_Coat_Mat", spec["tablet_hex"], spec["surface"])
    hero = bpy.data.objects.new(f"{pfx}_CR_HERO", ctm.build_tablet_mesh(f"{pfx}_CRH", spec, 1.12))
    hero.data.materials.append(coat_mat)
    hero.parent = root
    ctm.link_to_collection(hero, col)

    # Subtle cyan transition contour ring (ignites only at finale handoff into Composition)
    halo_mat = acr.make_emissive_mat(f"{pfx}_CR_Halo_Mat", 0x38BDF8, roughness=0.1, metallic=0.2, emit_strength=3.0)
    halo_ring = acr.build_stadium_scan_ring(f"{pfx}_CR_HALO_RING", spec, 1.22, col, halo_mat)
    halo_ring.parent = root

    # Clean floating Title HUD (kept upright in scene space, independent of tablet spin)
    lbl_title = acr.create_scientific_label(
        f"{pfx}_CR_LABEL_TITLE",
        "ACEMIZ® — FILM-COATED TABLET",
        "Aceclofenac IP 100 mg · Sunset Yellow Film Coating",
        col, 0xF8FAFC, sub_hex=0xFBBF24, align='CENTER',
    )

    # Moving Overhead Spotlight tracking the tablet across the dark stage
    trk_spot = spot.constraints.new(type='TRACK_TO')
    trk_spot.target = cam_target
    trk_spot.track_axis = 'TRACK_NEGATIVE_Z'
    trk_spot.up_axis = 'UP_Y'

    ca.key_transform(spot, 1,   loc=(-3.2, -2.2, 5.4))
    ca.key_transform(spot, 85,  loc=(0.2,  -1.8, 5.9))
    ca.key_transform(spot, 185, loc=(3.0,  -1.5, 5.5))
    ca.key_transform(spot, 255, loc=(0.4,  -1.6, 5.8))
    ca.key_transform(spot, 300, loc=(-0.4, -1.8, 5.8))
    ca.apply_auto_bezier_interpolation(spot.animation_data)

    for lgt, keys in (
        (spot, ((1, 0.0), (18, 350.0), (52, 2600.0), (265, 2500.0), (300, 2100.0))),
        (rim,  ((1, 0.0), (28, 160.0), (65, 1100.0), (265, 1100.0), (300, 950.0))),
        (fill, ((1, 0.0), (42, 120.0), (78, 560.0),  (265, 560.0),  (300, 500.0))),
    ):
        for fr, e in keys:
            lgt.data.energy = e
            lgt.data.keyframe_insert("energy", frame=fr)
        ca.apply_auto_bezier_interpolation(lgt.data.animation_data)

    if bg:
        s = bg.inputs["Strength"]
        for fr, v in ((1, 0.005), (25, 0.04), (65, 0.20), (275, 0.20), (300, 0.16)):
            s.default_value = v
            s.keyframe_insert("default_value", frame=fr)
        ca.apply_auto_bezier_interpolation(bpy.context.scene.world.node_tree.animation_data)

    # Tablet Reveal -> Macro Edge Showcase -> 360 Rotation
    ca.key_transform(root, 1,   loc=(0, 0, -0.22), rot_deg=(18, 0, -25), scale=0.88)
    ca.key_transform(root, 48,  loc=(0, 0, 0.0),   rot_deg=(28, 0, 35),  scale=1.0)
    ca.key_transform(root, 115, loc=(0, 0, 0.0),   rot_deg=(42, 0, 145), scale=1.0)
    ca.key_transform(root, 185, loc=(0, 0, 0.0),   rot_deg=(22, 0, 275), scale=1.0)
    ca.key_transform(root, 250, loc=(0, 0, 0.0),   rot_deg=(24, 0, 395), scale=1.0)
    ca.key_transform(root, 300, loc=(0, 0, 0.0),   rot_deg=(24, 0, 480), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    # Label reveal during showcase phase (f=150..278)
    for fr, sc_v in ((1, 0.0001), (144, 0.0001), (162, 1.0), (268, 1.0), (284, 0.0001), (300, 0.0001)):
        ca.key_transform(lbl_title, fr, loc=(0.0, 0.0, 0.96), scale=sc_v)
    ca.apply_auto_bezier_interpolation(lbl_title.animation_data)

    # Transition scan halo ring igniting smoothly at end (f=248..300)
    ca.key_transform(halo_ring, 1,   loc=(0, 0, -0.35), scale=0.0001)
    ca.key_transform(halo_ring, 240, loc=(0, 0, -0.35), scale=0.0001)
    ca.key_transform(halo_ring, 262, loc=(0, 0, 0.0),   scale=1.02)
    ca.key_transform(halo_ring, 300, loc=(0, 0, 0.35),  scale=1.06)
    ca.apply_auto_bezier_interpolation(halo_ring.animation_data)

    # Cinematic Camera Orbit -> Extreme Macro -> Pull-back
    ca.key_transform(cam, 1,   loc=(-1.45, -5.10, 1.15))
    ca.key_transform(cam, 55,  loc=(0.35,  -3.65, 0.90))
    ca.key_transform(cam, 105, loc=(-1.05, -2.55, 0.62))  # Macro edge / specular close-up
    ca.key_transform(cam, 148, loc=(0.95,  -2.65, 0.72))
    ca.key_transform(cam, 200, loc=(0.15,  -5.65, 1.18))  # HUD Pull-back
    ca.key_transform(cam, 265, loc=(-0.65, -5.25, 1.10))
    ca.key_transform(cam, 300, loc=(0.10,  -4.20, 0.96))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Scene 1: Spotlight Reveal"),
        (72,  "Scene 2: Macro Edge Inspection"),
        (150, "Scene 3: 360 Showcase"),
        (242, "Scene 4: Composition Handoff"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_CinematicReveal.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_CinematicReveal.glb")
    cga.save_and_export(col, blend_path, glb_path)


# ══════════════════════════════════════════════════════════════════════════════
#  PART 2: ADVANCED X-RAY VISUALIZATION — ACEMIZ (300 Frames = 10.0s @ 30 FPS)
# ══════════════════════════════════════════════════════════════════════════════
def build_acemiz_xray():
    key = "acemiz"
    spec = ctm.MEDICINES[key]
    pfx = spec["prefix"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-1.75)
    sc = bpy.context.scene
    configure_300_frames(sc)
    cam.data.dof.aperture_fstop = 5.0
    acr.animate_stage_lighting(bg, spot, rim, fill)

    col = ctm.get_or_create_collection(spec["collection"])
    root = ca.create_empty(f"{pfx}_XR_ROOT", col, (0.0, 0.0, 0.0))

    # 1. Original Glossy Capsule (gradual alpha fade in Blender shader + timed hide in GLB)
    hero_mat = ctm.make_tablet_material(f"{pfx}_XR_HeroCoat_Mat", spec["tablet_hex"], spec["surface"])
    hero_mat.blend_method = 'BLEND' if hasattr(hero_mat, 'blend_method') else 'OPAQUE'
    hero_bsdf = hero_mat.node_tree.nodes["Principled BSDF"]
    hero_obj = bpy.data.objects.new(f"{pfx}_XR_HERO", ctm.build_tablet_mesh(f"{pfx}_XRH", spec, 1.10))
    hero_obj.data.materials.append(hero_mat)
    hero_obj.parent = root
    ctm.link_to_collection(hero_obj, col)

    # 2. Translucent Fresnel X-Ray Shell + Internal Matrix Outline + Active Carrier
    xray_mat = acr.make_xray_hologram_mat(f"{pfx}_XR_OuterHologram_Mat", 0x22D3EE, alpha=0.26)
    xray_shell = bpy.data.objects.new(f"{pfx}_XR_SHELL", ctm.build_tablet_mesh(f"{pfx}_XRS", spec, 1.11))
    xray_shell.data.materials.append(xray_mat)
    xray_shell.parent = root
    ctm.link_to_collection(xray_shell, col)

    core_mat = acr.make_xray_hologram_mat(f"{pfx}_XR_CoreOutline_Mat", 0x93C5FD, alpha=0.20)
    core_obj = bpy.data.objects.new(f"{pfx}_XR_MATRIX", ctm.build_tablet_mesh(f"{pfx}_XRM", spec, 0.86))
    core_obj.data.materials.append(core_mat)
    core_obj.parent = root
    ctm.link_to_collection(core_obj, col)

    act_mat = acr.make_emissive_mat(f"{pfx}_XR_ActiveCore_Mat", 0x38BDF8, roughness=0.2, metallic=0.2, emit_strength=1.5)
    act_a = acr.build_beveled_hex_wafer(f"{pfx}_XR_ACTIVE_A", 0.24, 0.14, col, act_mat)
    act_b = acr.build_beveled_hex_wafer(f"{pfx}_XR_ACTIVE_B", 0.26, 0.15, col, act_mat)
    act_a.location = (-0.42, 0.0, 0.0)
    act_b.location = (0.42,  0.0, 0.0)
    act_a.parent = root
    act_b.parent = root

    # 3. Luminous Vertical Scanning Beam Frame + Curtain Plane sweeping X-axis
    beam_mat = acr.make_emissive_mat(f"{pfx}_XR_Beam_Mat", 0x38BDF8, roughness=0.05, metallic=0.1, emit_strength=4.0, alpha=0.35)
    bpy.ops.mesh.primitive_plane_add(size=1.35, location=(0.0, 0.0, 0.0))
    scan_plane = bpy.context.active_object
    scan_plane.name = f"{pfx}_XR_SCAN_BEAM"
    scan_plane.data.materials.append(beam_mat)
    scan_plane.rotation_euler = (0.0, math.radians(90.0), 0.0)
    scan_plane.parent = root
    ctm.link_to_collection(scan_plane, col)

    ring_mat = acr.make_emissive_mat(f"{pfx}_XR_Ring_Mat", 0x7DD3FC, roughness=0.1, metallic=0.2, emit_strength=3.6)
    scan_ring = acr.build_stadium_scan_ring(f"{pfx}_XR_SCAN_RING", spec, 1.15, col, ring_mat)
    scan_ring.parent = root

    # 4. Scientific Annotations framed inside 16:9 safe margins
    lbl_title = acr.create_scientific_label(
        f"{pfx}_XR_LABEL_TITLE",
        "ACEMIZ® — ILLUSTRATIVE X-RAY SCAN",
        "Holographic Boundary & Internal Visualization (Not Microscopic Scale)",
        col, 0xF8FAFC, sub_hex=0x7DD3FC, align='CENTER',
    )
    lbl_coat = acr.create_scientific_label(
        f"{pfx}_XR_LABEL_COAT",
        "OUTER FILM COATING",
        "Translucent Boundary Envelope",
        col, 0xFBBF24, align='RIGHT',
    )
    lbl_mat = acr.create_scientific_label(
        f"{pfx}_XR_LABEL_MATRIX",
        "ILLUSTRATIVE INTERNAL MATRIX",
        "Compressed Excipients Region",
        col, 0xE2E8F0,
    )
    lbl_act = acr.create_scientific_label(
        f"{pfx}_XR_LABEL_ACTIVE",
        "ACTIVE INGREDIENT REGION",
        "Aceclofenac 100mg · Paracetamol 325mg*",
        col, 0x22D3EE,
    )

    line_coat, _ = acr.create_elbow_callout(f"{pfx}_XR_LINE_COAT",   (-0.55, 0.0, 0.30), (-0.84, 0.0, 0.80), (-1.04, 0.0, 0.80), col, 0xFBBF24)
    line_mat,  _ = acr.create_elbow_callout(f"{pfx}_XR_LINE_MATRIX", (0.28,  0.0, 0.20), (0.86,  0.0, 0.72), (1.12,  0.0, 0.72), col, 0xCBD5E1)
    line_act,  _ = acr.create_elbow_callout(f"{pfx}_XR_LINE_ACTIVE", (0.42,  0.0, 0.00), (0.94,  0.0, -0.28),(1.16,  0.0, -0.28), col, 0x22D3EE)

    xr_callouts = [
        (lbl_title, (0.0,  -0.05, 1.48)),
        (lbl_coat,  (-1.09, 0.0,  0.80)),
        (lbl_mat,   (1.18,  0.0,  0.72)),
        (lbl_act,   (1.22,  0.0, -0.28)),
        (line_coat, line_coat.location[:]),
        (line_mat,  line_mat.location[:]),
        (line_act,  line_act.location[:]),
    ]
    for o, _ in xr_callouts:
        o.parent = root

    # Keyframes (300 frames = 10.0s)
    ca.key_transform(root, 1,   loc=(0, 0, -0.15), rot_deg=(24, 0, 0),   scale=0.92)
    ca.key_transform(root, 48,  loc=(0, 0, 0.0),   rot_deg=(26, 0, 45),  scale=1.0)
    ca.key_transform(root, 105, loc=(0, 0, 0.0),   rot_deg=(24, 0, 0),   scale=1.0)
    ca.key_transform(root, 165, loc=(0, 0, 0.0),   rot_deg=(28, 0, -30), scale=1.0)
    ca.key_transform(root, 220, loc=(0, 0, 0.0),   rot_deg=(22, 0, 25),  scale=1.0)
    ca.key_transform(root, 275, loc=(0, 0, 0.0),   rot_deg=(26, 0, 360), scale=1.0)
    ca.key_transform(root, 300, loc=(0, 0, 0.0),   rot_deg=(24, 0, 380), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    # Gradual Blender Alpha dissolve + timed visibility
    alp = hero_bsdf.inputs["Alpha"]
    for fr, a_val in ((1, 1.0), (54, 1.0), (105, 0.0), (222, 0.0), (272, 1.0), (300, 1.0)):
        alp.default_value = a_val
        alp.keyframe_insert("default_value", frame=fr)
    ca.apply_auto_bezier_interpolation(hero_mat.node_tree.animation_data)

    for fr, sc_v in ((1, 1.0), (96, 1.0), (106, 0.0001), (220, 0.0001), (232, 1.0), (300, 1.0)):
        ca.key_transform(hero_obj, fr, scale=sc_v)
    ca.apply_auto_bezier_interpolation(hero_obj.animation_data)

    # Internal X-ray shell, matrix, active wafers active f=58..268
    for o in (xray_shell, core_obj):
        for fr, sc_v in ((1, 0.0001), (56, 0.0001), (78, 1.0), (242, 1.0), (266, 0.0001), (300, 0.0001)):
            ca.key_transform(o, fr, scale=sc_v)
        ca.apply_auto_bezier_interpolation(o.animation_data)

    for a_obj, ax in ((act_a, -0.42), (act_b, 0.42)):
        for fr, sc_v, rz in ((1, 0.0001, 0), (62, 0.0001, 0), (84, 1.0, 45), (165, 1.12, 180), (235, 1.0, 315), (262, 0.0001, 360), (300, 0.0001, 360)):
            ca.key_transform(a_obj, fr, loc=(ax, 0.0, 0.0), rot_deg=(0, 0, rz), scale=sc_v)
        ca.apply_auto_bezier_interpolation(a_obj.animation_data)

    # Scanning beam sweeps left-to-right (f=52..118) and restores back right-to-left (f=222..276)
    ca.key_transform(scan_plane, 1,   loc=(-1.35, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_plane, 48,  loc=(-1.35, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_plane, 58,  loc=(-1.20, 0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_plane, 114, loc=(1.25,  0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_plane, 126, loc=(1.35,  0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_plane, 218, loc=(1.35,  0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_plane, 228, loc=(1.20,  0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_plane, 272, loc=(-1.20, 0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_plane, 282, loc=(-1.35, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_plane, 300, scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_plane.animation_data)

    ca.key_transform(scan_ring, 1,   loc=(0, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_ring, 52,  loc=(-1.20, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_ring, 62,  loc=(-1.05, 0, 0), rot_deg=(0, 90, 0), scale=0.95)
    ca.key_transform(scan_ring, 114, loc=(1.10,  0, 0), rot_deg=(0, 90, 0), scale=0.95)
    ca.key_transform(scan_ring, 124, loc=(1.20,  0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_ring, 300, scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_ring.animation_data)

    for obj, target_loc in xr_callouts:
        ca.key_transform(obj, 1,   loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 102, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 122, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 222, loc=target_loc, scale=1.0)
        ca.key_transform(obj, 240, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, 300, loc=target_loc, scale=0.0001)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    ca.key_transform(cam, 1,   loc=(-0.6, -4.40, 0.95))
    ca.key_transform(cam, 55,  loc=(0.2,  -3.65, 0.85))
    ca.key_transform(cam, 125, loc=(-0.80, -9.65, 1.65))  # Orbit wide to showcase all annotations cleanly
    ca.key_transform(cam, 195, loc=(0.90,  -9.55, 1.60))
    ca.key_transform(cam, 265, loc=(0.20,  -4.20, 0.96))
    ca.key_transform(cam, 300, loc=(-0.15, -4.05, 0.92))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Scene 1: Original Tablet"),
        (52,  "Scene 2: Scanning Beam & Transition"),
        (120, "Scene 3: Internal X-Ray & Annotations"),
        (225, "Scene 4: Tablet Restoration"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_XRay.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_XRay.glb")
    cga.save_and_export(col, blend_path, glb_path)


# ══════════════════════════════════════════════════════════════════════════════
#  PART 5: TABLET MANUFACTURING SIMULATION — ACEMIZ (360 Frames = 12.0s)
# ══════════════════════════════════════════════════════════════════════════════
def build_acemiz_manufacturing():
    key = "acemiz"
    spec = ctm.MEDICINES[key]
    pfx = spec["prefix"]
    layout = ca.get_strip_layout(key, spec)
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.50)
    cam.data.dof.aperture_fstop = 4.8
    acr.animate_stage_lighting(bg, spot, rim, fill)

    col = ctm.get_or_create_collection(spec["collection"])
    root = ca.create_empty(f"{pfx}_MFG_ROOT", col, (0.0, 0.0, 0.0))

    steel_mat   = make_stainless_steel_mat(f"{pfx}_MFG_Steel_Mat",   0xE2E8F0, roughness=0.22, metallic=0.72)
    chrome_mat  = make_stainless_steel_mat(f"{pfx}_MFG_Chrome_Mat",  0xF8FAFC, roughness=0.14, metallic=0.82)
    dark_steel  = make_stainless_steel_mat(f"{pfx}_MFG_DarkStl_Mat", 0x475569, roughness=0.30, metallic=0.68)
    glass_mat   = acr.make_xray_hologram_mat(f"{pfx}_MFG_Glass_Mat", 0x93C5FD, alpha=0.22)
    act_p_mat   = acr.make_emissive_mat(f"{pfx}_MFG_ActPart_Mat", 0x06B6D4, roughness=0.22, metallic=0.25, emit_strength=0.9)
    exc_p_mat   = acr.make_granular_matrix_mat(f"{pfx}_MFG_ExcPart_Mat", 0xEAE2CE)
    mist_mat    = acr.make_emissive_mat(f"{pfx}_MFG_Mist_Mat", spec["tablet_hex"], roughness=0.2, metallic=0.05, emit_strength=1.4, alpha=0.35)
    coat_mat    = ctm.make_tablet_material(f"{pfx}_MFG_Coat_Mat", spec["tablet_hex"], spec["surface"])

    # Educational disclaimer HUD (framed neatly top-center)
    lbl_title = acr.create_scientific_label(
        f"{pfx}_MFG_LABEL_TITLE",
        "ACEMIZ® — TABLET MANUFACTURING FLOW",
        "Illustrative Educational Simulation (Not Manufacturer Plant Equipment)",
        col, 0xF8FAFC, sub_hex=0x93C5FD, align='CENTER',
    )
    lbl_title.parent = root

    # Stage 1: Twin Precision Feed Hoppers (Left=Active, Right=Excipients)
    hoppers = []
    for hname, hx in ((f"{pfx}_MFG_HOPPER_ACTIVE", -0.82), (f"{pfx}_MFG_HOPPER_EXCIP", 0.82)):
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.16, radius2=0.52, depth=0.78, location=(0, 0, 0))
        hp = bpy.context.active_object
        hp.name = hname
        smooth_obj(hp)
        hp.data.materials.append(steel_mat)
        hp.parent = root
        ctm.link_to_collection(hp, col)
        hoppers.append((hp, hx))

    # Dosing Particles (Chamfered Hex Active Granules + Granular Excipient Pellets)
    granules = []
    for i in range(6):
        g_obj = acr.build_beveled_hex_wafer(f"{pfx}_MFG_ACT_GRAN_{i:02d}", 0.085, 0.05, col, act_p_mat)
        g_obj.parent = root
        granules.append((g_obj, -0.82 + ((i % 3) - 1) * 0.14, (i // 3) * 0.12 - 0.06, i))
    for i in range(6):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.085, depth=0.065, location=(0, 0, 0))
        e_obj = bpy.context.active_object
        e_obj.name = f"{pfx}_MFG_EXC_GRAN_{i:02d}"
        e_obj.data.materials.append(exc_p_mat)
        e_obj.parent = root
        ctm.link_to_collection(e_obj, col)
        granules.append((e_obj, 0.82 + ((i % 3) - 1) * 0.14, (i // 3) * 0.12 - 0.06, i + 6))

    # Stage 2: Tilted V-Blender Chamber with Observation Collar
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.72, depth=1.25, location=(0, 0, 0))
    mixer_body = bpy.context.active_object
    mixer_body.name = f"{pfx}_MFG_MIXER_CHAMBER"
    smooth_obj(mixer_body)
    mixer_body.data.materials.append(steel_mat)
    mixer_body.parent = root
    ctm.link_to_collection(mixer_body, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.75, depth=0.38, location=(0, 0, 0))
    mixer_win = bpy.context.active_object
    mixer_win.name = f"{pfx}_MFG_MIXER_WINDOW"
    smooth_obj(mixer_win)
    mixer_win.data.materials.append(glass_mat)
    mixer_win.parent = mixer_body
    ctm.link_to_collection(mixer_win, col)

    # Stage 3: Rotary Tablet Press Station (Die Base + Upper Punch + Lower Punch)
    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=1.28, depth=0.22, location=(0, 0, 0))
    die_table = bpy.context.active_object
    die_table.name = f"{pfx}_MFG_DIE_TABLE"
    smooth_obj(die_table)
    die_table.data.materials.append(dark_steel)
    die_table.parent = root
    ctm.link_to_collection(die_table, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.38, depth=0.95, location=(0, 0, 0))
    upper_punch = bpy.context.active_object
    upper_punch.name = f"{pfx}_MFG_UPPER_PUNCH"
    bev_up = upper_punch.modifiers.new("Bevel", 'BEVEL')
    bev_up.width = 0.03
    bev_up.segments = 2
    bev_up.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = upper_punch
    bpy.ops.object.modifier_apply(modifier=bev_up.name)
    smooth_obj(upper_punch)
    upper_punch.data.materials.append(chrome_mat)
    upper_punch.parent = root
    ctm.link_to_collection(upper_punch, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.38, depth=0.75, location=(0, 0, 0))
    lower_punch = bpy.context.active_object
    lower_punch.name = f"{pfx}_MFG_LOWER_PUNCH"
    smooth_obj(lower_punch)
    lower_punch.data.materials.append(chrome_mat)
    lower_punch.parent = root
    ctm.link_to_collection(lower_punch, col)

    # Compressed Uncoated Core Tablet
    raw_core = bpy.data.objects.new(f"{pfx}_MFG_RAW_CORE", ctm.build_tablet_mesh(f"{pfx}_MFGRC", spec, 1.0))
    raw_core.data.materials.append(exc_p_mat)
    raw_core.parent = root
    ctm.link_to_collection(raw_core, col)

    # Stage 4: Twin Film-Coating Atomizer Nozzles & Soft Mist Beams
    nozzles = []
    mists = []
    for side_lbl, nx, rz in (("L", -1.18, -32.0), ("R", 1.18, 32.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.075, depth=0.42, location=(0, 0, 0))
        nz = bpy.context.active_object
        nz.name = f"{pfx}_MFG_NOZZLE_{side_lbl}"
        smooth_obj(nz)
        nz.data.materials.append(chrome_mat)
        nz.parent = root
        ctm.link_to_collection(nz, col)
        nozzles.append((nz, nx, rz))

        bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.22, radius2=0.035, depth=0.68, location=(0, 0, 0))
        ms = bpy.context.active_object
        ms.name = f"{pfx}_MFG_SPRAY_{side_lbl}"
        smooth_obj(ms)
        ms.data.materials.append(mist_mat)
        ms.parent = root
        ctm.link_to_collection(ms, col)
        mists.append((ms, nx * 0.68, rz))

    # Coated Finished Tablet Hero
    coated_hero = bpy.data.objects.new(f"{pfx}_MFG_COATED_TABLET", ctm.build_tablet_mesh(f"{pfx}_MFGCT", spec, 1.06))
    coated_hero.data.materials.append(coat_mat)
    coated_hero.parent = root
    ctm.link_to_collection(coated_hero, col)

    # Stage 5: Existing Complete Acemiz Blister Strip (4+2+4 layout)
    strip_root, pkt_objs, dome_objs, _, _, foil_objs, is_alu = cga.create_strip_assembly_parts(key, spec, col, layout)
    strip_root.parent = root

    # ── KEYFRAME ANIMATION (360 Frames = 12.0s @ 30 FPS) ──────────────────────
    # Stage Labels & Camera Sweep
    for fr, sc_v in ((1, 0.0001), (12, 1.0), (268, 1.0), (284, 0.0001), (360, 0.0001)):
        ca.key_transform(lbl_title, fr, loc=(0.0, 0.0, 2.05), scale=sc_v)
    ca.apply_auto_bezier_interpolation(lbl_title.animation_data)

    # Stage 1: Hoppers (visible f=1..72, scale out cleanly f=82)
    for hp, hx in hoppers:
        ca.key_transform(hp, 1,  loc=(hx, 0, 1.05), scale=1.0)
        ca.key_transform(hp, 66, loc=(hx, 0, 1.05), scale=1.0)
        ca.key_transform(hp, 82, loc=(hx, 0, 1.35), scale=0.0001)
        ca.key_transform(hp, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(hp.animation_data)

    # Granules pour down from hoppers into mixer chamber -> compress into core (f=1..148)
    for g_obj, gx, gy, idx in granules:
        ang_mix = (idx / 12.0) * math.pi * 2.0
        ca.key_transform(g_obj, 1,   loc=(gx, gy, 1.35), rot_deg=(0, 0, 0), scale=1.0)
        ca.key_transform(g_obj, 42,  loc=(gx * 0.45, gy, 0.25), rot_deg=(45, 90, 60), scale=1.0)
        ca.key_transform(g_obj, 78,  loc=(0.35 * math.cos(ang_mix), 0.35 * math.sin(ang_mix), -0.05), rot_deg=(120, 180, 90), scale=1.0)
        ca.key_transform(g_obj, 118, loc=(0.25 * math.cos(ang_mix + 2.8), 0.25 * math.sin(ang_mix + 2.8), 0.05), rot_deg=(240, 280, 180), scale=0.95)
        ca.key_transform(g_obj, 144, loc=(0.0, 0.0, -0.05), scale=0.0001)
        ca.key_transform(g_obj, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(g_obj.animation_data)

    # Stage 2: V-Blender Mixing Chamber (f=45..138)
    ca.key_transform(mixer_body, 1,   loc=(0, 0, -0.10), rot_deg=(20, 0, 0),   scale=0.0001)
    ca.key_transform(mixer_body, 45,  loc=(0, 0, -0.10), rot_deg=(20, 0, 0),   scale=0.0001)
    ca.key_transform(mixer_body, 62,  loc=(0, 0, -0.10), rot_deg=(28, 12, 0),  scale=1.0)
    ca.key_transform(mixer_body, 95,  loc=(0, 0, -0.10), rot_deg=(28, -22, 180), scale=1.0)
    ca.key_transform(mixer_body, 126, loc=(0, 0, -0.10), rot_deg=(20, 0, 360), scale=1.0)
    ca.key_transform(mixer_body, 142, loc=(0, 0, -0.10), rot_deg=(20, 0, 360), scale=0.0001)
    ca.key_transform(mixer_body, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(mixer_body.animation_data)

    # Stage 3: Rotary Die Compression Station (f=130..215)
    ca.key_transform(die_table, 1,   loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(die_table, 126, loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(die_table, 140, loc=(0, 0, -0.45), scale=1.0)
    ca.key_transform(die_table, 198, loc=(0, 0, -0.45), scale=1.0)
    ca.key_transform(die_table, 214, loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(die_table, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(die_table.animation_data)

    # Upper & Lower Punches plunge cleanly
    ca.key_transform(upper_punch, 1,   loc=(0, 0, 1.05), scale=0.0001)
    ca.key_transform(upper_punch, 128, loc=(0, 0, 1.05), scale=0.0001)
    ca.key_transform(upper_punch, 142, loc=(0, 0, 0.95), scale=1.0)
    ca.key_transform(upper_punch, 174, loc=(0, 0, 0.44), scale=1.0)  # Compression stroke flush on core!
    ca.key_transform(upper_punch, 196, loc=(0, 0, 1.02), scale=1.0)
    ca.key_transform(upper_punch, 212, loc=(0, 0, 1.25), scale=0.0001)
    ca.key_transform(upper_punch, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(upper_punch.animation_data)

    ca.key_transform(lower_punch, 1,   loc=(0, 0, -0.85), scale=0.0001)
    ca.key_transform(lower_punch, 128, loc=(0, 0, -0.85), scale=0.0001)
    ca.key_transform(lower_punch, 142, loc=(0, 0, -0.78), scale=1.0)
    ca.key_transform(lower_punch, 174, loc=(0, 0, -0.78), scale=1.0)
    ca.key_transform(lower_punch, 194, loc=(0, 0, -0.34), scale=1.0)  # Ejects formed core
    ca.key_transform(lower_punch, 212, loc=(0, 0, -0.85), scale=0.0001)
    ca.key_transform(lower_punch, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(lower_punch.animation_data)

    # Uncoated Core compresses into tablet (hidden f=1..136, emerges smoothly at compression f=148..248)
    ca.key_transform(raw_core, 1,   loc=(0, 0, -0.14), rot_deg=(18, 0, 0),   scale=0.0001)
    ca.key_transform(raw_core, 136, loc=(0, 0, -0.14), rot_deg=(18, 0, 0),   scale=0.0001)
    ca.key_transform(raw_core, 152, loc=(0, 0, -0.14), rot_deg=(18, 0, 0),   scale=(1.0, 1.0, 1.40))
    ca.key_transform(raw_core, 174, loc=(0, 0, -0.22), rot_deg=(18, 0, 0),   scale=(1.0, 1.0, 1.0))
    ca.key_transform(raw_core, 198, loc=(0, 0, 0.08),  rot_deg=(24, 0, 60),  scale=1.0)
    ca.key_transform(raw_core, 232, loc=(0, 0, 0.0),   rot_deg=(26, 0, 180), scale=1.0)
    ca.key_transform(raw_core, 248, loc=(0, 0, 0.0),   rot_deg=(26, 0, 220), scale=0.0001)
    ca.key_transform(raw_core, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(raw_core.animation_data)

    # Stage 4: Film Coating Spray Nozzles & Fine Mist Streams (f=208..268)
    for nz, nx, rz in nozzles:
        ca.key_transform(nz, 1,   loc=(nx, 0, 0.95), rot_deg=(0, rz, 0), scale=0.0001)
        ca.key_transform(nz, 204, loc=(nx, 0, 0.95), rot_deg=(0, rz, 0), scale=0.0001)
        ca.key_transform(nz, 216, loc=(nx, 0, 0.86), rot_deg=(0, rz, 0), scale=1.0)
        ca.key_transform(nz, 256, loc=(nx, 0, 0.86), rot_deg=(0, rz, 0), scale=1.0)
        ca.key_transform(nz, 268, loc=(nx, 0, 0.98), rot_deg=(0, rz, 0), scale=0.0001)
        ca.key_transform(nz, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(nz.animation_data)

    for ms, mx, rz in mists:
        ca.key_transform(ms, 1,   loc=(mx, 0, 0.56), rot_deg=(0, rz, 0), scale=0.0001)
        ca.key_transform(ms, 214, loc=(mx, 0, 0.56), rot_deg=(0, rz, 0), scale=0.0001)
        ca.key_transform(ms, 224, loc=(mx, 0, 0.54), rot_deg=(0, rz, 0), scale=1.0)
        ca.key_transform(ms, 254, loc=(mx, 0, 0.54), rot_deg=(0, rz, 0), scale=1.0)
        ca.key_transform(ms, 264, loc=(mx, 0, 0.56), rot_deg=(0, rz, 0), scale=0.0001)
        ca.key_transform(ms, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(ms.animation_data)

    # Finished Coated Acemiz Hero Tablet (f=244..312 -> glides cleanly into blister strip!)
    ca.key_transform(coated_hero, 1,   loc=(0, 0, 0), rot_deg=(28, 0, 220), scale=0.0001)
    ca.key_transform(coated_hero, 240, loc=(0, 0, 0), rot_deg=(28, 0, 220), scale=0.0001)
    ca.key_transform(coated_hero, 252, loc=(0, 0, 0), rot_deg=(26, 0, 260), scale=1.08)
    ca.key_transform(coated_hero, 282, loc=(0, 0, 0), rot_deg=(22, 0, 360), scale=1.12)
    ca.key_transform(coated_hero, 304, loc=(0, 0, 0), rot_deg=(12, 0, 360), scale=0.0001)
    ca.key_transform(coated_hero, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(coated_hero.animation_data)

    # Stage 5: Exact Finalized Acemiz 4+2+4 Blister Strip Assembly (f=296..360)
    ca.key_transform(strip_root, 1,   loc=(0, 0, 0), rot_deg=(0, 0, 0),   scale=0.0001)
    ca.key_transform(strip_root, 294, loc=(0, 0, 0), rot_deg=(0, 0, 0),   scale=0.0001)
    ca.key_transform(strip_root, 312, loc=(0, 0, 0), rot_deg=(-8, 0, -12), scale=1.0)
    ca.key_transform(strip_root, 360, loc=(0, 0, 0), rot_deg=(-10, 0, 24), scale=1.0)
    ca.apply_auto_bezier_interpolation(strip_root.animation_data)

    # Camera Framing across all 5 manufacturing stages + blister strip finale
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.35))
    ca.key_transform(cam_target, 130, loc=(0.0, 0.0, 0.10))
    ca.key_transform(cam_target, 210, loc=(0.0, 0.0, 0.25))
    ca.key_transform(cam_target, 280, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(-0.6, -6.40, 1.35))
    ca.key_transform(cam, 75,  loc=(0.45, -5.85, 1.15))
    ca.key_transform(cam, 155, loc=(-0.75, -5.20, 1.10))  # Rotary compression press close-up
    ca.key_transform(cam, 235, loc=(0.65, -5.15, 1.10))   # Coating nozzles view
    ca.key_transform(cam, 285, loc=(0.20, -4.40, 0.95))   # Coated hero tablet
    ca.key_transform(cam, 335, loc=(0.35, -12.20, 1.85))  # Complete 10-tablet blister strip showcase
    ca.key_transform(cam, 360, loc=(-0.30, -11.90, 1.75))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Stage 1: Ingredient Dosing"),
        (60,  "Stage 2: Chamber Mixing"),
        (135, "Stage 3: Die Compression"),
        (210, "Stage 4: Film Coating"),
        (285, "Stage 5: Blister Strip Reveal"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_Manufacturing.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_Manufacturing.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building Acemiz Cinematic Reveal, X-Ray & Manufacturing")
    print("=" * 78)
    build_acemiz_cinematic_reveal()
    build_acemiz_xray()
    build_acemiz_manufacturing()
    print("\n" + "=" * 78)
    print("ACEMIZ PHASE-1 SUITE COMPLETE!")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
