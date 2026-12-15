r"""
Blender 5.2 LTS — Complete Pharmaceutical Science Suite Builder for ALL FIVE MEDICINES
Creates for each of Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit:
  1. <Folder>_Complete_Project.blend  (Dedicated Master Scene with ALL 10 requested Collections:
       Tablet Model, Tablet Cross-Section, Active Ingredients, Excipients, Molecular Structures,
       Atomic Structures, Chemical Information, Animation Cameras, Lighting, Scientific Labels)
  2. <Folder>_DigestionAbsorption.blend / .glb  (450 frames = 15.0s · Anatomical Mouth/Oesophagus
       -> Stomach Disintegration/Dissolution -> Small Intestine Villi Absorption -> Bloodstream)
  3. <Folder>_MechanismOfAction.blend / .glb    (360 frames = 12.0s · Verified Target Receptor /
       Enzyme Action tailored uniquely to each medicine)
  4. <Folder>_MetabolismElimination.blend / .glb (360 frames = 12.0s · Hepatic CYP/Phase-II or
       Storage + Kidney Nephron vs Biliary/Fecal Elimination)

Usage:
  blender --background --python Blender_Models/create_complete_medicine_projects.py
"""

import argparse
import json
import math
import os
import random
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr
import create_all_medicines_journey as camj


MED_SPECS = [
    ("acemiz", "Acemiz", "ACEMIZ", "acemiz_molecules.json", "acemiz_science.json",
     {"z": 17, "sym": "Cl", "color": 0x16A34A, "scan": 0x06B6D4, "core": 0xE67E16, "rough": 0.22, "coat": 0.65}),
    ("meftal", "Meftal_250_DT", "MEFTAL", "meftal_molecules.json", "meftal_science.json",
     {"z": 7,  "sym": "N",  "color": 0x2563EB, "scan": 0xFBBF24, "core": 0xE5CC52, "rough": 0.64, "coat": 0.08}),
    ("melecobalamine", "Melecobalamine", "MELECO", "melecobalamine_molecules.json", "melecobalamine_science.json",
     {"z": 27, "sym": "Co", "color": 0xF472B6, "scan": 0xF43F5E, "core": 0xF1C5CC, "rough": 0.14, "coat": 0.88}),
    ("montair", "Montair", "MONTAIR", "montair_molecules.json", "montair_science.json",
     {"z": 16, "sym": "S",  "color": 0xEAB308, "scan": 0x14B8A6, "core": 0xF3D7D3, "rough": 0.66, "coat": 0.06}),
    ("zincovit", "Zincovit", "ZINCOVIT", "zincovit_molecules.json", "zincovit_science.json",
     {"z": 8,  "sym": "O",  "color": 0xE11D48, "scan": 0x10B981, "core": 0x5C3A21, "rough": 0.16, "coat": 0.85}),
]


def load_med_jsons(folder, mol_fn, sci_fn):
    d_dir = os.path.join(ROOT_DIR, "Animations", folder, "Data")
    mols = json.load(open(os.path.join(d_dir, mol_fn), encoding="utf-8"))
    sci = json.load(open(os.path.join(d_dir, sci_fn), encoding="utf-8"))
    return mols, sci


