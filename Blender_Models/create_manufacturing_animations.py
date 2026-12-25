r"""
Blender 5.2 LTS — 9-Stage Formulation-Aware Pharmaceutical Manufacturing Animations (All 5 Medicines)

Creates separate `.blend` projects and animated `.glb` exports for all five medicines:
  - Animations/Acemiz/Blender/Acemiz_Manufacturing.blend                (+ GLB)
  - Animations/Meftal_250_DT/Blender/Meftal_250_DT_Manufacturing.blend  (+ GLB)
  - Animations/Melecobalamine/Blender/Melecobalamine_Manufacturing.blend(+ GLB)
  - Animations/Montair/Blender/Montair_Manufacturing.blend              (+ GLB)
  - Animations/Zincovit/Blender/Zincovit_Manufacturing.blend            (+ GLB)

9 Educational Stages (Frames 1–480 @ 30 FPS = 16.0s):
  1. Raw Material Preparation  (f 1–50)
  2. Ingredient Mixing         (f 50–105)
  3. Powder Granulation        (f 105–155)
  4. Tablet Compression        (f 155–210) — Bilayer double compression for Montair
  5. Tablet Formation          (f 210–255)
  6. Coating / Polishing       (f 255–305) — Film coat / Sugar coat / De-dusting if uncoated
  7. Quality Inspection        (f 305–350)
  8. Blister Packaging         (f 350–415) — Medicine-specific pockets & foil seal
  9. Finished Medicine Strip   (f 415–480)

Note: Uses `create_strip_assembly_parts` with physical geometry scale/translation keyframes
(no Principled BSDF Alpha=0 keyframes) so all cavities and metallic foil stay 100% visible in GLB.

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_manufacturing_animations.py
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

FPS = 30
FRAME_START = 1
FRAME_END = 480

# Formulation-authentic manufacturing metadata (illustrative educational process)
MFG_SPECS = {
    "acemiz": {
        "folder": "Acemiz",
        "title": "ACEMIZ — 9-STAGE MANUFACTURING FLOW",
        "subtitle": "Educational Process · Film-Coated Oblong Tablet (10-Tab Blister)",
        "processType": "coated_film",
        "stage6Label": "Stage 6: Aqueous Film Coating Spray",
        "activeHex": 0x06B6D4,
        "coreHex": 0xF3EDE0,
    },
    "meftal": {
        "folder": "Meftal_250_DT",
        "title": "MEFTAL 250 DT — 9-STAGE MANUFACTURING FLOW",
        "subtitle": "Educational Process · Uncoated Dispersible Tablet (4-2-4 Strip)",
        "processType": "uncoated_dedust",
        "stage6Label": "Stage 6: De-Dusting (Uncoated Dispersible)",
        "activeHex": 0xF59E0B,
        "coreHex": 0xF6E27A,
    },
    "melecobalamine": {
        "folder": "Melecobalamine",
        "title": "MELECOBALAMINE — 9-STAGE MANUFACTURING FLOW",
        "subtitle": "Educational Process · Light-Shielded Sugar-Coated Tablet (3x5 Strip)",
        "processType": "coated_sugar",
        "stage6Label": "Stage 6: Deep-Red Sugar Coating Pan",
        "activeHex": 0xEC4899,
        "coreHex": 0xF7EBE8,
    },
    "montair": {
        "folder": "Montair",
        "title": "MONTAIR — 9-STAGE MANUFACTURING FLOW",
        "subtitle": "Educational Process · Bilayer Uncoated Tablet (Alu-Alu 3x5)",
        "processType": "bilayer_uncoated",
        "stage6Label": "Stage 6: Bilayer Polish & Moisture Inspection",
        "activeHex": 0x14B8A6,
        "coreHex": 0xF6F2EA,
    },
    "zincovit": {
        "folder": "Zincovit",
        "title": "ZINCOVIT — 9-STAGE MANUFACTURING FLOW",
        "subtitle": "Educational Process · Multinutrient Glazed Tablet (Alu-Alu 3x5)",
        "processType": "coated_glaze",
        "stage6Label": "Stage 6: Dark-Green Polymer & Wax Glazing",
        "activeHex": 0x22C55E,
        "coreHex": 0x5C4838,
    },
}


def smooth_obj(obj):
    if obj and obj.type == 'MESH':
        for poly in obj.data.polygons:
            poly.use_smooth = True


def make_metal_mat(name, hex_col, roughness=0.22, metallic=0.78):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgb = ctm.hex_to_linear_rgb(hex_col)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def build_medicine_manufacturing(key):
    spec = ctm.MEDICINES[key]
    mcfg = MFG_SPECS[key]
    pfx = spec["prefix"]
    layout = ca.get_strip_layout(key, spec)
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(mcfg["folder"])

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-(layout["foil_h"] * 0.5 + 1.05))
    cga.configure_eevee(FRAME_START, FRAME_END)
    cam.data.dof.use_dof = False
    acr.animate_stage_lighting(bg, spot, rim, fill)
    # Bright studio highlight across Stages 8-9 (Blister Packaging & Strip Flip)
    spot.data.energy = 2400
    spot.data.keyframe_insert(data_path="energy", frame=360)
    spot.data.energy = 3200
    spot.data.keyframe_insert(data_path="energy", frame=480)
    fill.data.energy = 1100
    fill.data.keyframe_insert(data_path="energy", frame=480)

    col = ctm.get_or_create_collection(spec["collection"])
    root = ca.create_empty(f"{pfx}_MFG9_ROOT", col, (0.0, 0.0, 0.0))

    steel_mat = make_metal_mat(f"{pfx}_MFG_Steel", 0xDCE6F2, roughness=0.22, metallic=0.75)
    chrome_mat = make_metal_mat(f"{pfx}_MFG_Chrome", 0xF8FAFC, roughness=0.14, metallic=0.86)
    dark_steel = make_metal_mat(f"{pfx}_MFG_DarkSteel", 0x334155, roughness=0.34, metallic=0.65)
    glass_mat = acr.make_xray_hologram_mat(f"{pfx}_MFG_Glass", 0x93C5FD, alpha=0.24)
    act_mat = acr.make_emissive_mat(f"{pfx}_MFG_ActivePowder", mcfg["activeHex"], roughness=0.25, metallic=0.20, emit_strength=0.85)
    exc_mat = acr.make_granular_matrix_mat(f"{pfx}_MFG_ExcipPowder", mcfg["coreHex"])
    gran_mat = acr.make_granular_matrix_mat(f"{pfx}_MFG_GranuleBed", mcfg["coreHex"])
    mist_mat = acr.make_emissive_mat(f"{pfx}_MFG_Mist", spec["tablet_hex"], roughness=0.22, metallic=0.05, emit_strength=1.35, alpha=0.45)
    laser_mat = acr.make_emissive_mat(f"{pfx}_MFG_InspectLaser", 0x22D3EE, roughness=0.15, metallic=0.10, emit_strength=2.2, alpha=0.55)
    ring_mat = acr.make_emissive_mat(f"{pfx}_MFG_InspectRing", 0x10B981, roughness=0.2, metallic=0.4, emit_strength=1.6)

    # Top Title Banner
    lbl_title = acr.create_scientific_label(
        f"{pfx}_MFG9_TITLE",
        mcfg["title"],
        mcfg["subtitle"],
        col, 0xF8FAFC, sub_hex=0x38BDF8, align='CENTER',
    )
    lbl_title.parent = root

    # Stage 1: Raw Material Hoppers (Active + Excipient) & Weigh Tray
    hoppers = []
    for lbl, hx in (("ACTIVE", -0.88), ("EXCIP", 0.88)):
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.16, radius2=0.52, depth=0.76, location=(0, 0, 0))
        hp = bpy.context.active_object
        hp.name = f"{pfx}_MFG_HOPPER_{lbl}"
        smooth_obj(hp)
        hp.data.materials.append(steel_mat)
        hp.parent = root
        ctm.link_to_collection(hp, col)
        hoppers.append((hp, hx))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    weigh_tray = bpy.context.active_object
    weigh_tray.name = f"{pfx}_MFG_WEIGH_TRAY"
    weigh_tray.scale = (2.10, 1.10, 0.08)
    bpy.context.view_layer.objects.active = weigh_tray
    bpy.ops.object.transform_apply(scale=True)
    weigh_tray.data.materials.append(dark_steel)
    weigh_tray.parent = root
    ctm.link_to_collection(weigh_tray, col)

    # Powder / Granule Particles (8 active chamfered wafers + 8 excipient cylinders)
    particles = []
    for i in range(8):
        g_obj = acr.build_beveled_hex_wafer(f"{pfx}_MFG_ACT_G_{i:02d}", 0.085, 0.055, col, act_mat)
        g_obj.parent = root
        particles.append((g_obj, -0.88 + ((i % 4) - 1.5) * 0.12, (i // 4 - 0.5) * 0.14, i, True))
    for i in range(8):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.085, depth=0.06, location=(0, 0, 0))
        e_obj = bpy.context.active_object
        e_obj.name = f"{pfx}_MFG_EXC_G_{i:02d}"
        e_obj.data.materials.append(exc_mat)
        e_obj.parent = root
        ctm.link_to_collection(e_obj, col)
        particles.append((e_obj, 0.88 + ((i % 4) - 1.5) * 0.12, (i // 4 - 0.5) * 0.14, i + 8, False))

    # Stage 2: V-Blender Chamber with Observation Collar
    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=0.72, depth=1.22, location=(0, 0, 0))
    mixer_body = bpy.context.active_object
    mixer_body.name = f"{pfx}_MFG_MIXER"
    smooth_obj(mixer_body)
    mixer_body.data.materials.append(steel_mat)
    mixer_body.parent = root
    ctm.link_to_collection(mixer_body, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=0.74, depth=0.34, location=(0, 0, 0))
    mixer_win = bpy.context.active_object
    mixer_win.name = f"{pfx}_MFG_MIXER_WIN"
    smooth_obj(mixer_win)
    mixer_win.data.materials.append(glass_mat)
    mixer_win.parent = mixer_body
    ctm.link_to_collection(mixer_win, col)

    # Stage 3: Fluidized Granulation Bowl & Vibrating Sieve Ring
    bpy.ops.mesh.primitive_cone_add(vertices=44, radius1=0.58, radius2=0.92, depth=0.82, location=(0, 0, 0))
    gran_bowl = bpy.context.active_object
    gran_bowl.name = f"{pfx}_MFG_GRANULATOR"
    smooth_obj(gran_bowl)
    gran_bowl.data.materials.append(steel_mat)
    gran_bowl.parent = root
    ctm.link_to_collection(gran_bowl, col)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.045, location=(0, 0, 0))
    sieve_ring = bpy.context.active_object
    sieve_ring.name = f"{pfx}_MFG_SIEVE_RING"
    smooth_obj(sieve_ring)
    sieve_ring.data.materials.append(chrome_mat)
    sieve_ring.parent = gran_bowl
    ctm.link_to_collection(sieve_ring, col)

    # Stage 4: Rotary Die Compression Press (Die Table + Upper Punch + Lower Punch)
    bpy.ops.mesh.primitive_cylinder_add(vertices=52, radius=1.28, depth=0.22, location=(0, 0, 0))
    die_table = bpy.context.active_object
    die_table.name = f"{pfx}_MFG_DIE_TABLE"
    smooth_obj(die_table)
    die_table.data.materials.append(dark_steel)
    die_table.parent = root
    ctm.link_to_collection(die_table, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=0.40, depth=0.95, location=(0, 0, 0))
    upper_punch = bpy.context.active_object
    upper_punch.name = f"{pfx}_MFG_UPPER_PUNCH"
    smooth_obj(upper_punch)
    upper_punch.data.materials.append(chrome_mat)
    upper_punch.parent = root
    ctm.link_to_collection(upper_punch, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=0.40, depth=0.75, location=(0, 0, 0))
    lower_punch = bpy.context.active_object
    lower_punch.name = f"{pfx}_MFG_LOWER_PUNCH"
    smooth_obj(lower_punch)
    lower_punch.data.materials.append(chrome_mat)
    lower_punch.parent = root
    ctm.link_to_collection(lower_punch, col)

    # Compressed Core / Bilayer Pre-Core + Exact Medicine Hero Tablet
    tab_mats = ca.create_medicine_tablet_materials(spec)
    core_mesh = ctm.build_tablet_mesh(f"{pfx}_MFG_CORE_M", spec, 0.98)
    core_obj = bpy.data.objects.new(f"{pfx}_MFG_CORE_TABLET", core_mesh)
    core_obj.data.materials.append(gran_mat)
    core_obj.parent = root
    ctm.link_to_collection(core_obj, col)

    hero_mesh = ctm.build_tablet_mesh(f"{pfx}_MFG_HERO_M", spec, 1.08)
    ca.assign_tablet_materials(hero_mesh, tab_mats, spec["is_bilayer"])
    hero_obj = bpy.data.objects.new(f"{pfx}_MFG_FINISHED_TABLET", hero_mesh)
    hero_obj.parent = root
    ctm.link_to_collection(hero_obj, col)

    # Stage 6: Formulation-Aware Hardware (Spray Nozzles for Coated, Brush Rollers for Uncoated)
    is_coated = mcfg["processType"] in ("coated_film", "coated_sugar", "coated_glaze")
    coat_hw = []
    for side_lbl, nx, rz in (("L", -1.16, -32.0), ("R", 1.16, 32.0)):
        if is_coated:
            bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.075, depth=0.42, location=(0, 0, 0))
            nz = bpy.context.active_object
            nz.name = f"{pfx}_MFG_NOZZLE_{side_lbl}"
            smooth_obj(nz)
            nz.data.materials.append(chrome_mat)
            nz.parent = root
            ctm.link_to_collection(nz, col)
            bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.23, radius2=0.035, depth=0.68, location=(0, 0, 0))
            ms = bpy.context.active_object
            ms.name = f"{pfx}_MFG_SPRAY_{side_lbl}"
            smooth_obj(ms)
            ms.data.materials.append(mist_mat)
            ms.parent = root
            ctm.link_to_collection(ms, col)
            coat_hw.append((nz, ms, nx, rz))
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.14, depth=0.65, location=(0, 0, 0))
            br = bpy.context.active_object
            br.name = f"{pfx}_MFG_DEDUST_{side_lbl}"
            smooth_obj(br)
            br.data.materials.append(chrome_mat)
            br.parent = root
            ctm.link_to_collection(br, col)
            coat_hw.append((br, None, nx * 0.86, 0.0))

    # Stage 7: Optical Vision Quality Inspection Rig
    bpy.ops.mesh.primitive_torus_add(major_radius=0.88, minor_radius=0.032, location=(0, 0, 0))
    inspect_ring = bpy.context.active_object
    inspect_ring.name = f"{pfx}_MFG_QC_RING"
    smooth_obj(inspect_ring)
    inspect_ring.data.materials.append(ring_mat)
    inspect_ring.parent = root
    ctm.link_to_collection(inspect_ring, col)

    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.68, radius2=0.06, depth=0.95, location=(0, 0, 0))
    qc_beam = bpy.context.active_object
    qc_beam.name = f"{pfx}_MFG_QC_BEAM"
    smooth_obj(qc_beam)
    qc_beam.data.materials.append(laser_mat)
    qc_beam.parent = root
    ctm.link_to_collection(qc_beam, col)

    # Stages 8–9: Exact Medicine-Specific Blister Strip Assembly Parts
    strip_root, pkt_objs, dome_objs, _, _, foil_objs, is_alu = cga.create_strip_assembly_parts(key, spec, col, layout)
    strip_root.parent = root

    # ── KEYFRAME CHOREOGRAPHY (Frames 1–480) ─────────────────────────────────
    # Top banner visible across manufacturing sequence before final strip panorama
    for fr, sc_v in ((1, 0.0001), (12, 1.0), (355, 1.0), (372, 0.0001), (480, 0.0001)):
        ca.key_transform(lbl_title, fr, loc=(0.0, 0.0, 2.05), scale=sc_v)
    ca.apply_auto_bezier_interpolation(lbl_title.animation_data)

    # Stage 1: Raw Hoppers & Weigh Tray (f 1–55)
    for hp, hx in hoppers:
        ca.key_transform(hp, 1, loc=(hx, 0, 1.08), scale=1.0)
        ca.key_transform(hp, 46, loc=(hx, 0, 1.08), scale=1.0)
        ca.key_transform(hp, 58, loc=(hx, 0, 1.38), scale=0.0001)
        ca.key_transform(hp, 480, scale=0.0001)
        ca.apply_auto_bezier_interpolation(hp.animation_data)

    ca.key_transform(weigh_tray, 1, loc=(0, 0, -0.35), scale=1.0)
    ca.key_transform(weigh_tray, 46, loc=(0, 0, -0.35), scale=1.0)
    ca.key_transform(weigh_tray, 58, loc=(0, 0, -0.55), scale=0.0001)
    ca.key_transform(weigh_tray, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(weigh_tray.animation_data)

    # Granules pour (f 1–50) -> swirl in V-Blender (f 50–105) -> vibrate in Granulator (f 105–155) -> enter Die (f 165)
    for g_obj, gx, gy, idx, is_act in particles:
        ang = (idx / 16.0) * math.pi * 2.0
        ca.key_transform(g_obj, 1, loc=(gx, gy, 1.25), rot_deg=(0, 0, 0), scale=1.0)
        ca.key_transform(g_obj, 36, loc=(gx * 0.65, gy, -0.18), rot_deg=(30, 60, 40), scale=1.0)
        ca.key_transform(g_obj, 62, loc=(0.38 * math.cos(ang), 0.38 * math.sin(ang), -0.05), rot_deg=(110, 160, 90), scale=1.0)
        ca.key_transform(g_obj, 98, loc=(0.28 * math.cos(ang + 3.1), 0.28 * math.sin(ang + 3.1), 0.08), rot_deg=(240, 300, 190), scale=0.95)
        ca.key_transform(g_obj, 128, loc=(0.34 * math.cos(ang + 4.4), 0.34 * math.sin(ang + 4.4), -0.02 + 0.06 * ((idx % 3) - 1)), rot_deg=(300, 40, 260), scale=0.92)
        z_die = 0.06 if (key == "montair" and is_act) else -0.06
        ca.key_transform(g_obj, 155, loc=(0.12 * math.cos(ang), 0.12 * math.sin(ang), z_die), rot_deg=(360, 90, 360), scale=0.82)
        ca.key_transform(g_obj, 170, loc=(0, 0, -0.10), scale=0.0001)
        ca.key_transform(g_obj, 480, scale=0.0001)
        ca.apply_auto_bezier_interpolation(g_obj.animation_data)

    # Stage 2: V-Blender Mixing Chamber (f 48–108)
    ca.key_transform(mixer_body, 1, loc=(0, 0, -0.08), rot_deg=(20, 0, 0), scale=0.0001)
    ca.key_transform(mixer_body, 48, loc=(0, 0, -0.08), rot_deg=(20, 0, 0), scale=0.0001)
    ca.key_transform(mixer_body, 62, loc=(0, 0, -0.08), rot_deg=(28, 16, 0), scale=1.0)
    ca.key_transform(mixer_body, 82, loc=(0, 0, -0.08), rot_deg=(28, -22, 180), scale=1.0)
    ca.key_transform(mixer_body, 100, loc=(0, 0, -0.08), rot_deg=(20, 0, 360), scale=1.0)
    ca.key_transform(mixer_body, 110, loc=(0, 0, -0.08), rot_deg=(20, 0, 360), scale=0.0001)
    ca.key_transform(mixer_body, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(mixer_body.animation_data)

    # Stage 3: Granulator Bowl & Vibrating Sieve (f 104–160)
    ca.key_transform(gran_bowl, 1, loc=(0, 0, -0.04), rot_deg=(0, 0, 0), scale=0.0001)
    ca.key_transform(gran_bowl, 104, loc=(0, 0, -0.04), rot_deg=(0, 0, 0), scale=0.0001)
    ca.key_transform(gran_bowl, 116, loc=(0, 0, -0.04), rot_deg=(4, 0, 20), scale=1.0)
    ca.key_transform(gran_bowl, 132, loc=(0, 0, 0.04), rot_deg=(-4, 3, 95), scale=1.0)
    ca.key_transform(gran_bowl, 148, loc=(0, 0, -0.02), rot_deg=(3, -3, 180), scale=1.0)
    ca.key_transform(gran_bowl, 160, loc=(0, 0, -0.02), rot_deg=(0, 0, 220), scale=0.0001)
    ca.key_transform(gran_bowl, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(gran_bowl.animation_data)

    # Stage 4: Rotary Tablet Press Compression (f 152–220)
    ca.key_transform(die_table, 1, loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(die_table, 152, loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(die_table, 164, loc=(0, 0, -0.45), scale=1.0)
    ca.key_transform(die_table, 210, loc=(0, 0, -0.45), scale=1.0)
    ca.key_transform(die_table, 222, loc=(0, 0, -0.45), scale=0.0001)
    ca.key_transform(die_table, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(die_table.animation_data)

    ca.key_transform(upper_punch, 1, loc=(0, 0, 1.05), scale=0.0001)
    ca.key_transform(upper_punch, 154, loc=(0, 0, 1.05), scale=0.0001)
    ca.key_transform(upper_punch, 166, loc=(0, 0, 0.96), scale=1.0)
    if key == "montair":
        # Bilayer first tamp + final main compression stroke
        ca.key_transform(upper_punch, 180, loc=(0, 0, 0.60), scale=1.0)
        ca.key_transform(upper_punch, 188, loc=(0, 0, 0.85), scale=1.0)
        ca.key_transform(upper_punch, 198, loc=(0, 0, 0.44), scale=1.0)
    else:
        ca.key_transform(upper_punch, 192, loc=(0, 0, 0.44), scale=1.0)
    ca.key_transform(upper_punch, 210, loc=(0, 0, 1.04), scale=1.0)
    ca.key_transform(upper_punch, 222, loc=(0, 0, 1.25), scale=0.0001)
    ca.key_transform(upper_punch, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(upper_punch.animation_data)

    ca.key_transform(lower_punch, 1, loc=(0, 0, -0.85), scale=0.0001)
    ca.key_transform(lower_punch, 154, loc=(0, 0, -0.85), scale=0.0001)
    ca.key_transform(lower_punch, 166, loc=(0, 0, -0.78), scale=1.0)
    ca.key_transform(lower_punch, 195, loc=(0, 0, -0.78), scale=1.0)
    ca.key_transform(lower_punch, 212, loc=(0, 0, -0.32), scale=1.0)
    ca.key_transform(lower_punch, 222, loc=(0, 0, -0.85), scale=0.0001)
    ca.key_transform(lower_punch, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(lower_punch.animation_data)

    # Stage 5: Uncoated Core Emerges & Rotates (f 168–265)
    ca.key_transform(core_obj, 1, loc=(0, 0, -0.14), rot_deg=(20, 0, 0), scale=0.0001)
    ca.key_transform(core_obj, 162, loc=(0, 0, -0.14), rot_deg=(20, 0, 0), scale=0.0001)
    ca.key_transform(core_obj, 174, loc=(0, 0, -0.14), rot_deg=(20, 0, 0), scale=(1.0, 1.0, 1.38))
    ca.key_transform(core_obj, 196, loc=(0, 0, -0.20), rot_deg=(20, 0, 0), scale=(1.0, 1.0, 1.0))
    ca.key_transform(core_obj, 215, loc=(0, 0, 0.06), rot_deg=(25, 0, 45), scale=1.0)
    ca.key_transform(core_obj, 252, loc=(0, 0, 0.0), rot_deg=(26, 0, 210), scale=1.0)
    ca.key_transform(core_obj, 272, loc=(0, 0, 0.0), rot_deg=(26, 0, 250), scale=0.0001)
    ca.key_transform(core_obj, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(core_obj.animation_data)

    # Stage 6: Coating Spray / Sugar Pan OR De-dusting Brushing Rollers (f 252–306)
    for hw_primary, hw_mist, nx, rz in coat_hw:
        if hw_mist is not None:
            ca.key_transform(hw_primary, 1, loc=(nx, 0, 0.96), rot_deg=(0, rz, 0), scale=0.0001)
            ca.key_transform(hw_primary, 252, loc=(nx, 0, 0.96), rot_deg=(0, rz, 0), scale=0.0001)
            ca.key_transform(hw_primary, 264, loc=(nx, 0, 0.85), rot_deg=(0, rz, 0), scale=1.0)
            ca.key_transform(hw_primary, 296, loc=(nx, 0, 0.85), rot_deg=(0, rz, 0), scale=1.0)
            ca.key_transform(hw_primary, 308, loc=(nx, 0, 0.98), rot_deg=(0, rz, 0), scale=0.0001)
            ca.key_transform(hw_primary, 480, scale=0.0001)
            ca.apply_auto_bezier_interpolation(hw_primary.animation_data)

            ca.key_transform(hw_mist, 1, loc=(nx * 0.68, 0, 0.56), rot_deg=(0, rz, 0), scale=0.0001)
            ca.key_transform(hw_mist, 258, loc=(nx * 0.68, 0, 0.56), rot_deg=(0, rz, 0), scale=0.0001)
            ca.key_transform(hw_mist, 268, loc=(nx * 0.68, 0, 0.53), rot_deg=(0, rz, 0), scale=1.0)
            ca.key_transform(hw_mist, 294, loc=(nx * 0.68, 0, 0.53), rot_deg=(0, rz, 0), scale=1.0)
            ca.key_transform(hw_mist, 304, loc=(nx * 0.68, 0, 0.56), rot_deg=(0, rz, 0), scale=0.0001)
            ca.key_transform(hw_mist, 480, scale=0.0001)
            ca.apply_auto_bezier_interpolation(hw_mist.animation_data)
        else:
            ca.key_transform(hw_primary, 1, loc=(nx, 0, 0.0), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(hw_primary, 252, loc=(nx, 0, 0.0), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(hw_primary, 264, loc=(nx * 0.72, 0, 0.0), rot_deg=(90, 180, 0), scale=1.0)
            ca.key_transform(hw_primary, 296, loc=(nx * 0.72, 0, 0.0), rot_deg=(90, 540, 0), scale=1.0)
            ca.key_transform(hw_primary, 308, loc=(nx, 0, 0.0), rot_deg=(90, 720, 0), scale=0.0001)
            ca.key_transform(hw_primary, 480, scale=0.0001)
            ca.apply_auto_bezier_interpolation(hw_primary.animation_data)

    # Finished Coated/Polished Hero Tablet (f 266–358) -> feeds into Stage 8 Blister Packaging
    first_x, first_y, first_z = pkt_objs[0][1]
    hero_to_pkt = layout["tab_scale"] / 1.08
    ca.key_transform(hero_obj, 1, loc=(0, 0, 0), rot_deg=(26, 0, 240), scale=0.0001)
    ca.key_transform(hero_obj, 262, loc=(0, 0, 0), rot_deg=(26, 0, 240), scale=0.0001)
    ca.key_transform(hero_obj, 274, loc=(0, 0, 0), rot_deg=(26, 0, 280), scale=1.0)
    ca.key_transform(hero_obj, 305, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.06)
    ca.key_transform(hero_obj, 345, loc=(0, 0, 0), rot_deg=(20, 0, 520), scale=1.06)
    ca.key_transform(hero_obj, 358, loc=(first_x, first_y, first_z), rot_deg=(90, 0, 540), scale=hero_to_pkt)
    ca.key_transform(hero_obj, 362, scale=0.0001)
    ca.key_transform(hero_obj, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(hero_obj.animation_data)

    # Stage 7: Quality Inspection Optical Vision Ring & Laser Sweep (f 304–352)
    ca.key_transform(inspect_ring, 1, loc=(0, 0, -0.35), rot_deg=(0, 0, 0), scale=0.0001)
    ca.key_transform(inspect_ring, 304, loc=(0, 0, -0.35), rot_deg=(0, 0, 0), scale=0.0001)
    ca.key_transform(inspect_ring, 314, loc=(0, 0, 0.0), rot_deg=(0, 0, 0), scale=1.0)
    ca.key_transform(inspect_ring, 342, loc=(0, 0, 0.0), rot_deg=(0, 0, 180), scale=1.0)
    ca.key_transform(inspect_ring, 352, loc=(0, 0, 0.0), rot_deg=(0, 0, 220), scale=0.0001)
    ca.key_transform(inspect_ring, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(inspect_ring.animation_data)

    ca.key_transform(qc_beam, 1, loc=(0, 0, 0.65), scale=0.0001)
    ca.key_transform(qc_beam, 306, loc=(0, 0, 0.65), scale=0.0001)
    ca.key_transform(qc_beam, 316, loc=(-0.35, 0, 0.55), scale=1.0)
    ca.key_transform(qc_beam, 330, loc=(0.35, 0, 0.55), scale=1.0)
    ca.key_transform(qc_beam, 342, loc=(0.0, 0, 0.55), scale=1.0)
    ca.key_transform(qc_beam, 352, loc=(0.0, 0, 0.65), scale=0.0001)
    ca.key_transform(qc_beam, 480, scale=0.0001)
    ca.apply_auto_bezier_interpolation(qc_beam.animation_data)

    # Stage 8: Blister Packaging Array + Cavities + Foil Seal (f 352–422)
    num_tabs = len(pkt_objs)
    for idx, (p_obj, (px, py, pz)) in enumerate(pkt_objs):
        if idx == 0:
            ca.key_transform(p_obj, 1, loc=(px, py, pz), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, 358, loc=(px, py, pz), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, 362, loc=(px, py, pz), rot_deg=(90, 0, 0), scale=1.0)
        else:
            sf = 354 + int(((idx - 1) / max(1, num_tabs - 1)) * 22)
            ca.key_transform(p_obj, 1, loc=(0, py - 0.15, 0), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, sf, loc=(0, py - 0.15, 0), rot_deg=(90, 0, 0), scale=0.0001)
            ca.key_transform(p_obj, sf + 12, loc=(px, py, pz), rot_deg=(90, 0, 0), scale=1.0)
        if is_alu:
            ca.key_transform(p_obj, 405, scale=1.0)
            ca.key_transform(p_obj, 412, scale=0.72)
        else:
            ca.key_transform(p_obj, 480, scale=1.0)
        ca.apply_auto_bezier_interpolation(p_obj.animation_data)

    cavity_objs = dome_objs[:-1]
    carrier_obj, (cx, cy, cz) = dome_objs[-1]
    for idx, (d_obj, (dx, dy, dz)) in enumerate(cavity_objs):
        ds = 376 + int((idx / max(1, num_tabs - 1)) * 18)
        ca.key_transform(d_obj, 1, loc=(dx, dy - 0.55, dz), scale=0.0001)
        ca.key_transform(d_obj, ds, loc=(dx, dy - 0.55, dz), scale=0.0001)
        ca.key_transform(d_obj, ds + 12, loc=(dx, dy, dz), scale=(1.0, 1.0, 1.0))
        ca.key_transform(d_obj, 480, loc=(dx, dy, dz), scale=(1.0, 1.0, 1.0))
        ca.apply_auto_bezier_interpolation(d_obj.animation_data)

    ca.key_transform(carrier_obj, 1, loc=(cx, cy - 0.45, cz), scale=0.0001)
    ca.key_transform(carrier_obj, 384, loc=(cx, cy - 0.45, cz), scale=0.0001)
    ca.key_transform(carrier_obj, 402, loc=(cx, cy, cz), scale=(1.0, 1.0, 1.0))
    ca.key_transform(carrier_obj, 480, loc=(cx, cy, cz), scale=(1.0, 1.0, 1.0))
    ca.apply_auto_bezier_interpolation(carrier_obj.animation_data)

    for f_obj, _ in foil_objs:
        ca.key_transform(f_obj, 1, loc=(0, 1.45, 0), scale=0.0001)
        ca.key_transform(f_obj, 398, loc=(0, 1.45, 0), scale=0.0001)
        ca.key_transform(f_obj, 418, loc=(0, 0.0, 0), scale=(1.0, 1.0, 1.0))
        ca.key_transform(f_obj, 480, loc=(0, 0.0, 0), scale=(1.0, 1.0, 1.0))
        ca.apply_auto_bezier_interpolation(f_obj.animation_data)

    # Stage 9: Finished Strip Presentation Flip (f 418–480)
    ca.key_transform(strip_root, 1, rot_deg=(0, 0, 0))
    ca.key_transform(strip_root, 418, rot_deg=(-8, 0, -18))
    ca.key_transform(strip_root, 444, rot_deg=(4, 0, 62))
    ca.key_transform(strip_root, 462, rot_deg=(-4, 0, 180))
    ca.key_transform(strip_root, 480, rot_deg=(-6, 0, 345))
    ca.apply_auto_bezier_interpolation(strip_root.animation_data)

    # Camera Path Across All 9 Stages
    strip_cam_y = -max(8.5, layout["foil_w"] * 1.24, layout["foil_h"] * 2.45)
    strip_cam_z = max(1.4, layout["foil_h"] * 0.30)
    ca.key_transform(cam_target, 1, loc=(0.0, 0.0, 0.35))
    ca.key_transform(cam_target, 160, loc=(0.0, 0.0, 0.12))
    ca.key_transform(cam_target, 305, loc=(0.0, 0.0, 0.15))
    ca.key_transform(cam_target, 385, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1, loc=(-0.55, -6.30, 1.35))
    ca.key_transform(cam, 75, loc=(0.45, -5.85, 1.15))
    ca.key_transform(cam, 130, loc=(-0.55, -5.50, 1.15))
    ca.key_transform(cam, 185, loc=(0.65, -5.10, 1.05))
    ca.key_transform(cam, 235, loc=(-0.30, -4.10, 0.90))
    ca.key_transform(cam, 285, loc=(0.60, -4.85, 1.05))
    ca.key_transform(cam, 330, loc=(0.0, -4.35, 0.95))
    ca.key_transform(cam, 380, loc=(0.40, strip_cam_y, strip_cam_z))
    ca.key_transform(cam, 480, loc=(-0.35, strip_cam_y, strip_cam_z))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Raw Material Prep"),
        (50,  "2. Ingredient Mixing"),
        (105, "3. Powder Granulation"),
        (155, "4. Tablet Compression"),
        (210, "5. Tablet Formation"),
        (255, mcfg["stage6Label"]),
        (305, "7. Quality Inspection"),
        (350, "8. Blister Packaging"),
        (415, "9. Finished Medicine Strip"),
    ])

    fname = mcfg["folder"]
    blend_path = os.path.join(blend_dir, f"{fname}_Manufacturing.blend")
    glb_path = os.path.join(glb_dir, f"{fname}_Manufacturing.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Generating 9-Stage Formulation-Aware Manufacturing Animations")
    print("=" * 78)
    for key in ("acemiz", "meftal", "melecobalamine", "montair", "zincovit"):
        build_medicine_manufacturing(key)
    print("\nALL 5 MANUFACTURING ANIMATIONS EXPORTED SUCCESSFULLY!\n")


if __name__ == "__main__":
    main()
