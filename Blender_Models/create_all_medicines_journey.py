r"""
Blender 5.2 LTS — Unified Tablet-to-Atoms Cinematic Journey + Individual Verified Molecule Generator
Builds complete holographic Tablet -> Macro -> Scan -> X-Ray -> Split Cutaway -> Microscopic ->
Verified Multi-Molecule Constellation -> Atom-Filling Zoom -> Conceptual Quantum Model -> Reverse Return
for:
  - meftal         (Meftal 250 DT: Mefenamic Acid IP 250 mg — Tartrazine pale-yellow uncoated dispersible)
  - melecobalamine (Melecobalamine: Co-Methylcobalamin 500 mcg — deep-red sugar-coated soft oval, Co Z=27!)
  - montair        (Montair-LC: Montelukast 10 mg + Levocetirizine 5 mg — bilayer pink-peach / white round)
  - zincovit       (Zincovit: Ascorbic Acid, Niacinamide, Riboflavin + GSE/Minerals — dark-green glossy round)

Also builds individual 300-frame verified molecular .blend / .glb files for every API molecule above.
"""

import argparse
import json
import math
import os
import random
import shutil
import sys
import bpy
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr


MEDICINE_CONFIGS = {
    "meftal": {
        "folder": "Meftal_250_DT",
        "prefix": "MEFTAL",
        "json": "meftal_molecules.json",
        "scan_hex": 0xFBBF24,
        "core_hex": 0xE5CC52,
        "surface_rough": 0.64,
        "coat_weight": 0.08,
        "noise_scale": 34.0,
        "bump_strength": 0.14,
        "hero_symbol": "N",
        "hero_elem_name": "Nitrogen",
        "hero_z": 7,
        "hero_color": 0x2563EB,
        "hero_mol_index": 0,
        "hud_title": "MEFTAL-250 DT — MEFENAMIC ACID (C15H15NO2)",
        "hud_sub": "250 mg Uncoated Dispersible NSAID | Colour: Tartrazine + Dispersible Excipients q.s.",
        "cut_sub": "Illustrative Uncoated Dispersible Core (Mefenamic Acid 250 mg)",
        "mol_sub": "Verified PubChem 3D Conformer: Mefenamic Acid (CID 4044, C15H15NO2, 241.28 g/mol)",
        "atom_label": "ATOM ZOOM: NITROGEN (N · Z=7)",
        "atom_sub": "Amine Bridge Atom in Mefenamic Acid | Not actual solid-state atomic packing",
        "quantum_label": "CONCEPTUAL ATOMIC MODEL · NITROGEN (Z=7)",
        "quantum_sub": "Educational 7p+ 7n Nucleus & Electron Probability Cloud (Probabilistic Orbitals)",
    },
    "melecobalamine": {
        "folder": "Melecobalamine",
        "prefix": "MELECO",
        "json": "melecobalamine_molecules.json",
        "scan_hex": 0xF43F5E,
        "core_hex": 0xF1C5CC,
        "surface_rough": 0.14,
        "coat_weight": 0.88,
        "noise_scale": 52.0,
        "bump_strength": 0.05,
        "hero_symbol": "Co",
        "hero_elem_name": "Cobalt",
        "hero_z": 27,
        "hero_color": 0xF472B6,
        "hero_mol_index": 0,
        "hud_title": "MELECOBALAMINE — MECOBALAMIN (C63H92CoN13O14P)",
        "hud_sub": "500 mcg Vitamin B12 Coenzyme | Photoprotective Deep-Red Sugar-Coated Soft Oval",
        "cut_sub": "Illustrative Sugar-Coat Shell & Core Matrix (Mecobalamin 500 mcg)",
        "mol_sub": "Verified RCSB CCD 3D Structure: Co-Methylcobalamin (COB, C63H92CoN13O14P, 1345.39 g/mol)",
        "atom_label": "ATOM ZOOM: COBALT (Co · Z=27)",
        "atom_sub": "Central Corrin-Ring Co(III) Metal Ion | Chemical structure, not microscopic tablet layout",
        "quantum_label": "CONCEPTUAL ATOMIC MODEL · COBALT (Z=27)",
        "quantum_sub": "Educational 27-Proton Corrin Center & 3d/4s Electron Probability Cloud",
    },
    "montair": {
        "folder": "Montair",
        "prefix": "MONTAIR",
        "json": "montair_molecules.json",
        "scan_hex": 0x14B8A6,
        "core_hex": 0xF3D7D3,
        "surface_rough": 0.66,
        "coat_weight": 0.06,
        "noise_scale": 36.0,
        "bump_strength": 0.13,
        "hero_symbol": "S",
        "hero_elem_name": "Sulfur",
        "hero_z": 16,
        "hero_color": 0xEAB308,
        "hero_mol_index": 0,
        "hud_title": "MONTAIR-LC — BILAYER TABLET (10 mg + 5 mg)",
        "hud_sub": "Montelukast Sodium (10 mg eq.) + Levocetirizine HCl (5 mg) | Pink-Peach & White Layers",
        "cut_sub": "Illustrative Bilayer Cutaway (Iron-Oxide Pink Top + White Off-White Base)",
        "mol_sub": "Verified PubChem 3D Conformers: Montelukast (CID 5281040) & Levocetirizine (CID 1549000)",
        "atom_label": "ATOM ZOOM: SULFUR (S · Z=16)",
        "atom_sub": "Thioether Linker Atom inside Montelukast | Verified 3D conformer geometry",
        "quantum_label": "CONCEPTUAL ATOMIC MODEL · SULFUR (Z=16)",
        "quantum_sub": "Educational 16p+ 16n Nucleus & 3s/3p Electron Probability Cloud",
    },
    "zincovit": {
        "folder": "Zincovit",
        "prefix": "ZINCOVIT",
        "json": "zincovit_molecules.json",
        "scan_hex": 0x10B981,
        "core_hex": 0x5C3A21,
        "surface_rough": 0.16,
        "coat_weight": 0.85,
        "noise_scale": 48.0,
        "bump_strength": 0.06,
        "hero_symbol": "O",
        "hero_elem_name": "Oxygen",
        "hero_z": 8,
        "hero_color": 0xE11D48,
        "hero_mol_index": 0,
        "hud_title": "ZINCOVIT — MULTIVITAMIN + GRAPE SEED EXTRACT",
        "hud_sub": "12 Vitamins + 7 Minerals + GSE 50 mg | Dark Green Sugar/Film-Coated Tablet",
        "cut_sub": "Illustrative Dark-Green Glazed Coat & Brownish Nutrient Matrix",
        "mol_sub": "Verified 3D Vitamins: C (CID 54670067), B3 (CID 936), B2 (CID 493570) + GSE/Minerals",
        "atom_label": "ATOM ZOOM: OXYGEN (O · Z=8)",
        "atom_sub": "Hydroxyl/Lactone Oxygen in Ascorbic Acid (Vitamin C) | Verified 3D Conformer",
        "quantum_label": "CONCEPTUAL ATOMIC MODEL · OXYGEN (Z=8)",
        "quantum_sub": "Educational 8p+ 8n Nucleus & 2s/2p Electron Probability Cloud (Probabilistic)",
    },
}