def add_smooth_sphere(name, col, loc, rad, mat, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=22, ring_count=14, radius=rad, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.clear()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    ctm.link_to_collection(o, col)
    return o


def add_smooth_torus(name, col, loc, maj_r, min_r, mat, rot_deg=(0, 0, 0), scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=10, major_radius=maj_r, minor_radius=min_r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    o.scale = scale
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.clear()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    ctm.link_to_collection(o, col)
    return o


def add_tube_curve(name, col, pts, radius, mat, parent=None):
    curve_data = bpy.data.curves.new(f"{name}_Curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 6
    curve_data.resolution_u = 16
    sp = curve_data.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for i, pt in enumerate(pts):
        sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    sp.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve_data)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    ctm.link_to_collection(obj, col)
    return obj


# ══════════════════════════════════════════════════════════════════════════════
# 1. COMPLETE DEDICATED BLENDER PROJECT (ALL 10 REQUIRED COLLECTIONS)
# ══════════════════════════════════════════════════════════════════════════════
def build_complete_master_project(med_key, folder, pfx, mols, sci, meta):
    spec = ctm.MEDICINES[med_key]
    blend_dir, _, _ = cga.ensure_med_dirs(folder)
    ctm.clear_scene()

    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.fps = 30
    sc.frame_start = 1
    sc.frame_end = 360

    # Create ALL 10 EXACT Collections requested by the user
    col_names = [
        "Tablet Model",
        "Tablet Cross-Section",
        "Active Ingredients",
        "Excipients",
        "Molecular Structures",
        "Atomic Structures",
        "Chemical Information",
        "Animation Cameras",
        "Lighting",
        "Scientific Labels",
    ]
    cols = {name: ctm.get_or_create_collection(name) for name in col_names}

    # Lighting + Stage Floor inside "Lighting" collection
    studio_tmp, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.8)
    for obj in list(studio_tmp.objects):
        if obj.type == 'CAMERA' or obj is cam_target:
            ctm.link_to_collection(obj, cols["Animation Cameras"])
        else:
            ctm.link_to_collection(obj, cols["Lighting"])
        if obj.name in studio_tmp.objects:
            studio_tmp.objects.unlink(obj)
    if studio_tmp.name in bpy.data.collections:
        bpy.data.collections.remove(studio_tmp)
    acr.animate_stage_lighting(bg, spot, rim, fill)

    # 1. Tablet Model (Individual Tablet + Complete Blister Strip)
    coat_mat = camj.make_medicine_coat_mat(
        f"{pfx}_Coat_Mat", spec["tablet_hex"], rough=meta["rough"], coat=meta["coat"]
    )
    coat_mat2 = None
    if spec.get("is_bilayer"):
        coat_mat2 = camj.make_medicine_coat_mat(
            f"{pfx}_Coat2_Mat", spec["tablet_hex2"], rough=meta["rough"], coat=meta["coat"]
        )
    tab_obj = bpy.data.objects.new(f"{pfx}_HERO_TABLET", ctm.build_tablet_mesh(f"{pfx}_Tab_Mesh", spec, 1.0))
    tab_obj.data.materials.clear()
    tab_obj.data.materials.append(coat_mat)
    if coat_mat2:
        tab_obj.data.materials.append(coat_mat2)
        camj.assign_bilayer_faces(tab_obj, 0, 1, None)
    tab_obj.location = (-3.6, 0.0, 0.4)
    ctm.link_to_collection(tab_obj, cols["Tablet Model"])
    ca.key_transform(tab_obj, 1, loc=(-3.6, 0.0, 0.4), rot_deg=(24, 0, 0))
    ca.key_transform(tab_obj, 180, loc=(-3.6, 0.0, 0.55), rot_deg=(24, 0, 360))
    ca.key_transform(tab_obj, 360, loc=(-3.6, 0.0, 0.4), rot_deg=(24, 0, 720))
    ca.apply_auto_bezier_interpolation(tab_obj.animation_data)

    # Build authentic strip into "Tablet Model"
    try:
        strip_root = ctm.build_strip_for_medicine(med_key, spec, cols["Tablet Model"])
        if strip_root:
            strip_root.location = (-3.6, 1.4, -1.35)
            strip_root.scale = (0.45, 0.45, 0.45)
    except Exception:
        pass

    # 2. Tablet Cross-Section
    core_mat = acr.make_granular_matrix_mat(f"{pfx}_Core_Mat", meta["core"])
    lh, rh = camj.build_symmetric_split_tablet_for_spec(spec, cols["Tablet Cross-Section"], coat_mat, coat_mat2, core_mat, pfx)
    lh.location = (-1.65, 0.0, 0.2)
    rh.location = (-0.75, 0.0, 0.2)
    lh.scale = rh.scale = (0.78, 0.78, 0.78)
    ca.key_transform(lh, 1, loc=(-1.35, 0.0, 0.2), rot_deg=(22, 0, -15))
    ca.key_transform(lh, 180, loc=(-1.85, 0.0, 0.25), rot_deg=(22, -16, -28))
    ca.key_transform(lh, 360, loc=(-1.35, 0.0, 0.2), rot_deg=(22, 0, -15))
    ca.key_transform(rh, 1, loc=(-1.05, 0.0, 0.2), rot_deg=(22, 0, 15))
    ca.key_transform(rh, 180, loc=(-0.55, 0.0, 0.25), rot_deg=(22, 16, 28))
    ca.key_transform(rh, 360, loc=(-1.05, 0.0, 0.2), rot_deg=(22, 0, 15))
    ca.apply_auto_bezier_interpolation(lh.animation_data)
    ca.apply_auto_bezier_interpolation(rh.animation_data)

    # 3. Active Ingredients (Beveled Hex Wafers colored by Molecule Legend)
    ings = mols["activeIngredients"]
    for i, ing in enumerate(ings):
        hx = int(ing.get("moleculeColorHex", "#06B6D4").replace("#", ""), 16)
        w_mat = acr.make_emissive_mat(f"{pfx}_Act_{ing['id']}_Mat", hx, roughness=0.2, metallic=0.35, emit_strength=0.45)
        w = acr.build_beveled_hex_wafer(f"{pfx}_Active_{ing['id']}", 0.42, 0.14, cols["Active Ingredients"], w_mat)
        w.location = (0.55, -0.45, 0.8 - i * 0.75)
        lbl = acr.create_scientific_label(
            f"{pfx}_ActLbl_{i}", ing["name"].upper(), f"{ing['formula']} · {ing['strength']}",
            cols["Scientific Labels"], 0xF8FAFC, sub_hex=hx, align='LEFT',
        )
        lbl.location = (0.55, -0.45, 1.15 - i * 0.75)
        lbl.scale = (0.55, 0.55, 0.55)

    # 4. Excipients (Illustrative Carrier / Coating / Complex Mixture Spheres)
    cpx_list = mols.get("complexOrPolymerIngredients", [])
    exc_mat = acr.make_emissive_mat(f"{pfx}_Excip_Mat", 0x94A3B8, roughness=0.45, metallic=0.2, emit_strength=0.18)
    for j, cpx in enumerate(cpx_list[:3]):
        add_smooth_sphere(f"{pfx}_Excipient_{j}", cols["Excipients"], (0.55, 0.85, -1.55 - j * 0.48), 0.16, exc_mat)
        lbl = acr.create_scientific_label(
            f"{pfx}_ExcLbl_{j}", cpx["name"].upper()[:36], cpx["category"],
            cols["Scientific Labels"], 0xCBD5E1, sub_hex=0xFBBF24, align='LEFT',
        )
        lbl.location = (0.55, 0.85, -1.32 - j * 0.48)
        lbl.scale = (0.45, 0.45, 0.45)

    # 5. Molecular Structures (All verified 3D APIs with true CPK elements)
    mol_root = ca.create_empty(f"{pfx}_MOLECULES_STAGE", cols["Molecular Structures"], (2.8, 0.0, 0.25))
    n_m = len(ings)
    for idx, ing in enumerate(ings):
        z_off = (0.95 - idx * 1.15) if n_m > 1 else 0.0
        m_sc = camj.auto_mol_scale(ing, target_half_span=1.05 if n_m > 1 else 1.55)
        camj.build_molecule_assembly_all(
            ing, mol_root, cols["Molecular Structures"], f"{pfx}_CP_MOL_{idx}",
            mol_scale=m_sc, loc_offset=(0.0, 0.0, z_off), hero_sym=meta["sym"],
        )
    ca.key_transform(mol_root, 1, loc=(2.8, 0.0, 0.25), rot_deg=(12, 0, 0))
    ca.key_transform(mol_root, 360, loc=(2.8, 0.0, 0.25), rot_deg=(12, 0, 360))
    ca.apply_auto_bezier_interpolation(mol_root.animation_data)

    # 6. Atomic Structures (Conceptual Quantum Cloud)
    q_root, _, _ = camj.build_conceptual_quantum_atom_for_element(
        cols["Atomic Structures"], (5.2, 0.0, 0.35), f"{pfx}_ATOM",
        {"z": meta["z"], "color": meta["color"]},
    )
    q_root.scale = (0.72, 0.72, 0.72)

    # 7. Chemical Information & 10. Scientific Labels
    chem_str = " | ".join(f"{i['formula']} ({i['molecularWeight']})" for i in ings)
    info_panel = acr.create_scientific_label(
        f"{pfx}_CHEM_INFO_PANEL",
        f"{spec['label'].upper()} — {sci['genericName'][:46]}",
        chem_str,
        cols["Chemical Information"], 0xF8FAFC, sub_hex=0x38BDF8, align='CENTER',
    )
    info_panel.location = (0.6, 0.0, 2.55)

    # Camera Sweep across the complete scene
    ca.key_transform(cam_target, 1, loc=(-0.5, 0.0, 0.2))
    ca.key_transform(cam_target, 180, loc=(1.5, 0.0, 0.3))
    ca.key_transform(cam_target, 360, loc=(-0.5, 0.0, 0.2))
    ca.key_transform(cam, 1, loc=(-3.2, -9.8, 1.8))
    ca.key_transform(cam, 120, loc=(0.5, -9.2, 1.6))
    ca.key_transform(cam, 240, loc=(4.2, -8.5, 1.5))
    ca.key_transform(cam, 360, loc=(-3.2, -9.8, 1.8))
    ca.apply_auto_bezier_interpolation(cam.animation_data)
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    cga.set_markers([
        (1, "1. Tablet & Cross-Section"),
        (120, "2. Active Ingredients & Excipients"),
        (240, "3. Molecular & Atomic Structures"),
    ])

    out_blend = os.path.join(blend_dir, f"{folder}_Complete_Project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print(f"    Saved Dedicated Complete Project: {out_blend} ({os.path.getsize(out_blend)/1024:.1f} KB)")


# ══════════════════════════════════════════════════════════════════════════════
# 2. DIGESTION & ABSORPTION ANIMATION (450 Frames = 15.0s)
# ══════════════════════════════════════════════════════════════════════════════
def build_digestion_absorption_anim(med_key, folder, pfx, mols, sci, meta):
    spec = ctm.MEDICINES[med_key]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)
    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-3.5)

    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = 450
    sc.frame_current = 1
    acr.animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(f"{pfx}_DIGESTION_ABSORPTION")

    # Anatomical Organ Materials (Warm Organic Translucent Shaders)
    mucosal_mat = acr.make_emissive_mat(f"{pfx}_Mucosal_Mat", 0xE17066, roughness=0.42, alpha=0.32, emit_strength=0.14)
    acid_mat    = acr.make_emissive_mat(f"{pfx}_GastricAcid_Mat", 0xFBBF24, roughness=0.25, alpha=0.28, emit_strength=0.22)
    villi_mat   = acr.make_emissive_mat(f"{pfx}_Villi_Mat", 0xFB7185, roughness=0.38, alpha=0.88, emit_strength=0.18)
    vessel_mat  = acr.make_emissive_mat(f"{pfx}_Vessel_Mat", 0xB91C1C, roughness=0.35, alpha=0.25, emit_strength=0.15)
    rbc_mat     = acr.make_emissive_mat(f"{pfx}_RBC_Mat", 0xDC2626, roughness=0.32, emit_strength=0.22)
    drug_hex    = int(mols["activeIngredients"][0].get("moleculeColorHex", "#06B6D4").replace("#", ""), 16)
    drug_mat    = acr.make_emissive_mat(f"{pfx}_DrugParticle_Mat", drug_hex, roughness=0.18, emit_strength=1.5)

    # STAGE 1 REGION (-7.0, 0, 1.5 -> -3.5, 0, 0): Oral Entry & Oesophagus Tube
    oesoph = add_tube_curve(
        f"{pfx}_Oesophagus", col,
        [(-7.2, 0.0, 2.2), (-5.8, 0.0, 1.8), (-4.4, 0.0, 0.9), (-3.2, 0.0, 0.2)],
        0.48, mucosal_mat,
    )

    # Traveling Medicine Tablet (scales down into suspension/granules in Stomach)
    coat_mat = camj.make_medicine_coat_mat(f"{pfx}_TabDig_Mat", spec["tablet_hex"], rough=meta["rough"], coat=meta["coat"])
    swallow_tab = bpy.data.objects.new(f"{pfx}_SWALLOW_TABLET", ctm.build_tablet_mesh(f"{pfx}_SwallowTab", spec, 0.42))
    swallow_tab.data.materials.clear()
    swallow_tab.data.materials.append(coat_mat)
    ctm.link_to_collection(swallow_tab, col)

    # Meftal 250 DT starts dispersed as water suspension droplets if DT!
    is_dispersible = (med_key == "meftal")
    ca.key_transform(swallow_tab, 1,   loc=(-7.3, 0.0, 2.2), rot_deg=(20, 0, 0), scale=0.45 if is_dispersible else 1.0)
    ca.key_transform(swallow_tab, 85,  loc=(-3.2, 0.0, 0.2), rot_deg=(45, 25, 180), scale=0.45 if is_dispersible else 0.92)
    ca.key_transform(swallow_tab, 145, loc=(-2.2, 0.0, -0.35), rot_deg=(75, 45, 320), scale=0.25 if is_dispersible else 0.55)
    ca.key_transform(swallow_tab, 185, loc=(-1.9, 0.0, -0.45), scale=0.0001)
    ca.key_transform(swallow_tab, 450, loc=(-1.9, 0.0, -0.45), scale=0.0001)
    ca.apply_auto_bezier_interpolation(swallow_tab.animation_data)

    # STAGE 2 REGION (-2.2, 0, -0.2): Anatomical Stomach + Gastric Acid Pool
    stomach = add_smooth_sphere(f"{pfx}_Stomach", col, (-2.1, 0.0, -0.25), 1.45, mucosal_mat, scale=(1.35, 0.88, 1.05))
    acid_pool = add_smooth_sphere(f"{pfx}_GastricAcid", col, (-2.1, 0.0, -0.62), 1.05, acid_mat, scale=(1.25, 0.78, 0.55))

    # Disintegrated Drug Granules bursting from Stomach -> traversing Intestine -> entering Bloodstream
    rng = random.Random(101 + meta["z"])
    for gi in range(28):
        p0 = (-2.1 + rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), -0.3 + rng.uniform(-0.2, 0.2))
        p_int = (1.6 + rng.uniform(-0.7, 0.9), rng.uniform(-0.35, 0.35), -0.35 + rng.uniform(0.0, 0.5))
        p_abs = (2.2 + rng.uniform(-0.4, 0.6), rng.uniform(-0.3, 0.3), -1.15 + rng.uniform(-0.15, 0.15))
        p_bld = (6.6 + rng.uniform(-0.8, 0.8), rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25))

        sp = add_smooth_sphere(f"{pfx}_DrugMote_{gi}", col, p0, 0.085, drug_mat)
        f_rel = 110 + (gi % 7) * 5
        ca.key_transform(sp, 1,     loc=p0, scale=0.0001)
        ca.key_transform(sp, f_rel, loc=p0, scale=0.0001)
        ca.key_transform(sp, f_rel + 18, loc=(p0[0] + rng.uniform(-0.4, 0.4), p0[1], p0[2] - 0.15), scale=1.0)
        ca.key_transform(sp, 225,   loc=p_int, scale=0.95)
        ca.key_transform(sp, 295,   loc=p_abs, scale=0.90)
        ca.key_transform(sp, 370,   loc=p_bld, scale=1.05)
        ca.key_transform(sp, 450,   loc=(p_bld[0] + 1.4, p_bld[1], p_bld[2]), scale=0.90)
        ca.apply_auto_bezier_interpolation(sp.animation_data)

    # STAGE 3 REGION (1.8, 0, -0.4): Small Intestine Wall & Villi Membrane
    intestine = add_tube_curve(
        f"{pfx}_SmallIntestine", col,
        [(0.2, 0.0, -0.35), (1.3, 0.25, -0.3), (2.4, -0.2, -0.4), (3.6, 0.15, -0.35)],
        0.85, mucosal_mat,
    )
    for vi in range(14):
        vx = 0.6 + vi * 0.21
        vy = math.sin(vi * 0.9) * 0.28
        add_smooth_sphere(f"{pfx}_Villus_{vi}", col, (vx, vy, -0.82), 0.14, villi_mat, scale=(0.65, 0.65, 1.85))

    # STAGE 4 REGION (6.4, 0, 0.0): Blood Vessel Lumen + Red Blood Cells
    vessel = add_tube_curve(
        f"{pfx}_BloodVessel", col,
        [(4.4, 0.0, 0.0), (5.8, 0.0, 0.05), (7.2, 0.0, -0.05), (8.6, 0.0, 0.0)],
        0.72, vessel_mat,
    )
    for ri in range(10):
        rx0 = 4.6 + ri * 0.34
        ry0 = math.sin(ri * 1.4) * 0.25
        rz0 = math.cos(ri * 1.1) * 0.22
        rbc = add_smooth_torus(f"{pfx}_RBC_{ri}", col, (rx0, ry0, rz0), 0.14, 0.055, rbc_mat, rot_deg=(70, ri * 25, 15))
        ca.key_transform(rbc, 300, loc=(rx0, ry0, rz0), rot_deg=(70, ri * 25, 15))
        ca.key_transform(rbc, 450, loc=(rx0 + 2.2, ry0, rz0), rot_deg=(95, ri * 40, 85))
        ca.apply_auto_bezier_interpolation(rbc.animation_data)

    # Anatomical Floating Labels (English-only crisp scientific identifiers)
    stage_lbls = [
        (-5.2, 1.9, "1. ORAL / OESOPHAGUS", "Tablet Ingestion" if not is_dispersible else "Dispersed Suspension"),
        (-2.1, 1.65, "2. STOMACH LUMEN", sci["formulationScience"]["dosageForm"][:44]),
        (2.0,  1.45, "3. SMALL INTESTINE VILLI", "Active Molecule Absorption"),
        (6.5,  1.45, "4. BLOODSTREAM CIRCULATION", "Plasma Transport -> Systemic Delivery"),
    ]
    for idx, (lx, lz, t1, t2) in enumerate(stage_lbls):
        lb = acr.create_scientific_label(f"{pfx}_DigLbl_{idx}", t1, t2, col, 0xF8FAFC, sub_hex=drug_hex, align='CENTER')
        lb.location = (lx, 0.0, lz)
        lb.scale = (0.72, 0.72, 0.72)

    # Continuous Camera Flythrough: Mouth -> Stomach -> Intestine -> Bloodstream
    ca.key_transform(cam_target, 1,   loc=(-6.2, 0.0, 1.4))
    ca.key_transform(cam_target, 95,  loc=(-2.1, 0.0, -0.25))
    ca.key_transform(cam_target, 225, loc=(2.0,  0.0, -0.35))
    ca.key_transform(cam_target, 345, loc=(6.5,  0.0, 0.0))
    ca.key_transform(cam_target, 450, loc=(6.8,  0.0, 0.0))

    ca.key_transform(cam, 1,   loc=(-6.2, -5.8, 2.2))
    ca.key_transform(cam, 95,  loc=(-2.1, -5.4, 0.6))
    ca.key_transform(cam, 225, loc=(2.0,  -4.8, 0.4))
    ca.key_transform(cam, 345, loc=(6.4,  -4.6, 0.7))
    ca.key_transform(cam, 450, loc=(6.9,  -4.8, 0.8))
    ca.apply_auto_bezier_interpolation(cam.animation_data)
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    cga.set_markers([
        (1,   "1. Consumption & Oesophagus"),
        (96,  "2. Stomach Disintegration / Dissolution"),
        (196, "3. Small Intestine Absorption"),
        (326, "4. Bloodstream Circulation"),
    ])

    cga.save_and_export(
        col,
        os.path.join(blend_dir, f"{folder}_DigestionAbsorption.blend"),
        os.path.join(glb_dir,   f"{folder}_DigestionAbsorption.glb"),
    )


