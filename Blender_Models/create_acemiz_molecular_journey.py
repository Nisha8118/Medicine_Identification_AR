r"""
Blender 5.2 LTS — Phase 1 Acemiz Atomic & Molecular 3D Visualizations
Builds 3 scientific animations using verified PubChem 3D conformer geometry:
  1. Acemiz_Journey.blend / .glb       (450 frames = 15.0s @ 30 FPS:
       Tablet -> Cross-Section -> Microscopic -> Verified Molecules -> Atoms)
  2. Aceclofenac_Molecule.blend / .glb (300 frames = 10.0s @ 30 FPS · CID 71771)
  3. Paracetamol_Molecule.blend / .glb (300 frames = 10.0s @ 30 FPS · CID 1983)

Reads verified molecular data from Animations/Acemiz/Data/acemiz_molecules.json.
"""

import json
import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR   = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr


MOLECULES_JSON = os.path.join(ROOT_DIR, "Animations", "Acemiz", "Data", "acemiz_molecules.json")


def load_verified_acemiz_molecules():
    with open(MOLECULES_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def make_cpk_materials(prefix):
    """Create glossy ceramic/metallic scientific CPK element shaders + bond shader."""
    specs = {
        "C":  (0x334155, 0.24, 0.25, 0.04),
        "H":  (0xF8FAFC, 0.22, 0.08, 0.08),
        "O":  (0xE11D48, 0.18, 0.18, 0.15),
        "N":  (0x2563EB, 0.18, 0.20, 0.18),
        "Cl": (0x16A34A, 0.18, 0.22, 0.22),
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
    """Smooth high-curvature shared sphere + bond geometry (instanced for compact GLBs & Intel iGPU)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(0, 0, 0))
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

    bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=8, major_radius=0.58, minor_radius=0.024, location=(0, 0, 0))
    tr = bpy.context.active_object
    for p in tr.data.polygons:
        p.use_smooth = True
    ring_mesh = tr.data
    ring_mesh.name = f"{prefix}_AtomRing_Mesh"
    bpy.data.objects.remove(tr, do_unlink=True)

    return sphere_mesh, cyl_mesh, ring_mesh


def build_molecule_assembly(mol_data, parent_root, col, prefix, mol_scale=0.52, loc_offset=(0, 0, 0)):
    """
    Constructs genuine 3D atoms + single/double bond cylinders from PubChem conformer coordinates.
    Returns list of atom_entries and bond_entries for precise keyframe animation.
    """
    mol_group = ca.create_empty(f"{prefix}_MOL_GROUP", col, loc_offset)
    mol_group.parent = parent_root

    mats, bond_mat, ring_mat = make_cpk_materials(prefix)
    sphere_mesh, cyl_mesh, ring_mesh = create_shared_geo(prefix)

    # Share 1 lightweight mesh datablock per element + 1 for bonds + 1 for rings (fast Intel iGPU & compact GLB!)
    sphere_by_elem = {}
    for sym, mat in mats.items():
        sm = sphere_mesh.copy()
        sm.name = f"{prefix}_AtomMesh_{sym}"
        sm.materials.append(mat)
        sphere_by_elem[sym] = sm
    bpy.data.meshes.remove(sphere_mesh)

    cyl_mesh.materials.append(bond_mat)
    ring_mesh.materials.append(ring_mat)

    atom_entries = []
    coords = []
    for a in mol_data["atoms"]:
        pos = Vector((a["x"], a["y"], a["z"])) * mol_scale
        coords.append(pos)
        sym = a["symbol"]
        r_scaled = a["radius"] * mol_scale * 0.92
        a_obj = bpy.data.objects.new(f"{prefix}_ATOM_{a['idx']:02d}_{sym}_{a['atomicNumber']}", sphere_by_elem.get(sym, sphere_by_elem["C"]))
        a_obj.location = pos
        a_obj.scale = (r_scaled, r_scaled, r_scaled)
        a_obj.parent = mol_group
        ctm.link_to_collection(a_obj, col)

        # Highlight ring around heteroatoms (Cl, O, N) for Scene 5 exploration
        h_ring = None
        if sym in ("Cl", "O", "N"):
            h_ring = bpy.data.objects.new(f"{prefix}_RING_{a['idx']:02d}_{sym}", ring_mesh)
            h_ring.location = pos
            h_ring.scale = (r_scaled * 2.1, r_scaled * 2.1, r_scaled * 2.1)
            h_ring.parent = mol_group
            ctm.link_to_collection(h_ring, col)

        atom_entries.append({
            "obj": a_obj, "ring": h_ring, "meta": a,
            "pos": pos, "radius": r_scaled,
        })

    bond_entries = []
    z_axis = Vector((0.0, 0.0, 1.0))
    for b in mol_data["bonds"]:
        p1 = coords[b["a"]]
        p2 = coords[b["b"]]
        diff = p2 - p1
        dist = diff.length
        if dist < 1e-4:
            continue
        mid = (p1 + p2) * 0.5
        direction = diff.normalized()
        quat = direction.to_track_quat('Z', 'Y')
        rot_eul = quat.to_euler()

        # Double bonds render as two parallel cylinders cleanly offset perpendicular to bond
        perp = direction.cross(Vector((0.0, 0.0, 1.0)))
        if perp.length < 1e-3:
            perp = direction.cross(Vector((0.0, 1.0, 0.0)))
        perp.normalize()

        order = b["order"]
        offsets = [Vector((0, 0, 0))] if order == 1 else [-perp * (0.048 * mol_scale), perp * (0.048 * mol_scale)]
        b_radius = (0.068 if order == 1 else 0.046) * mol_scale

        for sub_idx, off in enumerate(offsets):
            b_obj = bpy.data.objects.new(f"{prefix}_BOND_{b['idx']:02d}_o{order}_{sub_idx}", cyl_mesh)
            b_obj.location = mid + off
            b_obj.rotation_euler = rot_eul
            b_scale = (b_radius, b_radius, dist)
            b_obj.scale = b_scale
            b_obj.parent = mol_group
            ctm.link_to_collection(b_obj, col)
            bond_entries.append({
                "obj": b_obj, "idx": b["idx"], "loc": mid + off,
                "rot": rot_eul, "target_scale": b_scale,
            })

    return mol_group, atom_entries, bond_entries


# ══════════════════════════════════════════════════════════════════════════════
#  SEPARATE INGREDIENT MOLECULAR ANIMATION (Section 3 & Section 5)
# ══════════════════════════════════════════════════════════════════════════════
def build_ingredient_molecule_anim(mol_data, blend_name, glb_name, label_prefix):
    spec = ctm.MEDICINES["acemiz"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-3.2)
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = 300
    sc.frame_current = 1
    cam.data.dof.aperture_fstop = 4.2

    acr.animate_stage_lighting(bg, spot, rim, fill)
    col = ctm.get_or_create_collection(f"{label_prefix}_MOLECULE")

    root = ca.create_empty(f"{label_prefix}_MOL_ROOT", col, (0.0, 0.0, 0.0))
    mol_group, atoms, bonds = build_molecule_assembly(mol_data, root, col, label_prefix, mol_scale=0.58)

    # Clean floating scientific HUD (stays upright & stationary relative to camera)
    elem_str = " · ".join(f"{e['symbol']}{e['count']}" for e in mol_data["elements"])
    lbl_hud = acr.create_scientific_label(
        f"{label_prefix}_LABEL_HUD",
        f"{mol_data['name'].upper()} — {mol_data['formula']}",
        f"CID {mol_data['cid']} · MW {mol_data['molecularWeight']} · Verified PubChem 3D Conformer ({elem_str})",
        col, 0xF8FAFC, sub_hex=0x38BDF8, align='CENTER',
    )
    ctm.link_to_collection(lbl_hud, col)

    # 300-frame Molecular Journey:
    # 1. Whole Molecule spin
    ca.key_transform(root, 1,   loc=(0, 0, -0.15), rot_deg=(18, 0, -20), scale=0.85)
    ca.key_transform(root, 45,  loc=(0, 0, 0.0),   rot_deg=(24, 0, 45),  scale=1.0)
    ca.key_transform(root, 150, loc=(0, 0, 0.0),   rot_deg=(18, 0, 210), scale=1.0)
    ca.key_transform(root, 240, loc=(0, 0, 0.0),   rot_deg=(26, 0, 340), scale=1.0)
    ca.key_transform(root, 300, loc=(0, 0, 0.0),   rot_deg=(24, 0, 405), scale=1.0)
    ca.apply_auto_bezier_interpolation(root.animation_data)

    # 2. Atoms appear smoothly (f=1..38) + subtle heteroatom rings pulse (f=120..205)
    for idx, ae in enumerate(atoms):
        f0 = 6 + (idx % 12) * 2
        rs = ae["radius"]
        ca.key_transform(ae["obj"], 1,       loc=ae["pos"], scale=0.0001)
        ca.key_transform(ae["obj"], f0,      loc=ae["pos"], scale=0.0001)
        ca.key_transform(ae["obj"], f0 + 16, loc=ae["pos"], scale=(rs, rs, rs))
        ca.key_transform(ae["obj"], 300,     loc=ae["pos"], scale=(rs, rs, rs))
        ca.apply_auto_bezier_interpolation(ae["obj"].animation_data)

        if ae["ring"]:
            rs_ring = rs * 2.15
            ca.key_transform(ae["ring"], 1,   loc=ae["pos"], scale=0.0001)
            ca.key_transform(ae["ring"], 114, loc=ae["pos"], scale=0.0001)
            ca.key_transform(ae["ring"], 134, loc=ae["pos"], scale=(rs_ring, rs_ring, rs_ring))
            ca.key_transform(ae["ring"], 180, loc=ae["pos"], rot_deg=(35, 25, 90), scale=(rs_ring * 1.15, rs_ring * 1.15, rs_ring * 1.15))
            ca.key_transform(ae["ring"], 212, loc=ae["pos"], rot_deg=(65, 45, 180), scale=0.0001)
            ca.key_transform(ae["ring"], 300, loc=ae["pos"], scale=0.0001)
            ca.apply_auto_bezier_interpolation(ae["ring"].animation_data)

    # 3. Chemical bonds grow progressively along bond axes (f=38..115)
    n_bonds = max(1, len(bonds))
    for be in bonds:
        f_start = 34 + int((be["idx"] / n_bonds) * 58)
        f_end   = f_start + 18
        rx, ry, rz = be["target_scale"]
        ca.key_transform(be["obj"], 1,       loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, 0.0001))
        ca.key_transform(be["obj"], f_start, loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, 0.0001))
        ca.key_transform(be["obj"], f_end,   loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, rz))
        ca.key_transform(be["obj"], 300,     loc=be["loc"], rot_deg=tuple(math.degrees(v) for v in be["rot"]), scale=(rx, ry, rz))
        ca.apply_auto_bezier_interpolation(be["obj"].animation_data)

    # HUD Title
    for fr, sc_v in ((1, 0.0001), (20, 1.0), (288, 1.0), (300, 1.0)):
        ca.key_transform(lbl_hud, fr, loc=(0.0, 0.0, 2.55), scale=sc_v)
    ca.apply_auto_bezier_interpolation(lbl_hud.animation_data)

    # Smooth Camera Travel -> Heteroatom Macro -> Complete Molecule Zoom-Out
    ca.key_transform(cam, 1,   loc=(-1.2, -9.2, 1.6))
    ca.key_transform(cam, 95,  loc=(1.1,  -8.4, 1.4))
    ca.key_transform(cam, 165, loc=(-0.6, -5.8, 0.9))   # Macro atomic exploration
    ca.key_transform(cam, 240, loc=(0.6,  -8.8, 1.5))   # Zoom out revealing full structure
    ca.key_transform(cam, 300, loc=(-0.3, -8.6, 1.45))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Atoms Constellation"),
        (38,  "2. Progressive Chemical Bonds"),
        (120, "3. Heteroatom & Macro Inspection"),
        (215, "4. Complete 3D Molecule"),
    ])

    blend_path = os.path.join(blend_dir, blend_name)
    glb_path   = os.path.join(glb_dir,   glb_name)
    cga.save_and_export(col, blend_path, glb_path)


# ══════════════════════════════════════════════════════════════════════════════
#  COMPLETE JOURNEY FROM TABLET TO ATOMS — ACEMIZ (450 Frames = 15.0s)
# ══════════════════════════════════════════════════════════════════════════════
def build_acemiz_journey():
    data = load_verified_acemiz_molecules()
    ace_data  = next(m for m in data["activeIngredients"] if m["id"] == "aceclofenac")
    para_data = next(m for m in data["activeIngredients"] if m["id"] == "paracetamol")

    spec = ctm.MEDICINES["acemiz"]
    pfx  = "ACE_JRN"
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.80)
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end   = 450
    sc.frame_current = 1
    cam.data.dof.aperture_fstop = 4.0

    col = ctm.get_or_create_collection("ACEMIZ_ATOMIC_JOURNEY")

    # Tracked dramatic spotlight + lighting envelope across 450 frames
    trk_spot = spot.constraints.new(type='TRACK_TO')
    trk_spot.target = cam_target
    trk_spot.track_axis = 'TRACK_NEGATIVE_Z'
    trk_spot.up_axis = 'UP_Y'
    ca.key_transform(spot, 1,   loc=(-2.5, -2.0, 5.5))
    ca.key_transform(spot, 150, loc=(2.4,  -1.8, 5.8))
    ca.key_transform(spot, 300, loc=(-1.2, -2.5, 5.5))
    ca.key_transform(spot, 450, loc=(0.8,  -2.2, 5.6))
    ca.apply_auto_bezier_interpolation(spot.animation_data)

    for lgt, keys in (
        (spot, ((1, 200.0), (35, 2500.0), (220, 2200.0), (450, 2200.0))),
        (rim,  ((1, 150.0), (45, 1100.0), (450, 1200.0))),
        (fill, ((1, 100.0), (50, 620.0),  (450, 650.0))),
    ):
        for fr, e in keys:
            lgt.data.energy = e
            lgt.data.keyframe_insert("energy", frame=fr)
        ca.apply_auto_bezier_interpolation(lgt.data.animation_data)

    if bg:
        s = bg.inputs["Strength"]
        for fr, v in ((1, 0.02), (45, 0.22), (170, 0.16), (250, 0.10), (450, 0.14)):
            s.default_value = v
            s.keyframe_insert("default_value", frame=fr)
        ca.apply_auto_bezier_interpolation(sc.world.node_tree.animation_data)

    # Lower studio ground gently out of way when diving into microscopic/atomic space
    floor = bpy.data.objects.get("Obsidian_Floor")
    if floor:
        ca.key_transform(floor, 1,   loc=(0, 0, -2.2))
        ca.key_transform(floor, 155, loc=(0, 0, -2.2))
        ca.key_transform(floor, 210, loc=(0, 0, -14.0))
        ca.key_transform(floor, 450, loc=(0, 0, -14.0))
        ca.apply_auto_bezier_interpolation(floor.animation_data)

    root = ca.create_empty(f"{pfx}_ROOT", col, (0.0, 0.0, 0.0))

    # ── SCENE 1 & 2 ASSETS: Tablet, X-Ray Scan Beam, Cutaway Coat & Core ──
    coat_mat = ctm.make_tablet_material(f"{pfx}_Coat_Mat", spec["tablet_hex"], spec["surface"])
    hero_tab = bpy.data.objects.new(f"{pfx}_TABLET", ctm.build_tablet_mesh(f"{pfx}_TAB", spec, 1.08))
    hero_tab.data.materials.append(coat_mat)
    hero_tab.parent = root
    ctm.link_to_collection(hero_tab, col)

    xray_mat = acr.make_xray_hologram_mat(f"{pfx}_XRay_Mat", 0x22D3EE, alpha=0.25)
    xray_tab = bpy.data.objects.new(f"{pfx}_XRAY", ctm.build_tablet_mesh(f"{pfx}_XR", spec, 1.10))
    xray_tab.data.materials.append(xray_mat)
    xray_tab.parent = root
    ctm.link_to_collection(xray_tab, col)

    beam_mat = acr.make_emissive_mat(f"{pfx}_Beam_Mat", 0x38BDF8, roughness=0.1, metallic=0.1, emit_strength=3.8, alpha=0.35)
    bpy.ops.mesh.primitive_plane_add(size=1.35, location=(0, 0, 0))
    scan_beam = bpy.context.active_object
    scan_beam.name = f"{pfx}_SCAN_BEAM"
    scan_beam.data.materials.append(beam_mat)
    scan_beam.rotation_euler = (0, math.radians(90), 0)
    scan_beam.parent = root
    ctm.link_to_collection(scan_beam, col)

    core_mat = acr.make_granular_matrix_mat(f"{pfx}_Core_Mat", 0xEAE2CE)
    bpy.ops.mesh.primitive_cube_add(size=2.6, location=(0.95, -0.95, 0.72))
    wedge_cutter = bpy.context.active_object
    wedge_cutter.name = "_JrnWedgeTmp"

    coat_main = bpy.data.objects.new(f"{pfx}_COAT_CUT", ctm.build_tablet_mesh(f"{pfx}_CM", spec, 1.08))
    coat_in   = bpy.data.objects.new(f"{pfx}_CI", ctm.build_tablet_mesh(f"{pfx}_CI", spec, 0.925))
    bpy.context.scene.collection.objects.link(coat_main)
    bpy.context.scene.collection.objects.link(coat_in)
    coat_main.data.materials.append(coat_mat)
    acr.apply_boolean(coat_main, coat_in, 'DIFFERENCE')
    bpy.data.objects.remove(coat_in, do_unlink=True)
    coat_w = bpy.data.objects.new(f"{pfx}_COAT_WEDGE", coat_main.data.copy())
    bpy.context.scene.collection.objects.link(coat_w)
    acr.apply_boolean(coat_main, wedge_cutter, 'DIFFERENCE')
    acr.apply_boolean(coat_w, wedge_cutter, 'INTERSECT')

    core_main = bpy.data.objects.new(f"{pfx}_CORE_CUT", ctm.build_tablet_mesh(f"{pfx}_KM", spec, 0.925))
    bpy.context.scene.collection.objects.link(core_main)
    core_main.data.materials.append(core_mat)
    core_w = bpy.data.objects.new(f"{pfx}_CORE_WEDGE", core_main.data.copy())
    bpy.context.scene.collection.objects.link(core_w)
    acr.apply_boolean(core_main, wedge_cutter, 'DIFFERENCE')
    acr.apply_boolean(core_w, wedge_cutter, 'INTERSECT')
    bpy.data.objects.remove(wedge_cutter, do_unlink=True)

    coat_main.parent = root
    core_main.parent = root
    ctm.link_to_collection(coat_main, col)
    ctm.link_to_collection(core_main, col)
    wedge_grp = ca.create_empty(f"{pfx}_WEDGE_CUT", col, (0, 0, 0))
    wedge_grp.parent = root
    for o in (coat_w, core_w):
        o.parent = wedge_grp
        ctm.link_to_collection(o, col)

    # ── SCENE 3 ASSETS: Microscopic Active & Excipient Ingredient Domains ──
    act_micro_mat = acr.make_emissive_mat(f"{pfx}_MicroAct_Mat", 0x06B6D4, roughness=0.20, metallic=0.30, emit_strength=1.15)
    exc_micro_mat = acr.make_granular_matrix_mat(f"{pfx}_MicroExc_Mat", 0xCBD5E1)
    micro_items = []
    for i in range(6):
        ang = (i / 6.0) * math.pi * 2.0
        pos_m = Vector((1.65 * math.cos(ang), 0.75 * math.sin(ang) - 0.3, 0.55 * math.sin(ang * 2.0)))
        m_act = acr.build_beveled_hex_wafer(f"{pfx}_MICRO_ACT_{i:02d}", 0.24, 0.12, col, act_micro_mat)
        m_act.parent = root
        micro_items.append((m_act, pos_m, True))
    for i in range(6):
        ang = ((i + 0.5) / 6.0) * math.pi * 2.0
        pos_m = Vector((2.35 * math.cos(ang), 0.95 * math.sin(ang) + 0.4, 0.85 * math.cos(ang)))
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.16, depth=0.12, location=(0, 0, 0))
        m_exc = bpy.context.active_object
        m_exc.name = f"{pfx}_MICRO_EXC_{i:02d}"
        m_exc.data.materials.append(exc_micro_mat)
        m_exc.parent = root
        ctm.link_to_collection(m_exc, col)
        micro_items.append((m_exc, pos_m, False))

    # ── SCENE 4 & 5 ASSETS: Verified 3D PubChem Molecules (Aceclofenac + Paracetamol) ──
    # Aceclofenac on left-center (highlighted for Scene 5 macro zoom), Paracetamol on right
    ace_grp, ace_atoms, ace_bonds = build_molecule_assembly(ace_data, root, col, f"{pfx}_ACE", mol_scale=0.48, loc_offset=(-1.55, 0.0, 0.0))
    par_grp, par_atoms, par_bonds = build_molecule_assembly(para_data, root, col, f"{pfx}_PAR", mol_scale=0.48, loc_offset=(2.10, 0.0, 0.0))

    # Stage HUD Labels (stay upright & camera-facing via fixed world space)
    lbl_s2 = acr.create_scientific_label(
        f"{pfx}_HUD_CUT", "ACEMIZ® PLUS — ILLUSTRATIVE CROSS-SECTION",
        "Outer Film Coating & Compressed Internal Matrix (Not Microscopic Scale)",
        col, 0xFBBF24, sub_hex=0xCBD5E1, align='CENTER',
    )
    lbl_s3 = acr.create_scientific_label(
        f"{pfx}_HUD_MICRO", "MICROSCOPIC SCALE — ILLUSTRATIVE DOMAINS",
        "Highlighted Active Carriers vs. Excipient Matrix · Transitioning to Verified Molecules",
        col, 0x38BDF8, sub_hex=0xE2E8F0, align='CENTER',
    )
    lbl_s4 = acr.create_scientific_label(
        f"{pfx}_HUD_MOL", "ACECLOFENAC (CID 71771) · PARACETAMOL (CID 1983)",
        "C16H13Cl2NO4 (354.2 g/mol) & C8H9NO2 (151.16 g/mol) · Verified PubChem 3D Structures",
        col, 0x22D3EE, sub_hex=0xF8FAFC, align='CENTER',
    )
    lbl_s5 = acr.create_scientific_label(
        f"{pfx}_HUD_ATOM", "ATOMIC EXPLORATION — ACECLOFENAC FUNCTIONAL CLUSTER",
        "Element CPK Geometry: C · H · O · N · Cl (Isolated Molecular Structure, Not In-Tablet Spatial Map)",
        col, 0x4ADE80, sub_hex=0xCBD5E1, align='CENTER',
    )
    for l in (lbl_s2, lbl_s3, lbl_s4, lbl_s5):
        ctm.link_to_collection(l, col)

    # ── KEYFRAME CHOREOGRAPHY (450 Frames = 15.0s @ 30 FPS) ──────────────────
    # Scene 1 (1–85): Complete Tablet emerges + 360 orbit -> Cutaway reveal -> Micro -> Molecule spin
    ca.key_transform(hero_tab, 1,   loc=(0, 0, -0.15), rot_deg=(24, 0, 0),   scale=0.90)
    ca.key_transform(hero_tab, 45,  loc=(0, 0, 0.0),   rot_deg=(28, 0, 180), scale=1.0)
    ca.key_transform(hero_tab, 90,  loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(hero_tab, 108, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=0.0001)
    ca.key_transform(hero_tab, 450, scale=0.0001)
    ca.apply_auto_bezier_interpolation(hero_tab.animation_data)

    # Scan beam & X-ray shell (f=78..122)
    ca.key_transform(scan_beam, 1,   loc=(-1.3, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_beam, 74,  loc=(-1.3, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_beam, 84,  loc=(-1.1, 0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_beam, 118, loc=(1.2,  0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_beam, 128, loc=(1.3,  0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_beam, 450, scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_beam.animation_data)

    for fr, sc_v in ((1, 0.0001), (78, 0.0001), (92, 1.0), (122, 1.0), (134, 0.0001), (450, 0.0001)):
        ca.key_transform(xray_tab, fr, rot_deg=(24, 0, 0), scale=sc_v)
    ca.apply_auto_bezier_interpolation(xray_tab.animation_data)

    # Scene 2 Cutaway bodies (f=106..178)
    for o in (coat_main, core_main):
        for fr, sc_v in ((1, 0.0001), (102, 0.0001), (112, 1.0), (166, 1.0), (180, 0.0001), (450, 0.0001)):
            ca.key_transform(o, fr, rot_deg=(24, 0, 0), scale=sc_v)
        ca.apply_auto_bezier_interpolation(o.animation_data)

    ca.key_transform(wedge_grp, 1,   loc=(0, 0, 0),             rot_deg=(24, 0, 0), scale=0.0001)
    ca.key_transform(wedge_grp, 102, loc=(0, 0, 0),             rot_deg=(24, 0, 0), scale=0.0001)
    ca.key_transform(wedge_grp, 112, loc=(0, 0, 0),             rot_deg=(24, 0, 0), scale=1.0)
    ca.key_transform(wedge_grp, 145, loc=(0.45, -0.65, -0.52),  rot_deg=(30, 0, -12), scale=0.90)
    ca.key_transform(wedge_grp, 166, loc=(0.45, -0.65, -0.52),  rot_deg=(30, 0, -12), scale=0.90)
    ca.key_transform(wedge_grp, 180, loc=(0.45, -0.65, -0.52),  scale=0.0001)
    ca.key_transform(wedge_grp, 450, scale=0.0001)
    ca.apply_auto_bezier_interpolation(wedge_grp.animation_data)

    # Scene 3 Microscopic particles (f=168..258)
    for m_obj, pos_m, is_act in micro_items:
        ca.key_transform(m_obj, 1,   loc=pos_m * 0.35, scale=0.0001)
        ca.key_transform(m_obj, 165, loc=pos_m * 0.35, scale=0.0001)
        ca.key_transform(m_obj, 190, loc=pos_m, rot_deg=(25, 35, 45), scale=1.05 if is_act else 0.85)
        ca.key_transform(m_obj, 236, loc=pos_m * 1.15, rot_deg=(65, 110, 180), scale=1.15 if is_act else 0.72)
        ca.key_transform(m_obj, 256, loc=pos_m * 1.4, scale=0.0001)
        ca.key_transform(m_obj, 450, scale=0.0001)
        ca.apply_auto_bezier_interpolation(m_obj.animation_data)

    # Scene 4 & 5 Molecules appear & bonds grow progressively (f=240..450)
    for m_grp, base_loc in ((ace_grp, (-1.55, 0.0, 0.0)), (par_grp, (2.10, 0.0, 0.0))):
        ca.key_transform(m_grp, 1,   loc=base_loc, rot_deg=(0, 0, 0),   scale=0.0001)
        ca.key_transform(m_grp, 238, loc=base_loc, rot_deg=(0, 0, 0),   scale=0.0001)
        ca.key_transform(m_grp, 258, loc=base_loc, rot_deg=(15, 0, -15),scale=1.0)
        ca.key_transform(m_grp, 345, loc=base_loc, rot_deg=(20, 0, 145),scale=1.0)
        ca.key_transform(m_grp, 415, loc=base_loc, rot_deg=(22, 0, 260),scale=1.0)
        ca.key_transform(m_grp, 450, loc=base_loc, rot_deg=(18, 0, 320),scale=1.0)
        ca.apply_auto_bezier_interpolation(m_grp.animation_data)

    for bonds_list in (ace_bonds, par_bonds):
        nb = max(1, len(bonds_list))
        for be in bonds_list:
            f_s = 252 + int((be["idx"] / nb) * 44)
            rx, ry, rz = be["target_scale"]
            rot_d = tuple(math.degrees(v) for v in be["rot"])
            ca.key_transform(be["obj"], 1,       loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, 0.0001))
            ca.key_transform(be["obj"], f_s,     loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, 0.0001))
            ca.key_transform(be["obj"], f_s + 14,loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, rz))
            ca.key_transform(be["obj"], 450,     loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, rz))
            ca.apply_auto_bezier_interpolation(be["obj"].animation_data)

    # Scene 5 Atom Rings Pulse on Aceclofenac heteroatoms (Cl, O, N) f=355..435
    for ae in ace_atoms + par_atoms:
        if ae["ring"]:
            rr = ae["radius"] * 2.15
            ca.key_transform(ae["ring"], 1,   loc=ae["pos"], scale=0.0001)
            ca.key_transform(ae["ring"], 350, loc=ae["pos"], scale=0.0001)
            ca.key_transform(ae["ring"], 372, loc=ae["pos"], scale=(rr, rr, rr))
            ca.key_transform(ae["ring"], 428, loc=ae["pos"], rot_deg=(45, 35, 160), scale=(rr * 1.15, rr * 1.15, rr * 1.15))
            ca.key_transform(ae["ring"], 450, loc=ae["pos"], rot_deg=(65, 55, 240), scale=(rr, rr, rr))
            ca.apply_auto_bezier_interpolation(ae["ring"].animation_data)

    # HUD Stage Titles (tucked inside safe upper frame margins)
    for lbl, f_on, f_off, loc_h in (
        (lbl_s2, 114, 166, (0.0, 0.0, 1.25)),
        (lbl_s3, 184, 242, (0.0, 0.0, 1.42)),
        (lbl_s4, 260, 352, (0.0, 0.0, 1.85)),
        (lbl_s5, 360, 448, (-1.45, 0.0, 1.25)),
    ):
        for fr, sc_v in ((1, 0.0001), (f_on - 8, 0.0001), (f_on + 8, 1.0), (f_off - 8, 1.0), (f_off + 6, 0.0001), (450, 0.0001)):
            ca.key_transform(lbl, fr, loc=loc_h, scale=sc_v)
        ca.apply_auto_bezier_interpolation(lbl.animation_data)

    # Cinematic Camera Rig traveling from Tablet -> Cutaway -> Micro -> Molecules -> Atomic Close-Up
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 245, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 320, loc=(0.25, 0.0, 0.10))
    ca.key_transform(cam_target, 385, loc=(-1.45, 0.0, 0.12))  # Macro push onto Aceclofenac!
    ca.key_transform(cam_target, 450, loc=(-0.25, 0.0, 0.05))  # Final pull-back framing both molecules
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(-1.6, -4.8, 1.15))
    ca.key_transform(cam, 50,  loc=(1.8,  -3.6, 0.85))   # Scene 1 360 orbit
    ca.key_transform(cam, 130, loc=(-0.6, -6.2, 1.25))   # Scene 2 Cross-Section reveal
    ca.key_transform(cam, 205, loc=(0.3,  -5.4, 0.90))   # Scene 3 Microscopic dive
    ca.key_transform(cam, 290, loc=(-0.2, -11.0, 1.80))  # Scene 4 Verified PubChem Molecules (both full structures + HUD framed)
    ca.key_transform(cam, 385, loc=(-1.7, -5.6,  0.98))  # Scene 5 Extreme Atomic Close-Up on Aceclofenac
    ca.key_transform(cam, 450, loc=(0.2,  -10.6, 1.72))  # Zoom out revealing molecular horizon
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "Scene 1: Complete Tablet"),
        (82,  "Scene 2: Cross-Section"),
        (170, "Scene 3: Microscopic World"),
        (248, "Scene 4: Verified Molecules"),
        (355, "Scene 5: Atomic Exploration"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_Journey.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_Journey.glb")
    cga.save_and_export(col, blend_path, glb_path)


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building Acemiz Atomic & Molecular 3D Visualizations")
    print("=" * 78)
    data = load_verified_acemiz_molecules()
    ace_data  = next(m for m in data["activeIngredients"] if m["id"] == "aceclofenac")
    para_data = next(m for m in data["activeIngredients"] if m["id"] == "paracetamol")

    build_ingredient_molecule_anim(ace_data,  "Aceclofenac_Molecule.blend", "Aceclofenac_Molecule.glb", "ACEMOL")
    build_ingredient_molecule_anim(para_data, "Paracetamol_Molecule.blend", "Paracetamol_Molecule.glb", "PARMOL")
    build_acemiz_journey()
    print("\n" + "=" * 78)
    print("ACEMIZ ATOMIC & MOLECULAR SUITE COMPLETE!")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