# ── Complete CPK Elements (H, C, N, O, F, P, S, Cl, Co) ───────────────────────
def make_cpk_materials_all(prefix):
    specs = {
        "C":  (0x334155, 0.24, 0.25, 0.04),
        "H":  (0xF8FAFC, 0.22, 0.08, 0.08),
        "O":  (0xE11D48, 0.18, 0.18, 0.15),
        "N":  (0x2563EB, 0.18, 0.20, 0.18),
        "Cl": (0x16A34A, 0.18, 0.22, 0.22),
        "S":  (0xEAB308, 0.18, 0.24, 0.20),
        "P":  (0xF97316, 0.18, 0.22, 0.22),
        "Co": (0xF472B6, 0.16, 0.55, 0.38),
        "F":  (0x22C55E, 0.18, 0.20, 0.18),
    }
    mats = {}
    for sym, (hx, rough, met, em) in specs.items():
        mats[sym] = acr.make_emissive_mat(
            f"{prefix}_CPK_{sym}_Mat", hx, roughness=rough, metallic=met, emit_strength=em
        )
    bond_mat = acr.make_emissive_mat(f"{prefix}_Bond_Mat", 0x94A3B8, roughness=0.22, metallic=0.68, emit_strength=0.05)
    ring_mat = acr.make_emissive_mat(f"{prefix}_SelRing_Mat", 0x38BDF8, roughness=0.12, metallic=0.35, emit_strength=2.8)
    return mats, bond_mat, ring_mat


def create_shared_geo(prefix):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1.0, location=(0, 0, 0))
    sp = bpy.context.active_object
    for p in sp.data.polygons:
        p.use_smooth = True
    sphere_mesh = sp.data
    sphere_mesh.name = f"{prefix}_AtomSphere_Mesh"
    bpy.data.objects.remove(sp, do_unlink=True)

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.0, depth=1.0, location=(0, 0, 0))
    cy = bpy.context.active_object
    for p in cy.data.polygons:
        p.use_smooth = True
    cyl_mesh = cy.data
    cyl_mesh.name = f"{prefix}_BondCyl_Mesh"
    bpy.data.objects.remove(cy, do_unlink=True)

    bpy.ops.mesh.primitive_torus_add(major_segments=30, minor_segments=8, major_radius=0.58, minor_radius=0.024, location=(0, 0, 0))
    tr = bpy.context.active_object
    for p in tr.data.polygons:
        p.use_smooth = True
    ring_mesh = tr.data
    ring_mesh.name = f"{prefix}_AtomRing_Mesh"
    bpy.data.objects.remove(tr, do_unlink=True)
    return sphere_mesh, cyl_mesh, ring_mesh


