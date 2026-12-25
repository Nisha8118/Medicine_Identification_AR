r"""
Blender 5.2 LTS — First-Class Composition Explorer Animations (All 5 Medicines)
Visual Narrative Across All 5 Medicines:
  Act 1 (f=1..105)   : Show Different Individual Chemical Atoms (Element Showcase + Grouped Atom Cloud)
  Act 2 (f=105..215) : Atoms Combining smoothly into Verified 3D Active Ingredient Molecule(s) + Bonds
  Act 3 (f=215..320) : Molecules Flowing & Incorporating into Medicine-Specific Tablet Core + Coating Shell
  Act 4 (f=320..420) : Exploded Multi-Layer Composition Inspection + Reassembly + Final Tablet Showcase

Generates / Updates:
  Animations/<Folder>/Blender/<Short>_Composition.blend
  Animations/<Folder>/GLB/<Short>_Composition.glb
for: Acemiz, Meftal 250 DT, Melecobalamine, Montair, Zincovit.

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_composition_firstclass.py
"""

import json
import math
import os
import shutil
import sys
import bpy
import mathutils
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR   = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
GALLERY_ROOT = os.path.join(ROOT_DIR, "Animations")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr

FPS = 30
FRAME_START = 1
FRAME_END   = 420

ELEMENT_DISPLAY = {
    "C":  {"name": "Carbon",     "z": 6,  "hex": 0x475569, "rad": 0.30, "met": 0.35, "rough": 0.22, "emit": 0.14},
    "H":  {"name": "Hydrogen",   "z": 1,  "hex": 0xF8FAFC, "rad": 0.20, "met": 0.08, "rough": 0.18, "emit": 0.22},
    "O":  {"name": "Oxygen",     "z": 8,  "hex": 0xEF4444, "rad": 0.28, "met": 0.15, "rough": 0.18, "emit": 0.22},
    "N":  {"name": "Nitrogen",   "z": 7,  "hex": 0x3B82F6, "rad": 0.28, "met": 0.18, "rough": 0.18, "emit": 0.24},
    "Cl": {"name": "Chlorine",   "z": 17, "hex": 0x22C55E, "rad": 0.34, "met": 0.20, "rough": 0.18, "emit": 0.28},
    "S":  {"name": "Sulfur",     "z": 16, "hex": 0xEAB308, "rad": 0.33, "met": 0.22, "rough": 0.18, "emit": 0.26},
    "P":  {"name": "Phosphorus", "z": 15, "hex": 0xF97316, "rad": 0.33, "met": 0.20, "rough": 0.18, "emit": 0.26},
    "Co": {"name": "Cobalt",     "z": 27, "hex": 0xF472B6, "rad": 0.38, "met": 0.65, "rough": 0.14, "emit": 0.42},
    "F":  {"name": "Fluorine",   "z": 9,  "hex": 0x14B8A6, "rad": 0.27, "met": 0.18, "rough": 0.18, "emit": 0.24},
}