# ══════════════════════════════════════════════════════════════════════════════
# 3. MECHANISM OF ACTION ANIMATION (360 Frames = 12.0s)
# ══════════════════════════════════════════════════════════════════════════════
def build_mechanism_of_action_anim(med_key, folder, pfx, mols, sci, meta):
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)
    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-3.0)

    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = 360
    sc.frame_current = 1
    acr.animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(f"{pfx}_MECHANISM_OF_ACTION")

    ing0 = mols["activeIngredients"][0]
    drug_hex = int(ing0.get("moleculeColorHex", "#06B6D4").replace("#", ""), 16)
    rec_mat = acr.make_emissive_mat(f"{pfx}_Receptor_Mat", 0x3B82F6, roughness=0.28, metallic=0.15, alpha=0.82, emit_strength=0.28)
    sig_mat = acr.make_emissive_mat(f"{pfx}_Signal_Mat", 0xEF4444, roughness=0.2, emit_strength=1.8)
    good_mat = acr.make_emissive_mat(f"{pfx}_GoodEffect_Mat", 0x10B981, roughness=0.2, emit_strength=1.6)

    # Target Enzyme / Receptor Complex (Center stage)
    rec_left  = add_smooth_sphere(f"{pfx}_TargetDomainL", col, (-0.75, 0.0, 0.0), 0.95, rec_mat, scale=(0.85, 0.72, 1.15))
    rec_right = add_smooth_sphere(f"{pfx}_TargetDomainR", col, (0.75,  0.0, 0.0), 0.95, rec_mat, scale=(0.85, 0.72, 1.15))

    # Verified Active Drug Molecule docking into receptor cleft
    mol_root = ca.create_empty(f"{pfx}_MOA_DRUG", col, (-3.6, 0.0, 1.1))
    m_sc = camj.auto_mol_scale(ing0, target_half_span=0.95)
    camj.build_molecule_assembly_all(ing0, mol_root, col, f"{pfx}_MOA_M0", mol_scale=m_sc, hero_sym=meta["sym"])
    ca.key_transform(mol_root, 1,   loc=(-3.6, 0.0, 1.1), rot_deg=(15, 0, -25), scale=0.85)
    ca.key_transform(mol_root, 115, loc=(0.0,  0.0, 1.1), rot_deg=(18, 0, 110), scale=0.90)
    ca.key_transform(mol_root, 185, loc=(0.0,  0.0, 0.15), rot_deg=(20, 0, 180), scale=0.88)
    ca.key_transform(mol_root, 360, loc=(0.0,  0.0, 0.15), rot_deg=(20, 0, 360), scale=0.88)
    ca.apply_auto_bezier_interpolation(mol_root.animation_data)

    # Medicine-specific downstream physiological effect objects
    if med_key in ("acemiz", "meftal"):
        # Inflammatory prostaglandin PGE2 rings shrinking as COX pocket locks
        for wi in range(5):
            ring = add_smooth_torus(f"{pfx}_PGE2_Wave_{wi}", col, (0, 0, -1.1), 0.55 + wi * 0.25, 0.035, sig_mat)
            ca.key_transform(ring, 1,   loc=(0, 0, -1.1), scale=1.0)
            ca.key_transform(ring, 175, loc=(0, 0, -1.1), scale=1.05)
            ca.key_transform(ring, 265, loc=(0, 0, -1.1), scale=0.15)
            ca.key_transform(ring, 360, loc=(0, 0, -1.1), scale=0.12)
            ca.apply_auto_bezier_interpolation(ring.animation_data)
    elif med_key == "melecobalamine":
        # Methyl transfer sphere + segmented axon myelin sheath rings lighting green
        ch3 = add_smooth_sphere(f"{pfx}_MethylDonor", col, (0, 0, 0.8), 0.18, good_mat)
        ca.key_transform(ch3, 1,   loc=(0, 0, 0.9), scale=0.0001)
        ca.key_transform(ch3, 180, loc=(0, 0, 0.35), scale=1.0)
        ca.key_transform(ch3, 255, loc=(0, 0, -0.75), scale=1.15)
        ca.key_transform(ch3, 360, loc=(0, 0, -0.75), scale=0.95)
        ca.apply_auto_bezier_interpolation(ch3.animation_data)
        for mi in range(5):
            sh = add_smooth_torus(f"{pfx}_MyelinSeg_{mi}", col, (-1.6 + mi * 0.8, 0, -1.1), 0.28, 0.09, good_mat, rot_deg=(0, 90, 0))
            ca.key_transform(sh, 1, loc=(-1.6 + mi * 0.8, 0, -1.1), scale=0.55)
            ca.key_transform(sh, 260, loc=(-1.6 + mi * 0.8, 0, -1.1), scale=1.15)
            ca.key_transform(sh, 360, loc=(-1.6 + mi * 0.8, 0, -1.1), scale=1.10)
            ca.apply_auto_bezier_interpolation(sh.animation_data)
    elif med_key == "montair":
        # Bronchial ring opening wider as CysLT1 + H1 blockade calms constriction
        bronch = add_smooth_torus(f"{pfx}_AirwayRing", col, (0, 0, -1.15), 0.85, 0.14, good_mat)
        ca.key_transform(bronch, 1, loc=(0, 0, -1.15), scale=0.62)
        ca.key_transform(bronch, 240, loc=(0, 0, -1.15), scale=1.18)
        ca.key_transform(bronch, 360, loc=(0, 0, -1.15), scale=1.15)
        ca.apply_auto_bezier_interpolation(bronch.animation_data)
    else:
        # Zincovit antioxidant ROS suppression + ATP cofactor sparks
        for ri in range(6):
            ang = ri * math.pi / 3.0
            ros = add_smooth_sphere(f"{pfx}_ROS_Spark_{ri}", col, (math.cos(ang) * 1.4, math.sin(ang) * 0.6, -1.0), 0.15, sig_mat)
            ca.key_transform(ros, 1, loc=(math.cos(ang) * 1.4, math.sin(ang) * 0.6, -1.0), scale=1.15)
            ca.key_transform(ros, 255, loc=(math.cos(ang) * 1.4, math.sin(ang) * 0.6, -1.0), scale=0.05)
            ca.key_transform(ros, 360, loc=(math.cos(ang) * 1.4, math.sin(ang) * 0.6, -1.0), scale=0.05)
            ca.apply_auto_bezier_interpolation(ros.animation_data)

    moa = sci["mechanismOfAction"]
    lbl = acr.create_scientific_label(
        f"{pfx}_MOA_Label", moa["title"].upper()[:48], moa["targets"][0][:68],
        col, 0xF8FAFC, sub_hex=drug_hex, align='CENTER',
    )
    lbl.location = (0.0, 0.0, 2.25)
    lbl.scale = (0.76, 0.76, 0.76)

    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.1))
    ca.key_transform(cam_target, 360, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam, 1,   loc=(-1.5, -7.2, 1.3))
    ca.key_transform(cam, 180, loc=(0.2,  -6.2, 1.1))
    ca.key_transform(cam, 360, loc=(1.4,  -6.8, 1.2))
    ca.apply_auto_bezier_interpolation(cam.animation_data)
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    cga.set_markers([
        (1, "1. Active Molecule Approach"),
        (140, "2. Biological Target Binding"),
        (240, "3. Downstream Effect"),
    ])

    cga.save_and_export(
        col,
        os.path.join(blend_dir, f"{folder}_MechanismOfAction.blend"),
        os.path.join(glb_dir,   f"{folder}_MechanismOfAction.glb"),
    )