def build_molecule_assembly_all(mol_data, parent_root, col, prefix, mol_scale=0.52, loc_offset=(0, 0, 0), hero_sym="O"):
    cpk_mats, bond_mat, ring_mat = make_cpk_materials_all(prefix)
    base_sphere_mesh, cyl_mesh, ring_mesh = create_shared_geo(prefix)
    cyl_mesh.materials.append(bond_mat)
    ring_mesh.materials.append(ring_mat)

    # Create one instanced sphere mesh per chemical element so GLTF & Blender bind true CPK colors!
    sphere_meshes_by_sym = {}
    for sym, mat in cpk_mats.items():
        sm = base_sphere_mesh.copy()
        sm.name = f"{prefix}_AtomSphere_{sym}_Mesh"
        sm.materials.clear()
        sm.materials.append(mat)
        sphere_meshes_by_sym[sym] = sm
    bpy.data.meshes.remove(base_sphere_mesh)

    mol_group = ca.create_empty(f"{prefix}_Group", col, loc_offset)
    mol_group.parent = parent_root

    atoms = mol_data["atoms"]
    bonds = mol_data["bonds"]

    aid_pos = {}
    atom_entries = []
    # Highlight up to 8 heteroatoms cleanly, prioritizing hero_sym
    het_cands = [a for a in atoms if a["symbol"] == hero_sym]
    if len(het_cands) < 4:
        het_cands += [a for a in atoms if a["symbol"] not in ("C", "H", hero_sym)]
    highlight_aids = {a["aid"] for a in het_cands[:8]}

    # Slightly trim bond cylinder radius for very dense molecules (>90 atoms)
    dense = len(atoms) > 90
    cyl_r_single = 0.045 if dense else 0.062
    cyl_r_double = 0.032 if dense else 0.042
    radius_mult = 0.78 if dense else 1.0

    for a in atoms:
        sym = a["symbol"]
        pos = Vector((a["x"] * mol_scale, a["y"] * mol_scale, a["z"] * mol_scale))
        aid_pos[a["aid"]] = pos
        rs = max(0.08, a["radius"] * mol_scale * 1.68 * radius_mult)

        ao = bpy.data.objects.new(f"{prefix}_Atom_{sym}_{a['aid']}", sphere_meshes_by_sym[sym])
        ao.location = pos
        ao.scale = (rs, rs, rs)
        ao.parent = mol_group
        ctm.link_to_collection(ao, col)

        ring_obj = None
        if a["aid"] in highlight_aids:
            ro = bpy.data.objects.new(f"{prefix}_Ring_{sym}_{a['aid']}", ring_mesh)
            ro.location = pos
            ro.scale = (rs * 2.1, rs * 2.1, rs * 2.1)
            ro.parent = mol_group
            ctm.link_to_collection(ro, col)
            ring_obj = ro

        atom_entries.append({
            "aid": a["aid"],
            "symbol": sym,
            "pos": pos,
            "radius": rs,
            "obj": ao,
            "ring": ring_obj,
        })

    bond_entries = []
    up = Vector((0, 0, 1))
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
        quat = up.rotation_difference(vec.normalized())
        rot_eul = quat.to_euler()
        order = int(b.get("order", 1))

        if order >= 2 and length > 0.15:
            perp = vec.cross(Vector((0, 0, 1)))
            if perp.length < 1e-3:
                perp = vec.cross(Vector((1, 0, 0)))
            perp = perp.normalized() * (0.045 * mol_scale * radius_mult)
            offsets = (-perp, perp)
            cyl_r = cyl_r_double * mol_scale
        else:
            offsets = (Vector((0, 0, 0)),)
            cyl_r = cyl_r_single * mol_scale

        for sub_i, off in enumerate(offsets):
            bo = bpy.data.objects.new(f"{prefix}_Bond_{bi}_{sub_i}", cyl_mesh)
            bo.location = mid + off
            bo.rotation_euler = rot_eul
            bo.scale = (cyl_r, cyl_r, length)
            bo.parent = mol_group
            ctm.link_to_collection(bo, col)
            bond_entries.append({
                "idx": bi,
                "obj": bo,
                "loc": mid + off,
                "rot": rot_eul,
                "target_scale": (cyl_r, cyl_r, length),
            })

    return mol_group, atom_entries, bond_entries


def auto_mol_scale(mol_data, target_half_span=2.15):
    max_r = max(
        max(abs(a["x"]), abs(a["y"]), abs(a["z"])) for a in mol_data["atoms"]
    )
    return min(0.62, target_half_span / max(max_r, 1.0))


def backup_existing_files(folder):
    bak_dir = os.path.join(ROOT_DIR, "Animations", folder, "Backups")
    os.makedirs(bak_dir, exist_ok=True)
    for sub in ("Blender", "GLB"):
        d = os.path.join(ROOT_DIR, "Animations", folder, sub)
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.endswith(("_Journey.blend", "_Journey.glb", "_Molecule.blend", "_Molecule.glb")):
                    src = os.path.join(d, fn)
                    dst = os.path.join(bak_dir, fn)
                    if not os.path.exists(dst):
                        shutil.copy2(src, dst)