MED_COMP_CONFIGS = [
    {
        "key": "acemiz",
        "folder": "Acemiz",
        "file_prefix": "Acemiz",
        "mol_json": "acemiz_molecules.json",
        "scan_hex": 0x06B6D4,
        "active_hex": 0x06B6D4,
        "active_hex2": 0x38BDF8,
        "excipient_hex": 0xE2D5BE,
        "coating_label": "FILM COAT: Sunset Yellow FCF & TiO2 IP",
        "coating_sub": "Smooth protective film shell (Aceclofenac + Paracetamol)",
        "active_label": "ACTIVE MOLECULES: Aceclofenac + Paracetamol",
        "active_sub": "100 mg + 325 mg · C16H13Cl2NO4 & C8H9NO2 (PubChem 3D)",
        "excipient_label": "EXCIPIENTS (q.s.): Compressed Granular Matrix",
        "excipient_sub": "Pharmaceutical binders, disintegrants & flow aids",
    },
    {
        "key": "meftal",
        "folder": "Meftal_250_DT",
        "file_prefix": "Meftal_250_DT",
        "mol_json": "meftal_molecules.json",
        "scan_hex": 0xFBBF24,
        "active_hex": 0x38BDF8,
        "active_hex2": 0x0EA5E9,
        "excipient_hex": 0xF0E6C8,
        "coating_label": "SURFACE: Uncoated Dispersible (Tartrazine Yellow)",
        "coating_sub": "Pale yellow fast-dispersible outer tablet matrix",
        "active_label": "ACTIVE MOLECULE: Mefenamic Acid IP",
        "active_sub": "250 mg · C15H15NO2 (241.28 g/mol) PubChem 3D",
        "excipient_label": "EXCIPIENTS (q.s.): Dispersible Base & Sweeteners",
        "excipient_sub": "Fast-disintegrating dispersible carrier matrix",
    },
    {
        "key": "melecobalamine",
        "folder": "Melecobalamine",
        "file_prefix": "Melecobalamine",
        "mol_json": "melecobalamine_molecules.json",
        "scan_hex": 0xF43F5E,
        "active_hex": 0xF472B6,
        "active_hex2": 0xEC4899,
        "excipient_hex": 0xF3E7E9,
        "coating_label": "SUGAR COAT: Deep-Red Photoprotective Shell",
        "coating_sub": "Glossy sugar/film coat shielding light-sensitive B12",
        "active_label": "ACTIVE MOLECULE: Mecobalamin (Vit B12)",
        "active_sub": "500 mcg · C63H92CoN13O14P (RCSB Co-Corrin 3D)",
        "excipient_label": "EXCIPIENTS (q.s.): Sugar-Coat & Tablet Base",
        "excipient_sub": "Stabilizing tablet core & pharmaceutical binders",
    },
    {
        "key": "montair",
        "folder": "Montair",
        "file_prefix": "Montair",
        "mol_json": "montair_molecules.json",
        "scan_hex": 0x14B8A6,
        "active_hex": 0x38BDF8,
        "active_hex2": 0xEC4899,
        "excipient_hex": 0xF2EAE4,
        "coating_label": "BILAYER: Pink-Peach + Off-White Compressed Layers",
        "coating_sub": "Iron-oxide tinted bilayered uncoated architecture",
        "active_label": "ACTIVE MOLECULES: Montelukast + Levocetirizine",
        "active_sub": "10 mg + 5 mg · C35H36ClNO3S & C21H25ClN2O3",
        "excipient_label": "EXCIPIENTS (q.s.): Dual-Layer Tablet Matrix",
        "excipient_sub": "Microcrystalline lactose/starch bilayer binders",
    },
    {
        "key": "zincovit",
        "folder": "Zincovit",
        "file_prefix": "Zincovit",
        "mol_json": "zincovit_molecules.json",
        "scan_hex": 0x10B981,
        "active_hex": 0x22C55E,
        "active_hex2": 0x10B981,
        "excipient_hex": 0xEAE0C8,
        "coating_label": "COAT: Glossy Dark-Green Sugar/Film Layer",
        "coating_sub": "Glazing agents (INS 901/903) & permitted green coat",
        "active_label": "ACTIVE VITAMINS & MINERALS (ZINCOVIT)",
        "active_sub": "Vit C (C6H8O6), B3 (C6H6N2O), B2 (C17H20N4O6) + Minerals",
        "excipient_label": "EXCIPIENTS: Sugar, Lactose, Starch & Carriers",
        "excipient_sub": "Protective vitamin-mineral compressed core",
    },
]


def backup_composition_once(folder, short):
    bak_dir = os.path.join(GALLERY_ROOT, folder, "Backups")
    os.makedirs(bak_dir, exist_ok=True)
    for sub, ext in (("Blender", ".blend"), ("GLB", ".glb")):
        src = os.path.join(GALLERY_ROOT, folder, sub, f"{short}_Composition{ext}")
        dst = os.path.join(bak_dir, f"{short}_Composition_pre_firstclass{ext}")
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)


def make_text_mesh(name, text_str, col, hex_col, size=0.14, align='CENTER', emit=0.95):
    bpy.ops.object.text_add(location=(0.0, 0.0, 0.0))
    txt = bpy.context.active_object
    txt.data.body = text_str
    txt.data.align_x = align
    txt.data.align_y = 'CENTER'
    txt.data.size = size
    txt.data.resolution_u = 3
    txt.data.extrude = 0.007
    txt.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.select_all(action='DESELECT')
    txt.select_set(True)
    bpy.context.view_layer.objects.active = txt
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.active_object
    obj.name = name
    mat = acr.make_emissive_mat(name + "_Mat", hex_col, roughness=0.22, metallic=0.22, emit_strength=emit)
    obj.data.materials.append(mat)
    ctm.link_to_collection(obj, col)
    return obj