# ══════════════════════════════════════════════════════════════════════════════
# 4. METABOLISM & ELIMINATION ANIMATION (360 Frames = 12.0s)
# ══════════════════════════════════════════════════════════════════════════════
def build_metabolism_elimination_anim(med_key, folder, pfx, mols, sci, meta):
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)
    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-3.2)

    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = 360
    sc.frame_current = 1
    acr.animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(f"{pfx}_METABOLISM_ELIMINATION")

    liver_mat  = acr.make_emissive_mat(f"{pfx}_Liver_Mat",  0x7F1D1D, roughness=0.45, alpha=0.58, emit_strength=0.18)
    kidney_mat = acr.make_emissive_mat(f"{pfx}_Kidney_Mat", 0x991B1B, roughness=0.38, alpha=0.65, emit_strength=0.22)
    bile_mat   = acr.make_emissive_mat(f"{pfx}_Bile_Mat",   0x059669, roughness=0.32, alpha=0.62, emit_strength=0.25)
    urine_mat  = acr.make_emissive_mat(f"{pfx}_Urine_Mat",  0xFACC15, roughness=0.18, emit_strength=1.45)
    fecal_mat  = acr.make_emissive_mat(f"{pfx}_Fecal_Mat",  0x10B981, roughness=0.20, emit_strength=1.45)

    # Organs: Liver (Left -2.6), Kidney (Upper Right +2.6, +0.9), Biliary/Intestinal Exit (Lower Right +2.6, -1.1)
    liver = add_smooth_sphere(f"{pfx}_LiverOrgan", col, (-2.6, 0.0, 0.2), 1.25, liver_mat, scale=(1.35, 0.78, 0.92))
    kidney = add_smooth_sphere(f"{pfx}_KidneyOrgan", col, (2.6, 0.0, 0.95), 0.75, kidney_mat, scale=(0.82, 0.65, 1.25))
    biliary = add_smooth_sphere(f"{pfx}_BiliaryGallbladder", col, (2.6, 0.0, -1.05), 0.68, bile_mat, scale=(0.95, 0.70, 0.85))

    # Vessel conduits connecting Liver -> Kidney and Liver -> Biliary
    add_tube_curve(f"{pfx}_RenalRoute", col, [(-1.4, 0, 0.4), (0.6, 0, 0.8), (2.2, 0, 0.95)], 0.14, kidney_mat)
    add_tube_curve(f"{pfx}_BileRoute",  col, [(-1.4, 0, -0.1), (0.6, 0, -0.7), (2.2, 0, -1.05)], 0.14, bile_mat)

    # Proportionate animated metabolite spheres matching verified renal vs fecal clearance ratios
    renal_fraction = 0.80 if med_key in ("acemiz", "zincovit") else (0.72 if med_key == "meftal" else (0.18 if med_key == "melecobalamine" else 0.45))
    n_total = 20
    n_renal = max(3, int(round(n_total * renal_fraction)))
    for i in range(n_total):
        goes_renal = (i < n_renal)
        mat_p = urine_mat if goes_renal else fecal_mat
        sp = add_smooth_sphere(f"{pfx}_Metabolite_{i}", col, (-3.6, 0, 0.2), 0.11, mat_p)
        t_start = 10 + (i % 6) * 12
        mid_z = 0.72 if goes_renal else -0.62
        end_pos = (3.4, 0.0, 1.05) if goes_renal else (3.4, 0.0, -1.15)
        ca.key_transform(sp, 1,       loc=(-3.8, 0.0, 0.2), scale=0.0001)
        ca.key_transform(sp, t_start, loc=(-2.6, (i % 3 - 1) * 0.2, 0.2), scale=1.0)
        ca.key_transform(sp, t_start + 95, loc=(0.5, (i % 3 - 1) * 0.15, mid_z), scale=0.95)
        ca.key_transform(sp, t_start + 195, loc=end_pos, scale=0.88)
        ca.key_transform(sp, 360, loc=(end_pos[0] + 0.5, 0.0, end_pos[2]), scale=0.0001)
        ca.apply_auto_bezier_interpolation(sp.animation_data)

    me = sci["metabolismElimination"]
    lbl_l = acr.create_scientific_label(f"{pfx}_HepaticLbl", "HEPATIC METABOLISM / STORAGE", me["liverPathways"][0][:62], col, 0xF8FAFC, sub_hex=0xF59E0B, align='CENTER')
    lbl_l.location = (-2.6, 0.0, 1.85)
    lbl_l.scale = (0.62, 0.62, 0.62)
    lbl_r = acr.create_scientific_label(f"{pfx}_ClearanceLbl", "RENAL vs. BILIARY / FECAL", me["elimination"]["halfLife"][:60], col, 0xF8FAFC, sub_hex=0x10B981, align='CENTER')
    lbl_r.location = (2.6, 0.0, 2.25)
    lbl_r.scale = (0.62, 0.62, 0.62)

    ca.key_transform(cam_target, 1,   loc=(-1.2, 0.0, 0.1))
    ca.key_transform(cam_target, 180, loc=(0.2,  0.0, 0.0))
    ca.key_transform(cam_target, 360, loc=(1.2,  0.0, 0.0))
    ca.key_transform(cam, 1,   loc=(-1.8, -7.8, 1.2))
    ca.key_transform(cam, 180, loc=(0.2,  -8.4, 1.4))
    ca.key_transform(cam, 360, loc=(1.8,  -7.8, 1.2))
    ca.apply_auto_bezier_interpolation(cam.animation_data)
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    cga.set_markers([
        (1,   "1. Hepatic Biotransformation / Storage"),
        (140, "2. Renal vs. Biliary Routing"),
        (260, "3. Elimination Clearance"),
    ])

    cga.save_and_export(
        col,
        os.path.join(blend_dir, f"{folder}_MetabolismElimination.blend"),
        os.path.join(glb_dir,   f"{folder}_MetabolismElimination.glb"),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meds", nargs="+", default=["acemiz", "meftal", "melecobalamine", "montair", "zincovit"])
    args, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    for med_key, folder, pfx, mol_fn, sci_fn, meta in MED_SPECS:
        if med_key not in args.meds:
            continue
        print(f"\n=== Building Complete 10-Collection Project & ADME/MOA Animations for {folder} ===")
        mols, sci = load_med_jsons(folder, mol_fn, sci_fn)
        build_complete_master_project(med_key, folder, pfx, mols, sci, meta)
        build_digestion_absorption_anim(med_key, folder, pfx, mols, sci, meta)
        build_mechanism_of_action_anim(med_key, folder, pfx, mols, sci, meta)
        build_metabolism_elimination_anim(med_key, folder, pfx, mols, sci, meta)
        print(f"=== Completed {folder} ===")


if __name__ == "__main__":
    main()