# ── Tablet Surface Shader & Bilayer Cutaway Helper ───────────────────────────
def make_medicine_coat_mat(name, hex_col, rough=0.45, coat=0.5, noise_scale=42.0, bump_str=0.09):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*ctm.hex_to_linear_rgb(hex_col), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08 if coat > 0.4 else 0.45

    texcoord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.008

    nt.links.new(texcoord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_bilayer_faces(obj, top_slot=0, bot_slot=1, core_slot=None):
    mesh = obj.data
    for poly in mesh.polygons:
        if core_slot is not None and abs(poly.center.x) < 0.035 and abs(poly.normal.x) > 0.85:
            poly.material_index = core_slot
        else:
            poly.material_index = top_slot if poly.center.z >= 0.0 else bot_slot


def build_symmetric_split_tablet_for_spec(spec, col, coat_mat, coat_mat2, core_mat, prefix):
    """Symmetric Left (-X) and Right (+X) cutaway halves preserving bilayer & single-coat finishes."""
    halves = []
    for side_tag, sx in (("LeftHalf", -1.0), ("RightHalf", 1.0)):
        mesh = ctm.build_tablet_mesh(f"{prefix}_{side_tag}_Mesh", spec, 1.08)
        obj = bpy.data.objects.new(f"{prefix}_{side_tag}", mesh)
        ctm.link_to_collection(obj, col)

        bpy.ops.mesh.primitive_cube_add(size=8.0, location=(sx * 4.02, 0.0, 0.0))
        cutter = bpy.context.active_object
        ctm.link_to_collection(cutter, col)
        acr.apply_boolean(obj, cutter, 'DIFFERENCE')
        bpy.data.objects.remove(cutter, do_unlink=True)

        for p in obj.data.polygons:
            p.use_smooth = True

        obj.data.materials.clear()
        obj.data.materials.append(coat_mat)
        if spec.get("is_bilayer") and coat_mat2 is not None:
            obj.data.materials.append(coat_mat2)
            obj.data.materials.append(core_mat)
            assign_bilayer_faces(obj, top_slot=0, bot_slot=1, core_slot=2)
        else:
            obj.data.materials.append(core_mat)
            for p in obj.data.polygons:
                p.material_index = 1 if (abs(p.center.x) < 0.035 and abs(p.normal.x) > 0.85) else 0
        halves.append(obj)
    return halves[0], halves[1]


def build_conceptual_quantum_atom_for_element(col, center_loc, prefix, hero_elem):
    """Conceptual educational nucleus + s/p/d probability clouds (NO Bohr fixed-orbit rings!)."""
    q_root = ca.create_empty(f"{prefix}_QUANTUM_ROOT", col, center_loc)
    nuc_grp = ca.create_empty(f"{prefix}_Nucleus_Group", col, (0, 0, 0))
    nuc_grp.parent = q_root
    cloud_grp = ca.create_empty(f"{prefix}_ProbCloud_Group", col, (0, 0, 0))
    cloud_grp.parent = q_root

    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.085)
    sp = bpy.context.active_object
    for p in sp.data.polygons:
        p.use_smooth = True
    nuc_mesh = sp.data
    bpy.data.objects.remove(sp, do_unlink=True)

    p_mat = acr.make_emissive_mat(f"{prefix}_Proton_Mat", hero_elem["color"], roughness=0.22, metallic=0.18, emit_strength=1.35)
    n_mat = acr.make_emissive_mat(f"{prefix}_Neutron_Mat", 0x94A3B8, roughness=0.32, metallic=0.35, emit_strength=0.18)

    # Packed educational nucleon cluster scaled cleanly for readability (max ~24 visual spheres)
    n_nucleons = min(24, max(12, hero_elem["z"]))
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(n_nucleons):
        r = 0.055 if i < 4 else 0.145 * ((i - 3) / float(n_nucleons)) ** 0.42
        y = 1.0 - (i / float(n_nucleons - 1)) * 2.0
        rad = math.sqrt(max(0.0, 1.0 - y * y))
        theta = golden_angle * i
        pos = (math.cos(theta) * rad * r, math.sin(theta) * rad * r, y * r)
        no = bpy.data.objects.new(f"{prefix}_Nucleon_{i}", nuc_mesh)
        no.location = pos
        no.data.materials.append(p_mat if i % 2 == 0 else n_mat)
        no.parent = nuc_grp
        ctm.link_to_collection(no, col)

    # Conceptual S/P/D probability clouds (nested translucent volumetric shells)
    s_mat = acr.make_emissive_mat(f"{prefix}_CloudS_Mat", 0x38BDF8, roughness=0.25, metallic=0.0, alpha=0.16, emit_strength=0.65)
    p_cloud_mat = acr.make_emissive_mat(f"{prefix}_CloudP_Mat", hero_elem["color"], roughness=0.28, metallic=0.0, alpha=0.13, emit_strength=0.55)

    for layer_idx, (rad_s, al_mat, sc_xyz) in enumerate([
        (0.45, s_mat, (1.0, 1.0, 1.0)),
        (0.76, p_cloud_mat, (1.28, 0.85, 0.85)),
        (1.05, s_mat, (0.90, 1.25, 0.90)),
    ]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=rad_s)
        co = bpy.context.active_object
        for p in co.data.polygons:
            p.use_smooth = True
        co.name = f"{prefix}_OrbitalCloud_{layer_idx}"
        co.scale = sc_xyz
        co.data.materials.append(al_mat)
        co.parent = cloud_grp
        ctm.link_to_collection(co, col)

    # 3 orthogonally tilted p-orbital lobes (conceptual density maxima)
    for lobe_idx, (pos_l, rot_l) in enumerate([
        ((0.46, 0, 0), (0, 90, 0)),
        ((-0.46, 0, 0), (0, 90, 0)),
        ((0, 0, 0.46), (0, 0, 0)),
        ((0, 0, -0.46), (0, 0, 0)),
    ]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.28)
        lo = bpy.context.active_object
        for p in lo.data.polygons:
            p.use_smooth = True
        lo.name = f"{prefix}_Lobe_{lobe_idx}"
        lo.location = pos_l
        lo.rotation_euler = tuple(math.radians(a) for a in rot_l)
        lo.scale = (0.78, 0.78, 1.45)
        lo.data.materials.append(p_cloud_mat)
        lo.parent = cloud_grp
        ctm.link_to_collection(lo, col)

    return q_root, nuc_grp, cloud_grp