def build_shared_cpk_library(pfx):
    """Builds compact instanced CPK sphere meshes + bond cylinder + orbital ring meshes."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=(0, 0, 0))
    sp = bpy.context.active_object
    for p in sp.data.polygons:
        p.use_smooth = True
    base_sphere = sp.data
    bpy.data.objects.remove(sp, do_unlink=True)

    sphere_by_sym = {}
    for sym, ed in ELEMENT_DISPLAY.items():
        sm = base_sphere.copy()
        sm.name = f"{pfx}_AtomSphere_{sym}"
        mat = acr.make_emissive_mat(
            f"{pfx}_AtomMat_{sym}", ed["hex"],
            roughness=ed["rough"], metallic=ed["met"], emit_strength=ed["emit"]
        )
        sm.materials.clear()
        sm.materials.append(mat)
        sphere_by_sym[sym] = sm
    bpy.data.meshes.remove(base_sphere)

    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.0, depth=1.0, location=(0, 0, 0))
    cy = bpy.context.active_object
    for p in cy.data.polygons:
        p.use_smooth = True
    bond_mesh = cy.data
    bond_mesh.name = f"{pfx}_BondCyl"
    bond_mat = acr.make_emissive_mat(f"{pfx}_BondMat", 0xCBD5E1, roughness=0.22, metallic=0.65, emit_strength=0.14)
    bond_mesh.materials.append(bond_mat)
    bpy.data.objects.remove(cy, do_unlink=True)

    bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=8, major_radius=1.0, minor_radius=0.045, location=(0, 0, 0))
    tr = bpy.context.active_object
    for p in tr.data.polygons:
        p.use_smooth = True
    ring_mesh = tr.data
    ring_mesh.name = f"{pfx}_OrbitalRing"
    ring_mat = acr.make_emissive_mat(f"{pfx}_OrbitalRingMat", 0x38BDF8, roughness=0.15, metallic=0.30, emit_strength=1.45)
    ring_mesh.materials.append(ring_mat)
    bpy.data.objects.remove(tr, do_unlink=True)

    return sphere_by_sym, bond_mesh, ring_mesh


def add_keyed_vis_scale(obj, intervals, target_loc=(0, 0, 0), target_scale=1.0):
    """Smoothly shows/hides non-morph objects over active frame intervals [(f_in, f_hold_start, f_hold_end, f_out), ...]."""
    ca.key_transform(obj, 1, loc=target_loc, scale=0.0001)
    for f0, f1, f2, f3 in intervals:
        if f0 > 1:
            ca.key_transform(obj, f0, loc=target_loc, scale=0.0001)
        ca.key_transform(obj, f1, loc=target_loc, scale=target_scale)
        ca.key_transform(obj, f2, loc=target_loc, scale=target_scale)
        ca.key_transform(obj, f3, loc=target_loc, scale=0.0001)
    if intervals[-1][3] < FRAME_END:
        ca.key_transform(obj, FRAME_END, loc=target_loc, scale=0.0001)
    ca.apply_auto_bezier_interpolation(obj.animation_data)


def build_firstclass_composition_scene(cfg):
    key = cfg["key"]
    spec = ctm.MEDICINES[key]
    pfx = spec["prefix"]
    folder = cfg["folder"]
    short = cfg["file_prefix"]

    backup_composition_once(folder, short)
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)

    mol_path = os.path.join(GALLERY_ROOT, folder, "Data", cfg["mol_json"])
    with open(mol_path, encoding="utf-8") as f:
        mol_json = json.load(f)
    active_mols = mol_json["activeIngredients"]

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.25)
    cga.configure_eevee(FRAME_START, FRAME_END)
    col = ctm.get_or_create_collection(spec["collection"])

    comp_root = ca.create_empty(f"{pfx}_COMP_ROOT", col, (0.0, 0.0, 0.0))
    sphere_by_sym, bond_mesh, ring_mesh = build_shared_cpk_library(pfx)

    # Collect ordered distinct elements present across this medicine's active molecules
    seen_syms = []
    for m in active_mols:
        for el in m.get("elements", []):
            if el["symbol"] not in seen_syms and el["symbol"] in ELEMENT_DISPLAY:
                seen_syms.append(el["symbol"])
    if not seen_syms:
        seen_syms = ["C", "H", "O", "N"]

    # Order with C, H, O, N first then heteroatoms (Cl, S, P, Co)
    prio = {"C": 0, "H": 1, "O": 2, "N": 3, "Cl": 4, "S": 5, "P": 6, "Co": 7, "F": 8}
    seen_syms.sort(key=lambda s: prio.get(s, 99))

    # ── STAGE BANNER HEADERS (Swap smoothly across the 4 acts) ──────────────────
    elem_str = " · ".join(seen_syms)
    hdr1 = make_text_mesh(f"{pfx}_HDR_STAGE1", f"1. DIFFERENT CHEMICAL ATOMS  ({elem_str})", col, 0x38BDF8, size=0.145)
    hdr2 = make_text_mesh(f"{pfx}_HDR_STAGE2", "2. ATOMS COMBINING INTO ACTIVE MOLECULE(S)", col, 0x22D3EE, size=0.145)
    hdr3 = make_text_mesh(f"{pfx}_HDR_STAGE3", f"3. MOLECULES FORMING {spec['label'].upper()} TABLET", col, 0xFBBF24, size=0.145)
    hdr4 = make_text_mesh(f"{pfx}_HDR_STAGE4", f"4. {spec['label'].upper()} COMPOSITION — ACTIVE VS EXCIPIENTS", col, 0xF8FAFC, size=0.140)
    for h in (hdr1, hdr2, hdr3, hdr4):
        h.parent = comp_root
    add_keyed_vis_scale(hdr1, [(1, 8, 96, 106)],             target_loc=(0.0, 0.0, 1.62), target_scale=1.0)
    add_keyed_vis_scale(hdr2, [(104, 114, 206, 216)],        target_loc=(0.0, 0.0, 1.66), target_scale=1.0)
    add_keyed_vis_scale(hdr3, [(214, 224, 312, 322)],        target_loc=(0.0, 0.0, 1.56), target_scale=1.0)
    add_keyed_vis_scale(hdr4, [(320, 328, 374, 384)],        target_loc=(1.10, 0.0, 1.62), target_scale=1.0)

    # Subtle glowing horizontal laboratory pedestal ring
    floor_ring = acr.build_calibration_ring(
        f"{pfx}_LabPedestalRing", 2.65, 0.020, col,
        acr.make_emissive_mat(f"{pfx}_PedestalRingMat", cfg["scan_hex"], roughness=0.2, metallic=0.5, emit_strength=0.65)
    )
    floor_ring.location = (0.0, 0.0, -1.35)
    floor_ring.parent = comp_root

    # ── ACT 1: HERO ELEMENT SPECIMEN SHOWCASE (Frames 1..110) ──────────────────
    n_el = len(seen_syms)
    el_span = min(5.4, 1.08 * max(1, n_el - 1))
    for i, sym in enumerate(seen_syms):
        ed = ELEMENT_DISPLAY[sym]
        ex = 0.0 if n_el == 1 else -el_span * 0.5 + (i / (n_el - 1)) * el_span
        ez = 0.52 + 0.14 * math.sin(i * 0.85)
        e_grp = ca.create_empty(f"{pfx}_EL_SHOW_{sym}", col, (ex, 0.0, ez))
        e_grp.parent = comp_root

        # Hero sphere
        sp = bpy.data.objects.new(f"{pfx}_EL_SPHERE_{sym}", sphere_by_sym[sym])
        sp.scale = (ed["rad"] * 1.35,) * 3
        sp.parent = e_grp
        ctm.link_to_collection(sp, col)

        # Dual orbital electron rings
        for ri, tilt in enumerate((34.0, -34.0)):
            ro = bpy.data.objects.new(f"{pfx}_EL_RING_{sym}_{ri}", ring_mesh)
            ro.scale = (ed["rad"] * 1.95,) * 3
            ro.parent = e_grp
            ctm.link_to_collection(ro, col)
            ca.key_transform(ro, 1,   rot_deg=(tilt, 0.0, ri * 45.0))
            ca.key_transform(ro, 110, rot_deg=(tilt, 0.0, ri * 45.0 + (360.0 if ri == 0 else -360.0)))
            ca.apply_auto_bezier_interpolation(ro.animation_data)

        # Crisp element symbol + Z badge (use light slate label for Carbon so text stays bright on dark studio)
        lbl_hex = 0xCBD5E1 if sym == "C" else ed["hex"]
        lbl = make_text_mesh(f"{pfx}_EL_LBL_{sym}", f"{sym} (Z={ed['z']})\n{ed['name']}", col, lbl_hex, size=0.108)
        lbl.location = (0.0, 0.0, -ed["rad"] * 1.7 - 0.18)
        lbl.parent = e_grp

        # Gentle hover + shrink out cleanly at f=102..114
        ca.key_transform(e_grp, 1,   loc=(ex, 0.0, ez),        rot_deg=(0, 0, -10), scale=0.001)
        ca.key_transform(e_grp, 14,  loc=(ex, 0.0, ez + 0.06), rot_deg=(0, 0, 0),   scale=1.0)
        ca.key_transform(e_grp, 55,  loc=(ex, 0.0, ez + 0.12), rot_deg=(0, 0, 14),  scale=1.0)
        ca.key_transform(e_grp, 96,  loc=(ex, 0.0, ez + 0.04), rot_deg=(0, 0, 24),  scale=1.0)
        ca.key_transform(e_grp, 112, loc=(ex, 0.0, ez - 0.20), rot_deg=(0, 0, 40),  scale=0.0001)
        ca.key_transform(e_grp, FRAME_END, loc=(ex, 0.0, ez - 0.20), scale=0.0001)
        ca.apply_auto_bezier_interpolation(e_grp.animation_data)

    # ── ACT 2 & ACT 3: CONSTITUENT ATOMS -> BONDS -> MOLECULES -> TABLET ──────
    n_mols = len(active_mols)
    if n_mols == 1:
        mol_offsets = [Vector((0.0, 0.0, 0.08))]
        half_span = 1.65
    elif n_mols == 2:
        mol_offsets = [Vector((-1.58, 0.0, 0.08)), Vector((1.58, 0.0, 0.08))]
        half_span = 1.25
    else:
        mol_offsets = [Vector((-2.05, 0.0, 0.05)), Vector((0.0, 0.0, 0.18)), Vector((2.05, 0.0, 0.05))]
        half_span = 0.92

    # Group anchors so atoms visibly cluster by element before combining into molecules!
    sym_cluster_anchor = {}
    for i, sym in enumerate(seen_syms):
        ang = -math.pi * 0.72 + (i / max(1, n_el - 1)) * (math.pi * 1.44) if n_el > 1 else 0.0
        sym_cluster_anchor[sym] = Vector((math.sin(ang) * 2.55, 0.55 + (i % 2) * 0.45, -0.45 + (i % 3) * 0.22))

    # Container holding the molecules inside exploded tablet view (f=322..378) as well!
    exploded_mol_preview = ca.create_empty(f"{pfx}_COMP_MOL_EXPLODE", col, (0.0, 0.0, 0.0))
    exploded_mol_preview.parent = comp_root

    up_vec = Vector((0, 0, 1))
    for mi, mdata in enumerate(active_mols):
        atoms = mdata["atoms"]
        bonds = mdata["bonds"]
        off = mol_offsets[mi]

        max_coord = max(max(abs(a["x"]), abs(a["y"]), abs(a["z"])) for a in atoms)
        dense = len(atoms) > 90
        eff_half = 1.15 if dense else half_span
        mscale = min(0.55, eff_half / max(max_coord, 1.0))
        r_mult = 0.72 if dense else 1.0

        mol_grp = ca.create_empty(f"{pfx}_MOL_{mi}_GROUP", col, off)
        mol_grp.parent = comp_root

        # Molecule motion across Act 2 (form & showcase at off) -> Act 3 (converge into tablet center (0,0,0))
        ca.key_transform(mol_grp, 1,   loc=off, rot_deg=(0, 0, 0),    scale=1.0)
        ca.key_transform(mol_grp, 165, loc=off, rot_deg=(14, 0, 0),   scale=1.0)
        ca.key_transform(mol_grp, 214, loc=off, rot_deg=(18, 0, 110), scale=1.0)
        ca.key_transform(mol_grp, 265, loc=off * 0.35 + Vector((0, 0, 0.30)), rot_deg=(10, 0, 220), scale=0.48)
        ca.key_transform(mol_grp, 290, loc=(0.0, 0.0, 0.0), rot_deg=(0, 0, 320), scale=0.18)
        ca.key_transform(mol_grp, 298, loc=(0.0, 0.0, 0.0), rot_deg=(0, 0, 360), scale=0.0001)
        ca.key_transform(mol_grp, 322, loc=(0.0, 0.0, 0.0), scale=0.0001)
        # Re-emerge gently as compact molecule inside the active exploded zone (f=328..372)!
        ex_loc = Vector(((-0.75 if mi == 0 else 0.75) if n_mols == 2 else (-0.95 + mi * 0.95 if n_mols == 3 else 0.0), 0.0, 0.44))
        ca.key_transform(mol_grp, 336, loc=ex_loc, rot_deg=(16, 0, 370), scale=0.22)
        ca.key_transform(mol_grp, 366, loc=ex_loc, rot_deg=(18, 0, 440), scale=0.22)
        ca.key_transform(mol_grp, 384, loc=(0.0, 0.0, 0.0), rot_deg=(0, 0, 480), scale=0.0001)
        ca.key_transform(mol_grp, FRAME_END, loc=(0.0, 0.0, 0.0), scale=0.0001)
        ca.apply_auto_bezier_interpolation(mol_grp.animation_data)

        # Molecule calibration halo ring + 3D chemical formula plaque (Act 2 showcase)
        mol_hex = int(str(mdata.get("moleculeColorHex") or "#38BDF8").replace("#", ""), 16)
        m_ring = acr.build_calibration_ring(
            f"{pfx}_MOL_{mi}_HALO", eff_half * 0.96, 0.016, col,
            acr.make_emissive_mat(f"{pfx}_MOL_{mi}_HaloMat", mol_hex, roughness=0.2, metallic=0.4, emit_strength=1.4)
        )
        m_ring.parent = comp_root
        add_keyed_vis_scale(m_ring, [(158, 174, 212, 224)], target_loc=(off.x, off.y, off.z - 0.15), target_scale=1.0)

        short_nm = mdata["name"].split("(")[0].replace(" IP", "").strip().upper()
        mw_clean = str(mdata.get("molecularWeight", "")).split("(")[0].strip()
        m_lbl = make_text_mesh(
            f"{pfx}_MOL_{mi}_LABEL",
            f"{short_nm}\n{mdata['formula']} · {mw_clean}",
            col, mol_hex, size=0.115
        )
        m_lbl.parent = comp_root
        add_keyed_vis_scale(m_lbl, [(164, 178, 212, 224)], target_loc=(off.x, off.y, -1.24), target_scale=1.0)

        # Atoms: element-grouped cloud (f=55..105) -> converge into verified 3D molecular coordinates (f=108..165)
        aid_pos = {}
        for ai, a in enumerate(atoms):
            sym = a["symbol"]
            target_p = Vector((a["x"] * mscale, a["y"] * mscale, a["z"] * mscale))
            aid_pos[a["aid"]] = target_p
            rs = max(0.068, a.get("radius", 0.25) * mscale * 1.55 * r_mult)

            # Deterministic spread around element cluster anchor (zero randomness drift)
            anchor = sym_cluster_anchor.get(sym, Vector((0, 0.5, 0))) - off
            ang1 = (ai * 2.39996 + mi * 1.7)
            ring_r = 0.22 + 0.04 * (ai % 9)
            start_p = anchor + Vector((math.cos(ang1) * ring_r, math.sin(ang1) * 0.22, math.sin(ang1 * 0.7) * 0.26))
            mid_arc = (start_p + target_p) * 0.5 + Vector((0.0, -0.35, 0.35 + 0.18 * math.sin(ai)))

            ao = bpy.data.objects.new(f"{pfx}_COMP_ACTIVE_MOL{mi}_Atom_{sym}_{a['aid']}", sphere_by_sym[sym])
            ao.parent = mol_grp
            ctm.link_to_collection(ao, col)

            # Heavy atoms assemble first (f=142..155), outer H atoms snap in slightly later (f=154..166)
            f_dock = (154 if sym == "H" else 142) + (ai % 12)
            f_launch = 104 + (ai % 10)
            ca.key_transform(ao, 1,        loc=start_p,  scale=0.0001)
            ca.key_transform(ao, 56,       loc=start_p,  scale=0.0001)
            ca.key_transform(ao, 78,       loc=start_p,  scale=rs * 0.90)
            ca.key_transform(ao, f_launch, loc=start_p,  scale=rs * 0.90)
            ca.key_transform(ao, (f_launch + f_dock) // 2, loc=mid_arc, scale=rs * 1.05)
            ca.key_transform(ao, f_dock,   loc=target_p, scale=rs)
            ca.key_transform(ao, FRAME_END, loc=target_p, scale=rs)
            ca.apply_auto_bezier_interpolation(ao.animation_data)

        # Bonds: ignite & grow along inter-atomic axis as atoms dock (f=146..180)
        cyl_r_single = (0.042 if dense else 0.056) * mscale
        cyl_r_double = (0.030 if dense else 0.038) * mscale
        for bi, b in enumerate(bonds):
            p1 = aid_pos.get(b["aid1"])
            p2 = aid_pos.get(b["aid2"])
            if p1 is None or p2 is None:
                continue
            vec = p2 - p1
            length = vec.length
            if length < 1e-4:
                continue
            mid = (p1 + p2) * 0.5
            rot_eul = up_vec.rotation_difference(vec.normalized()).to_euler()
            order = int(b.get("order", 1))
            if order >= 2 and length > 0.14:
                perp = vec.cross(Vector((0, 0, 1)))
                if perp.length < 1e-3:
                    perp = vec.cross(Vector((1, 0, 0)))
                perp = perp.normalized() * (0.040 * mscale)
                offsets = (-perp, perp)
                cr = cyl_r_double
            else:
                offsets = (Vector((0, 0, 0)),)
                cr = cyl_r_single

            fb0 = 148 + (bi % 14)
            fb1 = fb0 + 16
            for sub_i, boff in enumerate(offsets):
                bo = bpy.data.objects.new(f"{pfx}_COMP_ACTIVE_MOL{mi}_Bond_{bi}_{sub_i}", bond_mesh)
                bo.parent = mol_grp
                ctm.link_to_collection(bo, col)
                ca.key_transform(bo, 1,   loc=mid + boff, rot_deg=tuple(math.degrees(r) for r in rot_eul), scale=(cr, cr, 0.0001))
                ca.key_transform(bo, fb0, loc=mid + boff, rot_deg=tuple(math.degrees(r) for r in rot_eul), scale=(cr, cr, 0.0001))
                ca.key_transform(bo, fb1, loc=mid + boff, rot_deg=tuple(math.degrees(r) for r in rot_eul), scale=(cr, cr, length))
                ca.key_transform(bo, FRAME_END, loc=mid + boff, rot_deg=tuple(math.degrees(r) for r in rot_eul), scale=(cr, cr, length))
                ca.apply_auto_bezier_interpolation(bo.animation_data)

    # ── ACT 3 & ACT 4: TABLET SHELL HALVES + GRANULAR EXCIPIENT CORE + ACTIVE WAFERS ─
    outer_mats = ca.create_medicine_tablet_materials(spec)
    top_coat, bot_coat = acr.build_hollow_coating_caps(spec, col, outer_mats[0])
    if spec["is_bilayer"] and len(outer_mats) > 1:
        bot_coat.data.materials.clear()
        bot_coat.data.materials.append(outer_mats[1])
    top_coat.parent = comp_root
    bot_coat.parent = comp_root

    # Coating caps hidden until Act 3 tablet assembly (f=244), close cleanly at f=294,
    # explode at f=324..370, reassemble at f=390..420
    for obj, z_enter, z_exp in ((top_coat, 1.55, 0.88), (bot_coat, -1.55, -0.82)):
        ca.key_transform(obj, 1,   loc=(0, 0, z_enter), scale=0.0001)
        ca.key_transform(obj, 238, loc=(0, 0, z_enter), scale=0.0001)
        ca.key_transform(obj, 255, loc=(0, 0, z_enter * 0.72), scale=1.0)
        ca.key_transform(obj, 294, loc=(0, 0, 0.0), scale=1.0)
        ca.key_transform(obj, 320, loc=(0, 0, 0.0), scale=1.0)
        ca.key_transform(obj, 338, loc=(0, 0, z_exp), scale=1.0)
        ca.key_transform(obj, 368, loc=(0, 0, z_exp), scale=1.0)
        ca.key_transform(obj, 388, loc=(0, 0, 0.0), scale=1.0)
        ca.key_transform(obj, FRAME_END, loc=(0, 0, 0.0), scale=1.0)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    # Inactive Granular Excipient Matrix Core
    exc_mat = acr.make_granular_matrix_mat(f"{pfx}_ExcipientCore_Mat", base_hex=cfg["excipient_hex"])
    exc_mesh = ctm.build_tablet_mesh(f"{pfx}_EXCIPIENTS_CORE_MESH", spec, scale=0.80)
    exc_mesh.materials.append(exc_mat)
    exc_obj = bpy.data.objects.new(f"{pfx}_COMP_EXCIPIENTS", exc_mesh)
    exc_obj.parent = comp_root
    ctm.link_to_collection(exc_obj, col)

    ca.key_transform(exc_obj, 1,   loc=(0, 0, 0.0), scale=0.0001)
    ca.key_transform(exc_obj, 240, loc=(0, 0, 0.0), scale=0.0001)
    ca.key_transform(exc_obj, 276, loc=(0, 0, 0.0), scale=0.90)
    ca.key_transform(exc_obj, 294, loc=(0, 0, 0.0), scale=0.82)
    ca.key_transform(exc_obj, 320, loc=(0, 0, 0.0), scale=0.82)
    ca.key_transform(exc_obj, 338, loc=(0, 0, -0.25), scale=0.92)
    ca.key_transform(exc_obj, 368, loc=(0, 0, -0.25), scale=0.92)
    ca.key_transform(exc_obj, 388, loc=(0, 0, 0.0), scale=0.0001)
    ca.key_transform(exc_obj, FRAME_END, loc=(0, 0, 0.0), scale=0.0001)
    ca.apply_auto_bezier_interpolation(exc_obj.animation_data)

    # Active Crystal Carrier Wafers (sit inside active layer during Act 3 assembly & Act 4 explode)
    g = spec["geom"]
    core_r = min(g["length"], g["width"]) * 0.23
    act_mat1 = acr.make_emissive_mat(f"{pfx}_API1_Mat", cfg["active_hex"], roughness=0.18, metallic=0.25, emit_strength=0.45)
    act_1 = acr.build_beveled_hex_wafer(f"{pfx}_COMP_ACTIVE_PRIMARY", core_r, 0.14, col, act_mat1)
    act_1.parent = comp_root
    active_wafers = [(act_1, -0.34 if n_mols >= 2 else 0.0)]
    if n_mols >= 2:
        act_mat2 = acr.make_emissive_mat(f"{pfx}_API2_Mat", cfg["active_hex2"], roughness=0.18, metallic=0.25, emit_strength=0.45)
        act_2 = acr.build_beveled_hex_wafer(f"{pfx}_COMP_ACTIVE_SECONDARY", core_r * 0.92, 0.13, col, act_mat2)
        act_2.parent = comp_root
        active_wafers.append((act_2, 0.34))

    for w_obj, wx in active_wafers:
        ca.key_transform(w_obj, 1,   loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(w_obj, 255, loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(w_obj, 282, loc=(wx * 0.5, 0, 0.04), rot_deg=(0, 0, 90), scale=0.75)
        ca.key_transform(w_obj, 296, loc=(0, 0, 0.0), scale=0.0001)
        ca.key_transform(w_obj, 322, loc=(0, 0, 0.0), scale=0.0001)
        ca.key_transform(w_obj, 340, loc=(wx, 0, 0.16), rot_deg=(0, 0, 180), scale=1.0)
        ca.key_transform(w_obj, 368, loc=(wx, 0, 0.16), rot_deg=(0, 0, 270), scale=1.0)
        ca.key_transform(w_obj, 386, loc=(0, 0, 0.0), scale=0.0001)
        ca.key_transform(w_obj, FRAME_END, loc=(0, 0, 0.0), scale=0.0001)
        ca.apply_auto_bezier_interpolation(w_obj.animation_data)

    # Stadium laser scan ring sweeping formed tablet (f=292..320)
    scan_mat = acr.make_emissive_mat(f"{pfx}_ScanRing_Mat", cfg["scan_hex"], roughness=0.1, metallic=0.3, emit_strength=2.8)
    scan_ring = acr.build_stadium_scan_ring(f"{pfx}_SCAN_RING", spec, 1.18, col, scan_mat)
    scan_ring.parent = comp_root
    ca.key_transform(scan_ring, 1,   loc=(0, 0, 0.8), scale=0.0001)
    ca.key_transform(scan_ring, 290, loc=(0, 0, 0.8), scale=0.0001)
    ca.key_transform(scan_ring, 296, loc=(0, 0, 0.45), scale=1.0)
    ca.key_transform(scan_ring, 314, loc=(0, 0, -0.45), scale=1.0)
    ca.key_transform(scan_ring, 320, loc=(0, 0, -0.60), scale=0.0001)
    ca.key_transform(scan_ring, FRAME_END, loc=(0, 0, -0.60), scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_ring.animation_data)

    # Exploded Act 4 Scientific Labels & Elbow Callout Lines (f=328..372)
    lbl_coat = acr.create_scientific_label(f"{pfx}_LABEL_COATING", cfg["coating_label"], cfg["coating_sub"], col, 0xFBBF24)
    lbl_act  = acr.create_scientific_label(f"{pfx}_LABEL_ACTIVE",  cfg["active_label"],  cfg["active_sub"],  col, cfg["active_hex"])
    lbl_exc  = acr.create_scientific_label(f"{pfx}_LABEL_EXCIPIENTS", cfg["excipient_label"], cfg["excipient_sub"], col, 0xE2E8F0)

    ln_coat, _ = acr.create_elbow_callout(f"{pfx}_LINE_COATING",    (0.55, 0.0, 0.88),  (1.05, 0.0, 1.02),  (1.30, 0.0, 1.02),  col, 0xFBBF24)
    ln_act,  _ = acr.create_elbow_callout(f"{pfx}_LINE_ACTIVE",     (0.45, 0.0, 0.34),  (1.05, 0.0, 0.38),  (1.30, 0.0, 0.38),  col, cfg["active_hex"])
    ln_exc,  _ = acr.create_elbow_callout(f"{pfx}_LINE_EXCIPIENTS", (0.55, 0.0, -0.25), (1.05, 0.0, -0.32), (1.30, 0.0, -0.32), col, 0xCBD5E1)

    for obj, tloc in (
        (lbl_coat, (1.36, 0.0, 1.02)),
        (lbl_act,  (1.36, 0.0, 0.38)),
        (lbl_exc,  (1.36, 0.0, -0.32)),
        (ln_coat,  ln_coat.location[:]),
        (ln_act,   ln_act.location[:]),
        (ln_exc,   ln_exc.location[:]),
    ):
        obj.parent = comp_root
        add_keyed_vis_scale(obj, [(326, 336, 368, 376)], target_loc=tloc, target_scale=1.0)

    # Root turntable choreography across all 4 acts
    ca.key_transform(comp_root, 1,   rot_deg=(12, 0, -10))
    ca.key_transform(comp_root, 105, rot_deg=(10, 0, 12))
    ca.key_transform(comp_root, 215, rot_deg=(14, 0, -8))
    ca.key_transform(comp_root, 300, rot_deg=(24, 0, 180))
    ca.key_transform(comp_root, 338, rot_deg=(10, 0, 355))
    ca.key_transform(comp_root, 370, rot_deg=(12, 0, 365))
    ca.key_transform(comp_root, 420, rot_deg=(22, 0, 720))
    ca.apply_auto_bezier_interpolation(comp_root.animation_data)

    # Studio Lighting & Camera Animation for Blender Timeline / Renders
    if bg:
        bg.inputs["Strength"].default_value = 0.24
    spot.data.energy = 2400.0
    rim.data.energy = 1200.0
    fill.data.energy = 680.0

    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.25))
    ca.key_transform(cam_target, 105, loc=(0.0, 0.0, 0.20))
    ca.key_transform(cam_target, 215, loc=(0.0, 0.0, 0.16))
    ca.key_transform(cam_target, 295, loc=(0.0, 0.0, 0.08))
    ca.key_transform(cam_target, 338, loc=(1.35, 0.0, 0.20))
    ca.key_transform(cam_target, 372, loc=(1.35, 0.0, 0.20))
    ca.key_transform(cam_target, 420, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(0.0, -8.3, 1.30))
    ca.key_transform(cam, 105, loc=(0.0, -8.1, 1.25))
    ca.key_transform(cam, 215, loc=(0.0, -7.8, 1.18))
    ca.key_transform(cam, 298, loc=(0.15, -4.8, 0.98))
    ca.key_transform(cam, 338, loc=(1.30, -9.6, 1.25))
    ca.key_transform(cam, 372, loc=(1.30, -9.6, 1.25))
    ca.key_transform(cam, 420, loc=(0.15, -4.5, 0.95))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Different Atoms"),
        (58,  "Element Atom Cloud"),
        (105, "2. Atoms -> Molecule"),
        (150, "Covalent Bond Ignition"),
        (185, "Active Molecule(s) Formed"),
        (215, "3. Molecules -> Tablet"),
        (265, "Shell & Core Formulation"),
        (296, "Complete Tablet Scan"),
        (325, "4. Exploded Layers"),
        (388, "Reassemble & 360 Showcase"),
    ])

    blend_path = os.path.join(blend_dir, f"{short}_Composition.blend")
    glb_path   = os.path.join(glb_dir,   f"{short}_Composition.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    only = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    print("\n" + "=" * 78)
    print("Blender 5.2 — First-Class Atom -> Molecule -> Tablet Composition (All 5 Medicines)")
    print("=" * 78)
    for cfg in MED_COMP_CONFIGS:
        if only and cfg["key"] not in only:
            continue
        print(f"\n>>> Building First-Class Composition: {ctm.MEDICINES[cfg['key']]['label']} ...")
        build_firstclass_composition_scene(cfg)
    print("\n" + "=" * 78)
    print("ALL COMPOSITION .BLEND & .GLB FILES BUILT SUCCESSFULLY!")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