# ── Separate 300-Frame Ingredient Molecule Builder ───────────────────────────
def build_ingredient_molecule_anim_all(mol_data, folder, med_label, med_key, hero_sym):
    prefix = mol_data["id"].upper()
    blend_name = mol_data["blendFilename"]
    glb_name = f"{mol_data['id']}.glb" if not blend_name.endswith(".blend") else blend_name.replace(".blend", ".glb")

    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)
    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-3.2)
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = 300
    sc.frame_current = 1
    cam.data.dof.aperture_fstop = 4.2

    acr.animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(f"{prefix}_MOLECULE")
    root = ca.create_empty(f"{prefix}_MOL_ROOT", col, (0.0, 0.0, 0.0))

    m_scale = auto_mol_scale(mol_data, target_half_span=2.15)
    mol_group, atoms, bonds = build_molecule_assembly_all(
        mol_data, root, col, prefix, mol_scale=m_scale, hero_sym=hero_sym
    )

    elem_str = " · ".join(f"{e['symbol']}{e['count']}" for e in mol_data["elements"])
    lbl_hud = acr.create_scientific_label(
        f"{prefix}_LABEL_HUD",
        f"{mol_data['name'].upper()} — {mol_data['formula']}",
        f"{med_label} · MW {mol_data['molecularWeight']} · {elem_str}",
        col, 0xF8FAFC, sub_hex=0x38BDF8, align='CENTER',
    )
    ctm.link_to_collection(lbl_hud, col)

    ca.key_transform(root, 1,   loc=(0, 0, -0.15), rot_deg=(18, 0, -20), scale=0.85)
    ca.key_transform(root, 45,  loc=(0, 0, 0.0),   rot_deg=(24, 0, 45),  scale=1.0)
    ca.key_transform(root, 150, loc=(0, 0, 0.0),   rot_deg=(18, 0, 210), scale=1.0)
    ca.key_transform(root, 240, loc=(0, 0, 0.0),   rot_deg=(26, 0, 340), scale=1.0)
    ca.key_transform(root, 300, loc=(0, 0, 0.0),   rot_deg=(24, 0, 405), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    n_atoms = max(1, len(atoms))
    for idx, ae in enumerate(atoms):
        f0 = 4 + int((idx / n_atoms) * 26)
        rs = ae["radius"]
        ca.key_transform(ae["obj"], 1,       loc=ae["pos"], scale=0.0001)
        ca.key_transform(ae["obj"], f0,      loc=ae["pos"], scale=0.0001)
        ca.key_transform(ae["obj"], f0 + 14, loc=ae["pos"], scale=(rs, rs, rs))
        ca.key_transform(ae["obj"], 300,     loc=ae["pos"], scale=(rs, rs, rs))
        ca.apply_auto_bezier_interpolation(ae["obj"].animation_data)

        if ae["ring"]:
            rs_ring = rs * 2.2
            ca.key_transform(ae["ring"], 1,   loc=ae["pos"], scale=0.0001)
            ca.key_transform(ae["ring"], 114, loc=ae["pos"], scale=0.0001)
            ca.key_transform(ae["ring"], 134, loc=ae["pos"], scale=(rs_ring, rs_ring, rs_ring))
            ca.key_transform(ae["ring"], 180, loc=ae["pos"], rot_deg=(35, 25, 90), scale=(rs_ring * 1.15, rs_ring * 1.15, rs_ring * 1.15))
            ca.key_transform(ae["ring"], 212, loc=ae["pos"], rot_deg=(65, 45, 180), scale=0.0001)
            ca.key_transform(ae["ring"], 300, loc=ae["pos"], scale=0.0001)
            ca.apply_auto_bezier_interpolation(ae["ring"].animation_data)

    n_bonds = max(1, len(bonds))
    for be in bonds:
        f_start = 32 + int((be["idx"] / n_bonds) * 58)
        f_end = f_start + 16
        rx, ry, rz = be["target_scale"]
        ca.key_transform(be["obj"], 1,       loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, 0.0001))
        ca.key_transform(be["obj"], f_start, loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, 0.0001))
        ca.key_transform(be["obj"], f_end,   loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, rz))
        ca.key_transform(be["obj"], 300,     loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, rz))
        ca.apply_auto_bezier_interpolation(be["obj"].animation_data)

    for fr, sc_v in ((1, 0.0001), (20, 1.0), (288, 1.0), (300, 1.0)):
        ca.key_transform(lbl_hud, fr, loc=(0.0, 0.0, 2.55), scale=sc_v)
    ca.apply_auto_bezier_interpolation(lbl_hud.animation_data)

    ca.key_transform(cam, 1,   loc=(-1.2, -9.2, 1.6))
    ca.key_transform(cam, 95,  loc=(1.1,  -8.4, 1.4))
    ca.key_transform(cam, 165, loc=(-0.6, -5.8, 0.9))
    ca.key_transform(cam, 240, loc=(0.6,  -8.8, 1.5))
    ca.key_transform(cam, 300, loc=(-0.3, -8.6, 1.45))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Atoms Constellation"),
        (38,  "2. Progressive Chemical Bonds"),
        (120, "3. Heteroatom & Macro Inspection"),
        (215, "4. Complete 3D Molecule"),
    ])

    cga.save_and_export(col, os.path.join(blend_dir, blend_name), os.path.join(glb_dir, glb_name))


# ── Complete 600-Frame Holistic Tablet-to-Atoms Journey Builder ──────────────
def build_medicine_journey(med_key, cfg):
    spec = ctm.MEDICINES[med_key]
    folder = cfg["folder"]
    pfx = cfg["prefix"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(folder)

    json_path = os.path.join(ROOT_DIR, "Animations", folder, "Data", cfg["json"])
    data = json.load(open(json_path, encoding="utf-8"))
    ings = data["activeIngredients"]

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.50)
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = 600
    sc.frame_current = 1
    cam.data.lens = 50.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = cam_target
    cam.data.dof.aperture_fstop = 4.5

    # Lighting + spotlight target
    acr.animate_stage_lighting(bg, spot, rim, fill)
    trk_spot = next((c for c in spot.constraints if c.type == 'TRACK_TO'), None)
    if trk_spot:
        trk_spot.target = cam_target

    col = ctm.get_or_create_collection(f"{pfx}_JOURNEY")
    root = ca.create_empty(f"{pfx}_JOURNEY_ROOT", col, (0, 0, 0))

    # Materials preserving authentic medicine tablet color & finish
    coat_mat = make_medicine_coat_mat(
        f"{pfx}_Coat_Mat", spec["tablet_hex"],
        rough=cfg["surface_rough"], coat=cfg["coat_weight"],
        noise_scale=cfg["noise_scale"], bump_str=cfg["bump_strength"],
    )
    coat_mat2 = None
    if spec.get("is_bilayer"):
        coat_mat2 = make_medicine_coat_mat(
            f"{pfx}_CoatLayer2_Mat", spec["tablet_hex2"],
            rough=cfg["surface_rough"], coat=cfg["coat_weight"],
            noise_scale=cfg["noise_scale"], bump_str=cfg["bump_strength"],
        )
    core_mat = acr.make_granular_matrix_mat(f"{pfx}_GranularCore_Mat", cfg["core_hex"])
    xray_mat = acr.make_xray_hologram_mat(f"{pfx}_XRay_Mat", cfg["scan_hex"], 0.24)
    beam_mat = acr.make_emissive_mat(f"{pfx}_ScanBeam_Mat", cfg["scan_hex"], roughness=0.05, alpha=0.88, emit_strength=6.5)

    # Stage 1–2: Hero Tablet
    hero_tab = bpy.data.objects.new(f"{pfx}_TABLET", ctm.build_tablet_mesh(f"{pfx}_TAB_Mesh", spec, 1.08))
    hero_tab.data.materials.append(coat_mat)
    if coat_mat2 is not None:
        hero_tab.data.materials.append(coat_mat2)
        assign_bilayer_faces(hero_tab, top_slot=0, bot_slot=1, core_slot=None)
    hero_tab.parent = root
    ctm.link_to_collection(hero_tab, col)

    # Stage 3: Scan Ring & X-Ray Envelope
    scan_ring = acr.build_stadium_scan_ring(f"{pfx}_ScanBeam", spec, 1.15, col, beam_mat)
    scan_ring.parent = root

    xray_tab = bpy.data.objects.new(f"{pfx}_XRAY_SHELL", ctm.build_tablet_mesh(f"{pfx}_XRAY_Mesh", spec, 1.11))
    xray_tab.data.materials.append(xray_mat)
    xray_tab.parent = root
    ctm.link_to_collection(xray_tab, col)

    # Stage 4: Symmetric Split Cutaway
    left_half, right_half = build_symmetric_split_tablet_for_spec(spec, col, coat_mat, coat_mat2, core_mat, pfx)
    left_half.parent = root
    right_half.parent = root

    # Stage 5: Deep-Field Volumetric Microscopic Environment (240–315)
    micro_root = ca.create_empty(f"{pfx}_MICRO_ROOT", col, (0, 0, 0))
    micro_root.parent = root

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.055)
    mote_sp = bpy.context.active_object
    for p in mote_sp.data.polygons:
        p.use_smooth = True
    mote_mesh = mote_sp.data
    bpy.data.objects.remove(mote_sp, do_unlink=True)

    m_api_mat = acr.make_emissive_mat(f"{pfx}_MicroAPI_Mat", spec["tablet_hex"], roughness=0.22, metallic=0.1, alpha=0.82, emit_strength=1.1)
    m_exc_mat = acr.make_emissive_mat(f"{pfx}_MicroExc_Mat", 0x38BDF8, roughness=0.30, alpha=0.55, emit_strength=0.45)

    rng = random.Random(hash(med_key) & 0xFFFF)
    micro_nodes = []
    for i in range(44):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(0.35, 3.8)
        z_v = rng.uniform(-1.35, 1.35)
        pos = (math.cos(ang) * rad, math.sin(ang) * rad, z_v)
        mo = bpy.data.objects.new(f"{pfx}_MicroNode_{i}", mote_mesh)
        mo.location = pos
        is_api = (i % 3 != 2)
        mo.data.materials.append(m_api_mat if is_api else m_exc_mat)
        mo.parent = micro_root
        ctm.link_to_collection(mo, col)
        micro_nodes.append((mo, pos, rng.uniform(0.55, 1.45)))

    # Stage 6–8: Multi-Molecule Verified Constellation
    mol_pivot = ca.create_empty(f"{pfx}_MOL_PIVOT", col, (0, 0, 0))
    mol_pivot.parent = root

    n_mols = len(ings)
    if n_mols == 1:
        offsets = [(0.0, 0.0, 0.0)]
        half_span = 1.65 if len(ings[0]["atoms"]) > 90 else 2.10
    elif n_mols == 2:
        offsets = [(-1.55, 0.0, 0.0), (1.55, 0.0, 0.0)]
        half_span = 1.38
    else:
        offsets = [(-1.85, 0.0, -0.15), (0.0, 0.45, 0.95), (1.85, 0.0, -0.15)]
        half_span = 1.15

    mol_entries = []
    hero_atom_obj = None
    for idx, ing in enumerate(ings):
        m_sc = auto_mol_scale(ing, target_half_span=half_span)
        grp, a_list, b_list = build_molecule_assembly_all(
            ing, mol_pivot, col, f"{pfx}_MOL_{ing['id'].upper()}",
            mol_scale=m_sc, loc_offset=offsets[idx], hero_sym=cfg["hero_symbol"],
        )
        mol_entries.append((ing, grp, a_list, b_list))
        if idx == cfg["hero_mol_index"]:
            cand = [a for a in a_list if a["symbol"] == cfg["hero_symbol"]]
            if not cand:
                cand = [a for a in a_list if a["symbol"] not in ("C", "H")] or a_list
            # Pick atom closest to molecule center or prominent Z so camera frames cleanly
            hero_atom_obj = cand[0]["obj"]

    # Place Conceptual Quantum Atom exactly where hero_atom_obj sits in MOL_PIVOT space
    # Keyframe MOL_PIVOT first so we can query exact world position at frame 420!
    ca.key_transform(mol_pivot, 1,   loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=0.0001)
    ca.key_transform(mol_pivot, 290, loc=(0, 0, 0), rot_deg=(12, 0, -25), scale=0.0001)
    ca.key_transform(mol_pivot, 322, loc=(0, 0, 0), rot_deg=(18, 0, 0), scale=1.0)
    ca.key_transform(mol_pivot, 395, loc=(0, 0, 0), rot_deg=(16, 0, 65), scale=1.0)
    ca.key_transform(mol_pivot, 420, loc=(0, 0, 0), rot_deg=(12, 0, 10), scale=1.0)
    ca.key_transform(mol_pivot, 495, loc=(0, 0, 0), rot_deg=(12, 0, 10), scale=1.0)
    ca.key_transform(mol_pivot, 520, loc=(0, 0, 0), rot_deg=(16, 0, -20), scale=0.0001)
    ca.key_transform(mol_pivot, 600, loc=(0, 0, 0), scale=0.0001)
    ca.apply_auto_bezier_interpolation(mol_pivot.animation_data)

    sc.frame_set(420)
    bpy.context.view_layer.update()
    hero_world_pos = hero_atom_obj.matrix_world.translation.copy()
    sc.frame_set(1)

    q_root, nuc_grp, cloud_grp = build_conceptual_quantum_atom_for_element(
        col, tuple(hero_world_pos), f"{pfx}_{cfg['hero_symbol']}",
        {"z": cfg["hero_z"], "color": cfg["hero_color"]},
    )
    q_root.parent = root

    # Floating Scientific HUDs
    hud_specs = [
        (1,   95,  cfg["hud_title"], cfg["hud_sub"], (0, 0, 1.95)),
        (132, 222, "ILLUSTRATIVE CROSS-SECTION CUTAWAY", cfg["cut_sub"], (0, 0, 1.95)),
        (298, 405, f"{spec['label'].upper()} — VERIFIED ACTIVE MOLECULES", cfg["mol_sub"], (0, 0, 2.25)),
        (415, 492, cfg["quantum_label"], cfg["quantum_sub"], (hero_world_pos.x, hero_world_pos.y, hero_world_pos.z + 1.45)),
    ]
    for h_i, (f_in, f_out, title, sub, hloc) in enumerate(hud_specs):
        lbl = acr.create_scientific_label(
            f"{pfx}_HUD_{h_i}", title, sub, col, 0xF8FAFC, sub_hex=cfg["scan_hex"], align='CENTER'
        )
        ctm.link_to_collection(lbl, col)
        ca.key_transform(lbl, 1,         loc=hloc, scale=0.0001)
        ca.key_transform(lbl, max(2, f_in - 6), loc=hloc, scale=0.0001)
        ca.key_transform(lbl, f_in + 10, loc=hloc, scale=1.0)
        ca.key_transform(lbl, f_out - 8, loc=hloc, scale=1.0)
        ca.key_transform(lbl, f_out + 6, loc=hloc, scale=0.0001)
        ca.key_transform(lbl, 600,       loc=hloc, scale=0.0001)
        ca.apply_auto_bezier_interpolation(lbl.animation_data)

    # ── KEYFRAME ANIMATIONS ACROSS 600 FRAMES ────────────────────────────────
    # Stage 1–2 (1–105) + Finale Return (555–600): Complete Tablet
    ca.key_transform(hero_tab, 1,   loc=(0, 0, -0.10), rot_deg=(24, 0, -15), scale=0.92)
    ca.key_transform(hero_tab, 55,  loc=(0, 0, 0.0),   rot_deg=(30, 0, 145), scale=1.0)
    ca.key_transform(hero_tab, 118, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(hero_tab, 128, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=0.0001)
    ca.key_transform(hero_tab, 548, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=0.0001)
    ca.key_transform(hero_tab, 560, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(hero_tab, 600, loc=(0, 0, 0.0),   rot_deg=(24, 0, 445), scale=1.0)
    ca.apply_auto_bezier_interpolation(hero_tab.animation_data)

    # Stage 3 (92–145): Scanning Beam + X-Ray Envelope
    ca.key_transform(scan_ring, 1,   loc=(0, 0, 1.35), scale=0.0001)
    ca.key_transform(scan_ring, 90,  loc=(0, 0, 1.25), scale=0.0001)
    ca.key_transform(scan_ring, 98,  loc=(0, 0, 0.90), scale=1.02)
    ca.key_transform(scan_ring, 125, loc=(0, 0, -0.90), scale=1.02)
    ca.key_transform(scan_ring, 138, loc=(0, 0, -1.25), scale=0.0001)
    ca.key_transform(scan_ring, 600, loc=(0, 0, -1.25), scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_ring.animation_data)

    ca.key_transform(xray_tab, 1,   scale=0.0001)
    ca.key_transform(xray_tab, 96,  scale=0.0001)
    ca.key_transform(xray_tab, 112, rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(xray_tab, 136, rot_deg=(24, 0, 385), scale=1.0)
    ca.key_transform(xray_tab, 148, rot_deg=(24, 0, 395), scale=0.0001)
    ca.key_transform(xray_tab, 600, scale=0.0001)
    ca.apply_auto_bezier_interpolation(xray_tab.animation_data)

    # Stage 4 (126–225) + Reassembly (512–560): Symmetric Split Cutaway
    for half_obj, sx in ((left_half, -1.0), (right_half, 1.0)):
        ca.key_transform(half_obj, 1,   loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=0.0001)
        ca.key_transform(half_obj, 122, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=0.0001)
        ca.key_transform(half_obj, 132, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
        ca.key_transform(half_obj, 165, loc=(sx * 0.72, 0, 0), rot_deg=(18, sx * 12, 345), scale=1.0)
        ca.key_transform(half_obj, 210, loc=(sx * 0.86, 0, 0), rot_deg=(22, sx * 16, 325), scale=1.0)
        ca.key_transform(half_obj, 235, loc=(sx * 2.20, 0, 0), rot_deg=(22, sx * 16, 325), scale=0.0001)
        ca.key_transform(half_obj, 512, loc=(sx * 1.40, 0, 0), rot_deg=(24, 0, 360), scale=0.0001)
        ca.key_transform(half_obj, 528, loc=(sx * 0.55, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
        ca.key_transform(half_obj, 550, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=1.0)
        ca.key_transform(half_obj, 560, loc=(0, 0, 0), rot_deg=(24, 0, 360), scale=0.0001)
        ca.key_transform(half_obj, 600, scale=0.0001)
        ca.apply_auto_bezier_interpolation(half_obj.animation_data)

    # Stage 5 (212–315): Microscopic Deep-Field Particles
    ca.key_transform(micro_root, 1,   scale=0.0001)
    ca.key_transform(micro_root, 212, rot_deg=(0, 0, 0), scale=0.0001)
    ca.key_transform(micro_root, 240, rot_deg=(8, 0, 35), scale=1.0)
    ca.key_transform(micro_root, 290, rot_deg=(12, 0, 95), scale=1.0)
    ca.key_transform(micro_root, 318, rot_deg=(15, 0, 125), scale=0.0001)
    ca.key_transform(micro_root, 600, scale=0.0001)
    ca.apply_auto_bezier_interpolation(micro_root.animation_data)

    # Stage 7–9 (405–505): Conceptual Quantum Atom
    ca.key_transform(q_root, 1,   scale=0.0001)
    ca.key_transform(q_root, 412, scale=0.0001)
    ca.key_transform(q_root, 434, rot_deg=(10, 0, 0), scale=0.52)
    ca.key_transform(q_root, 465, rot_deg=(18, 0, 95), scale=0.52)
    ca.key_transform(q_root, 492, rot_deg=(12, 0, 175), scale=0.52)
    ca.key_transform(q_root, 512, rot_deg=(12, 0, 210), scale=0.0001)
    ca.key_transform(q_root, 600, scale=0.0001)
    ca.apply_auto_bezier_interpolation(q_root.animation_data)

    # Camera Target Tracking + Seamless Camera Dive (1 -> 600)
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 290, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 355, loc=(offsets[cfg["hero_mol_index"]][0] * 0.4, 0.0, 0.05))
    ca.key_transform(cam_target, 420, loc=tuple(hero_world_pos))
    ca.key_transform(cam_target, 492, loc=tuple(hero_world_pos))
    ca.key_transform(cam_target, 530, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 600, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    q_cam = (hero_world_pos.x - 0.35, hero_world_pos.y - 2.35, hero_world_pos.z + 0.42)
    m_cam_close = (hero_world_pos.x - 0.15, hero_world_pos.y - 2.65, hero_world_pos.z + 0.35)
    ca.key_transform(cam, 1,   loc=(-0.6, -7.2, 1.35))
    ca.key_transform(cam, 55,  loc=(0.45, -3.6, 0.72))    # Extreme Macro Approach
    ca.key_transform(cam, 110, loc=(0.0,  -4.4, 0.95))    # Scan + X-Ray Sweep
    ca.key_transform(cam, 175, loc=(-0.85, -4.8, 1.05))   # Split Cutaway Orbit
    ca.key_transform(cam, 248, loc=(0.35, -3.2, 0.65))    # Microscopic Deep-Field Dive
    ca.key_transform(cam, 325, loc=(-0.3, -8.8, 1.45))    # Complete Verified Molecules
    ca.key_transform(cam, 405, loc=m_cam_close)           # Macro Dive Toward Hero Atom
    ca.key_transform(cam, 455, loc=q_cam)                 # Inside Conceptual Atom
    ca.key_transform(cam, 492, loc=(hero_world_pos.x + 0.45, hero_world_pos.y - 2.45, hero_world_pos.z + 0.48))
    ca.key_transform(cam, 535, loc=(0.25, -5.6, 1.05))    # Reassembly Reverse Pull-Back
    ca.key_transform(cam, 600, loc=(-0.5, -7.0, 1.30))    # Complete Tablet Finale
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Complete Tablet"),
        (52,  "2. Extreme Macro Approach"),
        (95,  "3. Surface Scan & X-Ray"),
        (132, "4. Split Cross-Section"),
        (220, "5. Microscopic World"),
        (305, "6. Verified Active Molecules"),
        (410, f"7. Hero Atom ({cfg['hero_symbol']}) & Quantum Cloud"),
        (515, "8. Return to Complete Tablet"),
    ])

    blend_path = os.path.join(blend_dir, f"{folder}_Journey.blend")
    glb_path = os.path.join(glb_dir, f"{folder}_Journey.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meds", nargs="+", default=["meftal", "melecobalamine", "montair", "zincovit"])
    args, _ = ap.parse_known_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

    for med_key in args.meds:
        cfg = MEDICINE_CONFIGS[med_key]
        folder = cfg["folder"]
        spec = ctm.MEDICINES[med_key]
        backup_existing_files(folder)

        json_path = os.path.join(ROOT_DIR, "Animations", folder, "Data", cfg["json"])
        data = json.load(open(json_path, encoding="utf-8"))

        print(f"\n=== Building Molecules & Journey for {spec['label']} ===")
        for ing in data["activeIngredients"]:
            build_ingredient_molecule_anim_all(
                ing, folder, spec["label"], med_key, cfg["hero_symbol"]
            )
        build_medicine_journey(med_key, cfg)
        print(f"=== Completed {spec['label']} ===")


if __name__ == "__main__":
    main()
