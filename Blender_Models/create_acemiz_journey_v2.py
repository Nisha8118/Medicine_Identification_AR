r"""
Blender 5.2 LTS — Cinematic Holistic Tablet-to-Atom Journey (Acemiz v2)
Delivers 11 seamless narrative beats across 600 frames (20.0s @ 30 FPS):
  1. Complete Tablet Studio Intro
  2. Extreme Macro Approach (micro-textured Sunset Yellow film coating)
  3. Surface Scanning Beam & Gradual X-Ray Reveal
  4. Symmetric Split Cutaway Cross-Section (camera flies between halves)
  5. Multi-Layer Volumetric Microscopic World (foreground bokeh, mid crystals, far depth)
  6. Verified PubChem Ingredient Molecules (Aceclofenac CID 71771 & Paracetamol CID 1983)
  7. Individual Molecule Highlight & Progressive Bond Luminescence
  8. Extreme Atom-Filling Zoom (Chlorine Z=17 on Aceclofenac 2,6-dichloroanilino ring)
  9. Conceptual Quantum Electron Probability Cloud & Clustered Nucleons (NO Bohr orbits)
 10. Reverse Continuum Pull-Back (Atom -> Molecule -> Microscopic -> Closing Cutaway)
 11. Complete Tablet Showcase Finale

Exports:
  Animations/Acemiz/Blender/Acemiz_Journey.blend
  Animations/Acemiz/GLB/Acemiz_Journey.glb
"""

import math
import os
import random
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr
import create_acemiz_molecular_journey as acmj


def make_micro_pebble_coat_mat(name, hex_col):
    """Film-coated tablet shader with realistic subtle micro-pebble pharmaceutical surface relief."""
    mat = ctm.make_tablet_material(name, hex_col, "film-coated")
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 95.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.006

    # Subtle roughness variance across micro-coating
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.16, 0.16, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.28, 1.0)

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    return mat


def build_symmetric_split_tablet(spec, col, coat_mat, core_mat):
    """
    Splits both the hollowed film-coating shell and matte core matrix cleanly down X=0
    into matching Left & Right halves so camera can fly cleanly BETWEEN them.
    """
    pfx = "ACE_J2"
    bpy.ops.mesh.primitive_cube_add(size=4.0, location=(2.0, 0.0, 0.0))
    right_cutter = bpy.context.active_object
    right_cutter.name = "_RightHalfCutter"

    # Left & Right Outer Coating Shells (1.08 minus 0.925 wall thickness)
    left_coat = bpy.data.objects.new(f"{pfx}_LEFT_COAT", ctm.build_tablet_mesh(f"{pfx}_LC", spec, 1.08))
    in_tmp    = bpy.data.objects.new(f"{pfx}_IN_TMP",   ctm.build_tablet_mesh(f"{pfx}_IT", spec, 0.925))
    bpy.context.scene.collection.objects.link(left_coat)
    bpy.context.scene.collection.objects.link(in_tmp)
    left_coat.data.materials.append(coat_mat)
    acr.apply_boolean(left_coat, in_tmp, 'DIFFERENCE')
    bpy.data.objects.remove(in_tmp, do_unlink=True)

    right_coat = bpy.data.objects.new(f"{pfx}_RIGHT_COAT", left_coat.data.copy())
    bpy.context.scene.collection.objects.link(right_coat)
    acr.apply_boolean(left_coat,  right_cutter, 'DIFFERENCE')
    acr.apply_boolean(right_coat, right_cutter, 'INTERSECT')

    # Left & Right Granular Core Matrix (0.925)
    left_core = bpy.data.objects.new(f"{pfx}_LEFT_CORE", ctm.build_tablet_mesh(f"{pfx}_LK", spec, 0.925))
    bpy.context.scene.collection.objects.link(left_core)
    left_core.data.materials.append(core_mat)
    right_core = bpy.data.objects.new(f"{pfx}_RIGHT_CORE", left_core.data.copy())
    bpy.context.scene.collection.objects.link(right_core)
    acr.apply_boolean(left_core,  right_cutter, 'DIFFERENCE')
    acr.apply_boolean(right_core, right_cutter, 'INTERSECT')

    bpy.data.objects.remove(right_cutter, do_unlink=True)

    left_grp  = ca.create_empty(f"{pfx}_HALF_LEFT",  col, (0, 0, 0))
    right_grp = ca.create_empty(f"{pfx}_HALF_RIGHT", col, (0, 0, 0))
    for o in (left_coat, left_core):
        o.parent = left_grp
        ctm.link_to_collection(o, col)
    for o in (right_coat, right_core):
        o.parent = right_grp
        ctm.link_to_collection(o, col)
    return left_grp, right_grp


def build_conceptual_quantum_atom(col, center_loc, prefix):
    """
    Builds a scientifically responsible conceptual Quantum Atom inside the target atom:
      - Dense clustered Nucleons (Protons + Neutrons) at center
      - Multi-shell volumetric Electron Probability Cloud (Gaussian/radial + p-orbital lobes)
        representing probability density, explicitly NOT planetary Bohr orbits.
    Returns (atom_cloud_root, nucleus_grp, cloud_specks).
    """
    q_root = ca.create_empty(f"{prefix}_QUANTUM_ATOM", col, center_loc)

    p_mat = acr.make_emissive_mat(f"{prefix}_Proton_Mat",  0x38BDF8, roughness=0.18, metallic=0.25, emit_strength=1.8)
    n_mat = acr.make_emissive_mat(f"{prefix}_Neutron_Mat", 0xCBD5E1, roughness=0.28, metallic=0.55, emit_strength=0.45)
    c_mat_inner = acr.make_emissive_mat(f"{prefix}_CloudInner_Mat", 0x22D3EE, roughness=0.1, metallic=0.0, emit_strength=2.4, alpha=0.55)
    c_mat_outer = acr.make_emissive_mat(f"{prefix}_CloudOuter_Mat", 0x4ADE80, roughness=0.1, metallic=0.0, emit_strength=1.6, alpha=0.35)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.016, location=(0, 0, 0))
    nuc_mesh = bpy.context.active_object.data
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    pm = nuc_mesh.copy(); pm.materials.append(p_mat)
    nm = nuc_mesh.copy(); nm.materials.append(n_mat)
    bpy.data.meshes.remove(nuc_mesh)

    nuc_grp = ca.create_empty(f"{prefix}_NUCLEUS_CLUSTER", col, (0, 0, 0))
    nuc_grp.parent = q_root
    rng = random.Random(17)
    for i in range(14):
        u = rng.uniform(-1, 1); phi = rng.uniform(0, 2 * math.pi); rad = 0.018 * (rng.random() ** 0.5)
        sq = math.sqrt(max(0.0, 1.0 - u * u))
        pos = (rad * sq * math.cos(phi), rad * sq * math.sin(phi), rad * u)
        nu = bpy.data.objects.new(f"{prefix}_NUC_{i:02d}", pm if (i % 2 == 0) else nm)
        nu.location = pos
        nu.parent = nuc_grp
        ctm.link_to_collection(nu, col)

    # Multi-shell Gaussian + dumbbell p-orbital probability cloud points (200 smooth micro-spheres, zero flat rings)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.0068, location=(0, 0, 0))
    mote_base = bpy.context.active_object.data
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)
    cm_in  = mote_base.copy(); cm_in.materials.append(c_mat_inner)
    cm_out = mote_base.copy(); cm_out.materials.append(c_mat_outer)
    bpy.data.meshes.remove(mote_base)

    cloud_grp = ca.create_empty(f"{prefix}_PROB_CLOUD", col, (0, 0, 0))
    cloud_grp.parent = q_root
    for i in range(200):
        # Mix spherical 1s/2s shell density with 3p directional dumbbell probability lobes
        if i < 65:
            # Inner radial probability density
            u = rng.uniform(-1, 1); phi = rng.uniform(0, 2 * math.pi)
            r = 0.07 + 0.14 * (rng.random() ** 0.85)
            sq = math.sqrt(max(0.0, 1.0 - u * u))
            px, py, pz = r * sq * math.cos(phi), r * sq * math.sin(phi), r * u
            mesh_use = cm_in
        else:
            # Dumbbell orbital lobe symmetry (weighted along +/- X and +/- Y axes cleanly)
            axis_pick = i % 3
            sign = 1.0 if (i % 2 == 0) else -1.0
            r_lobe = 0.14 + 0.19 * (rng.random() ** 0.7)
            spread = 0.095 * (r_lobe / 0.25)
            ox = rng.gauss(0, spread); oy = rng.gauss(0, spread); oz = rng.gauss(0, spread)
            if axis_pick == 0:
                px, py, pz = sign * r_lobe + ox * 0.4, oy, oz
            elif axis_pick == 1:
                px, py, pz = ox, sign * r_lobe + oy * 0.4, oz
            else:
                px, py, pz = ox, oy, sign * r_lobe * 0.85 + oz * 0.4
            mesh_use = cm_out

        pt = bpy.data.objects.new(f"{prefix}_QCLOUD_{i:03d}", mesh_use)
        pt.location = (px, py, pz)
        s_f = rng.uniform(0.65, 1.45)
        pt.scale = (s_f, s_f, s_f)
        pt.parent = cloud_grp
        ctm.link_to_collection(pt, col)

    return q_root, nuc_grp, cloud_grp


def build_acemiz_journey_v2():
    data = acmj.load_verified_acemiz_molecules()
    ace_data  = next(m for m in data["activeIngredients"] if m["id"] == "aceclofenac")
    para_data = next(m for m in data["activeIngredients"] if m["id"] == "paracetamol")

    spec = ctm.MEDICINES["acemiz"]
    pfx  = "ACE_J2"
    blend_dir, glb_dir, _ = cga.ensure_med_dirs("Acemiz")

    ctm.clear_scene()
    studio_col, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.50)
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end   = 600
    sc.frame_current = 1
    cam.data.lens = 50.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = cam_target
    cam.data.dof.aperture_fstop = 3.2

    col = ctm.get_or_create_collection("ACEMIZ_HOLISTIC_JOURNEY")

    # Deep atmospheric dark-cosmos lighting envelope (no noisy transparent cones!)

    trk_spot = spot.constraints.new(type='TRACK_TO')
    trk_spot.target = cam_target
    trk_spot.track_axis = 'TRACK_NEGATIVE_Z'
    trk_spot.up_axis = 'UP_Y'
    ca.key_transform(spot, 1,   loc=(-2.6, -2.2, 5.5))
    ca.key_transform(spot, 120, loc=(2.4,  -1.8, 5.8))
    ca.key_transform(spot, 340, loc=(-1.2, -2.4, 5.4))
    ca.key_transform(spot, 600, loc=(0.8,  -2.0, 5.6))
    ca.apply_auto_bezier_interpolation(spot.animation_data)

    for lgt, keys in (
        (spot, ((1, 220.0), (40, 2600.0), (540, 2400.0), (600, 2200.0))),
        (rim,  ((1, 180.0), (45, 1150.0), (600, 1250.0))),
        (fill, ((1, 120.0), (45, 620.0),  (600, 620.0))),
    ):
        for fr, e in keys:
            lgt.data.energy = e
            lgt.data.keyframe_insert("energy", frame=fr)
        ca.apply_auto_bezier_interpolation(lgt.data.animation_data)

    if bg:
        s = bg.inputs["Strength"]
        for fr, v in ((1, 0.02), (45, 0.22), (210, 0.14), (310, 0.08), (520, 0.12), (600, 0.20)):
            s.default_value = v
            s.keyframe_insert("default_value", frame=fr)
        ca.apply_auto_bezier_interpolation(sc.world.node_tree.animation_data)

    floor = bpy.data.objects.get("Obsidian_Floor")
    if floor:
        for fr, gz in ((1, -2.0), (195, -2.0), (245, -16.0), (525, -16.0), (575, -2.0), (600, -2.0)):
            ca.key_transform(floor, fr, loc=(0, 0, gz))
        ca.apply_auto_bezier_interpolation(floor.animation_data)

    root = ca.create_empty(f"{pfx}_ROOT", col, (0, 0, 0))

    # ── 1 & 2. Micro-Textured Tablet + Progressive Laser Scan + Split Cutaway ──
    coat_mat = make_micro_pebble_coat_mat(f"{pfx}_MicroCoat_Mat", spec["tablet_hex"])
    hero_tab = bpy.data.objects.new(f"{pfx}_TABLET", ctm.build_tablet_mesh(f"{pfx}_TAB", spec, 1.08))
    hero_tab.data.materials.append(coat_mat)
    hero_tab.parent = root
    ctm.link_to_collection(hero_tab, col)

    xray_mat = acr.make_xray_hologram_mat(f"{pfx}_XRay_Mat", 0x22D3EE, alpha=0.25)
    xray_tab = bpy.data.objects.new(f"{pfx}_XRAY", ctm.build_tablet_mesh(f"{pfx}_XR", spec, 1.10))
    xray_tab.data.materials.append(xray_mat)
    xray_tab.parent = root
    ctm.link_to_collection(xray_tab, col)

    beam_mat = acr.make_emissive_mat(f"{pfx}_Beam_Mat", 0x38BDF8, roughness=0.05, metallic=0.1, emit_strength=4.2, alpha=0.38)
    bpy.ops.mesh.primitive_plane_add(size=1.45, location=(0, 0, 0))
    scan_beam = bpy.context.active_object
    scan_beam.name = f"{pfx}_SCAN_BEAM"
    scan_beam.data.materials.append(beam_mat)
    scan_beam.rotation_euler = (0, math.radians(90), 0)
    scan_beam.parent = root
    ctm.link_to_collection(scan_beam, col)

    core_mat = acr.make_granular_matrix_mat(f"{pfx}_Core_Mat", 0xECE5D3)
    left_grp, right_grp = build_symmetric_split_tablet(spec, col, coat_mat, core_mat)
    left_grp.parent = root
    right_grp.parent = root

    # Illustrative internal active domain carrier inside the split gap
    act_in_mat = acr.make_emissive_mat(f"{pfx}_InnerDomain_Mat", 0x06B6D4, roughness=0.20, metallic=0.25, emit_strength=1.15)
    inner_wafer = acr.build_beveled_hex_wafer(f"{pfx}_INNER_ACTIVE_DOMAIN", 0.24, 0.14, col, act_in_mat)
    inner_wafer.parent = root

    # ── 3. Deep Multi-Layer Microscopic World (3 Depth Strata + Particle Streams) ──
    exc_m_mat = acr.make_granular_matrix_mat(f"{pfx}_MicroExc_Mat", 0x94A3B8)
    bokeh_mat = acr.make_emissive_mat(f"{pfx}_BokehMote_Mat", 0x7DD3FC, roughness=0.2, metallic=0.1, emit_strength=1.8, alpha=0.55)
    micro_layers = []
    rng = random.Random(42)

    # 10 Active Hex Crystals + 10 Excipient Shards + 24 Ambient Microscopic Motes layered across depth Y = -2.2 .. +3.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.14, depth=0.10, location=(0, 0, 0))
    exc_mesh_base = bpy.context.active_object.data
    exc_mesh_base.materials.append(exc_m_mat)
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.022, location=(0, 0, 0))
    mote_mesh = bpy.context.active_object.data
    mote_mesh.materials.append(bokeh_mat)
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)

    for i in range(10):
        ang = (i / 10.0) * math.pi * 2.0 + 0.3
        rad = 0.85 + (i % 3) * 0.72
        y_d = -1.6 + (i % 5) * 0.95
        pos = Vector((rad * math.cos(ang), y_d, 0.65 * math.sin(ang * 2.0)))
        wa = acr.build_beveled_hex_wafer(f"{pfx}_M_ACT_{i:02d}", 0.20, 0.10, col, act_in_mat)
        wa.parent = root
        micro_layers.append((wa, pos, 1.0))

    for i in range(10):
        ang = ((i + 0.5) / 10.0) * math.pi * 2.0
        rad = 1.25 + (i % 4) * 0.65
        y_d = -1.2 + (i % 4) * 1.1
        pos = Vector((rad * math.cos(ang), y_d, 0.85 * math.cos(ang)))
        ex = bpy.data.objects.new(f"{pfx}_M_EXC_{i:02d}", exc_mesh_base)
        ex.parent = root
        ctm.link_to_collection(ex, col)
        micro_layers.append((ex, pos, 0.85))

    for i in range(24):
        pos = Vector((rng.uniform(-3.6, 3.6), rng.uniform(-2.2, 2.8), rng.uniform(-1.6, 1.8)))
        mo = bpy.data.objects.new(f"{pfx}_M_MOTE_{i:02d}", mote_mesh)
        mo.parent = root
        ctm.link_to_collection(mo, col)
        micro_layers.append((mo, pos, rng.uniform(0.7, 1.4)))

    # ── 4 & 5. Verified PubChem Molecules (Aceclofenac & Paracetamol) + Quantum Target Atom ──
    ace_grp, ace_atoms, ace_bonds = acmj.build_molecule_assembly(ace_data, root, col, f"{pfx}_ACE", mol_scale=0.50, loc_offset=(-1.45, 0.0, 0.0))
    par_grp, par_atoms, par_bonds = acmj.build_molecule_assembly(para_data, root, col, f"{pfx}_PAR", mol_scale=0.50, loc_offset=(2.15, 0.0, 0.0))

    # Locate Chlorine (Cl, atomicNumber=17) atom #0 in Aceclofenac to be our Hero Atom for Scene 8–9 dive!
    cl_entry = next(a for a in ace_atoms if a["meta"]["symbol"] == "Cl")
    cl_local_pos = cl_entry["pos"]
    cl_world_mol_pos = Vector((-1.45, 0.0, 0.0)) + cl_local_pos

    # Remove all flat rings in Journey (Quantum Cloud stage uses pure spherical-harmonic probability clouds, zero planetary rings)
    for ae in ace_atoms + par_atoms:
        if ae["ring"]:
            bpy.data.objects.remove(ae["ring"], do_unlink=True)
            ae["ring"] = None

    q_root, nuc_grp, cloud_grp = build_conceptual_quantum_atom(col, (0.0, 0.0, 0.0), f"{pfx}_CL17")
    q_root.parent = ace_grp
    q_root.location = cl_local_pos

    # Concise Scientific HUD Banners (restrained telemetry — never oversized)
    lbl_s4 = acr.create_scientific_label(
        f"{pfx}_HUD_MICRO", "MICROSCOPIC SCALE — ILLUSTRATIVE INGREDIENTS",
        "Dark-Field Particle Flow · Transitioning to Verified Molecular Chemistry",
        col, 0x38BDF8, sub_hex=0xCBD5E1, align='CENTER',
    )
    lbl_s6 = acr.create_scientific_label(
        f"{pfx}_HUD_MOL", "ACECLOFENAC (CID 71771) · PARACETAMOL (CID 1983)",
        "C16H13Cl2NO4 & C8H9NO2 · Verified PubChem 3D Structures (Not Tablet Spatial Map)",
        col, 0x22D3EE, sub_hex=0xE2E8F0, align='CENTER',
    )
    lbl_s9 = acr.create_scientific_label(
        f"{pfx}_HUD_QUANTUM", "CHLORINE (Cl · Z=17) — CONCEPTUAL ATOMIC MODEL",
        "Nucleus & Electron Probability Cloud (Educational Representation)",
        col, 0x4ADE80, sub_hex=0xCBD5E1, align='CENTER',
    )
    for l in (lbl_s4, lbl_s6, lbl_s9):
        ctm.link_to_collection(l, col)

    # ── KEYFRAME CHOREOGRAPHY (600 Frames = 20.0s @ 30 FPS) ──────────────────
    # Stage 1–2 (1–105): Complete Tablet + Extreme Macro Surface Showcase -> Reappear Finale (555–600)
    ca.key_transform(hero_tab, 1,   loc=(0, 0, -0.10), rot_deg=(24, 0, -15), scale=0.92)
    ca.key_transform(hero_tab, 55,  loc=(0, 0, 0.0),   rot_deg=(30, 0, 145), scale=1.0)
    ca.key_transform(hero_tab, 118, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(hero_tab, 128, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=0.0001)
    ca.key_transform(hero_tab, 548, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=0.0001)
    ca.key_transform(hero_tab, 560, loc=(0, 0, 0.0),   rot_deg=(24, 0, 360), scale=1.0)
    ca.key_transform(hero_tab, 600, loc=(0, 0, 0.0),   rot_deg=(24, 0, 445), scale=1.0)
    ca.apply_auto_bezier_interpolation(hero_tab.animation_data)

    # Stage 3 (92–145): Scanning Beam + X-Ray Envelope
    ca.key_transform(scan_beam, 1,   loc=(-1.35, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_beam, 88,  loc=(-1.35, 0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_beam, 96,  loc=(-1.15, 0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_beam, 134, loc=(1.25,  0, 0), rot_deg=(0, 90, 0), scale=1.0)
    ca.key_transform(scan_beam, 144, loc=(1.35,  0, 0), rot_deg=(0, 90, 0), scale=0.0001)
    ca.key_transform(scan_beam, 600, scale=0.0001)
    ca.apply_auto_bezier_interpolation(scan_beam.animation_data)

    for fr, sc_v in ((1, 0.0001), (92, 0.0001), (105, 1.0), (140, 1.0), (150, 0.0001), (600, 0.0001)):
        ca.key_transform(xray_tab, fr, rot_deg=(24, 0, 0), scale=sc_v)
    ca.apply_auto_bezier_interpolation(xray_tab.animation_data)

    # Stage 4 (126–225) + Return Stage 10 (510–562): Symmetric Split Cutaway Halves open wide cleanly!
    for grp, x_open in ((left_grp, -1.25), (right_grp, 1.25)):
        ca.key_transform(grp, 1,   loc=(0, 0, 0),      rot_deg=(24, 0, 0), scale=0.0001)
        ca.key_transform(grp, 122, loc=(0, 0, 0),      rot_deg=(24, 0, 0), scale=0.0001)
        ca.key_transform(grp, 132, loc=(0, 0, 0),      rot_deg=(24, 0, 0), scale=1.0)
        ca.key_transform(grp, 175, loc=(x_open, 0, 0), rot_deg=(24, 0, 0), scale=1.0)
        ca.key_transform(grp, 212, loc=(x_open * 1.4, 0, 0), rot_deg=(24, 0, 0), scale=1.0)
        ca.key_transform(grp, 232, loc=(x_open * 1.6, 0, 0), scale=0.0001)
        ca.key_transform(grp, 510, loc=(x_open * 1.4, 0, 0), rot_deg=(24, 0, 0), scale=0.0001)
        ca.key_transform(grp, 524, loc=(x_open, 0, 0), rot_deg=(24, 0, 0), scale=1.0)
        ca.key_transform(grp, 554, loc=(0, 0, 0),      rot_deg=(24, 0, 0), scale=1.0)
        ca.key_transform(grp, 566, loc=(0, 0, 0),      scale=0.0001)
        ca.key_transform(grp, 600, scale=0.0001)
        ca.apply_auto_bezier_interpolation(grp.animation_data)

    for fr, sc_v in ((1, 0.0001), (130, 0.0001), (155, 1.0), (210, 1.15), (230, 0.0001), (600, 0.0001)):
        ca.key_transform(inner_wafer, fr, rot_deg=(24, 0, 0), scale=sc_v)
    ca.apply_auto_bezier_interpolation(inner_wafer.animation_data)

    # Stage 5 (210–315): Multi-Layer Volumetric Microscopic Dive
    for obj, pos_m, s_base in micro_layers:
        ca.key_transform(obj, 1,   loc=pos_m * 0.4, scale=0.0001)
        ca.key_transform(obj, 205, loc=pos_m * 0.4, scale=0.0001)
        ca.key_transform(obj, 235, loc=pos_m, rot_deg=(20, 45, 30), scale=s_base)
        ca.key_transform(obj, 295, loc=(pos_m.x * 1.15, pos_m.y - 1.25, pos_m.z * 1.1), rot_deg=(65, 130, 180), scale=s_base * 1.12)
        ca.key_transform(obj, 318, loc=pos_m * 1.4, scale=0.0001)
        ca.key_transform(obj, 600, scale=0.0001)
        ca.apply_auto_bezier_interpolation(obj.animation_data)

    # Stage 6–10 (295–525): Verified PubChem Molecules (hold stationary orientation at Cl dive for tight targeting!)
    for m_grp, base_loc in ((ace_grp, (-1.45, 0.0, 0.0)), (par_grp, (2.15, 0.0, 0.0))):
        ca.key_transform(m_grp, 1,   loc=base_loc, rot_deg=(0, 0, 0),    scale=0.0001)
        ca.key_transform(m_grp, 292, loc=base_loc, rot_deg=(0, 0, 0),    scale=0.0001)
        ca.key_transform(m_grp, 315, loc=base_loc, rot_deg=(12, 0, -25), scale=1.0)
        ca.key_transform(m_grp, 395, loc=base_loc, rot_deg=(0, 0, 0),    scale=1.0)  # Align cleanly for exact Cl zoom target!
        ca.key_transform(m_grp, 495, loc=base_loc, rot_deg=(0, 0, 0),    scale=1.0)
        ca.key_transform(m_grp, 520, loc=base_loc, rot_deg=(18, 0, 45),  scale=0.0001)
        ca.key_transform(m_grp, 600, scale=0.0001)
        ca.apply_auto_bezier_interpolation(m_grp.animation_data)

    for bonds_list in (ace_bonds, par_bonds):
        nb = max(1, len(bonds_list))
        for be in bonds_list:
            f_s = 305 + int((be["idx"] / nb) * 38)
            rx, ry, rz = be["target_scale"]
            rot_d = tuple(math.degrees(v) for v in be["rot"])
            ca.key_transform(be["obj"], 1,        loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, 0.0001))
            ca.key_transform(be["obj"], f_s,      loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, 0.0001))
            ca.key_transform(be["obj"], f_s + 14, loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, rz))
            ca.key_transform(be["obj"], 600,      loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, rz))
            ca.apply_auto_bezier_interpolation(be["obj"].animation_data)

    # Atom-Filling Zoom Target: Hero Cl atom + adjacent molecule fade cleanly at f=432..495 revealing isolated Quantum Cloud!
    cl_r = cl_entry["radius"]
    ca.key_transform(cl_entry["obj"], 1,   loc=cl_local_pos, scale=(cl_r, cl_r, cl_r))
    ca.key_transform(cl_entry["obj"], 426, loc=cl_local_pos, scale=(cl_r, cl_r, cl_r))
    ca.key_transform(cl_entry["obj"], 442, loc=cl_local_pos, scale=(0.0001, 0.0001, 0.0001))
    ca.key_transform(cl_entry["obj"], 488, loc=cl_local_pos, scale=(0.0001, 0.0001, 0.0001))
    ca.key_transform(cl_entry["obj"], 502, loc=cl_local_pos, scale=(cl_r, cl_r, cl_r))
    ca.key_transform(cl_entry["obj"], 600, loc=cl_local_pos, scale=(cl_r, cl_r, cl_r))
    ca.apply_auto_bezier_interpolation(cl_entry["obj"].animation_data)

    # Fade surrounding bonds & neighbor atoms inside isolated atomic view (f=432..498) so no bond pipe pierces the nucleus
    for ae in ace_atoms:
        if ae["obj"] == cl_entry["obj"]:
            continue
        rs = ae["radius"]
        ca.key_transform(ae["obj"], 1,   loc=ae["pos"], scale=(rs, rs, rs))
        ca.key_transform(ae["obj"], 428, loc=ae["pos"], scale=(rs, rs, rs))
        ca.key_transform(ae["obj"], 442, loc=ae["pos"], scale=0.0001)
        ca.key_transform(ae["obj"], 488, loc=ae["pos"], scale=0.0001)
        ca.key_transform(ae["obj"], 502, loc=ae["pos"], scale=(rs, rs, rs))
        ca.key_transform(ae["obj"], 600, loc=ae["pos"], scale=(rs, rs, rs))
        ca.apply_auto_bezier_interpolation(ae["obj"].animation_data)

    for be in ace_bonds:
        rx, ry, rz = be["target_scale"]
        rot_d = tuple(math.degrees(v) for v in be["rot"])
        ca.key_transform(be["obj"], 428, loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, rz))
        ca.key_transform(be["obj"], 442, loc=be["loc"], rot_deg=rot_d, scale=0.0001)
        ca.key_transform(be["obj"], 488, loc=be["loc"], rot_deg=rot_d, scale=0.0001)
        ca.key_transform(be["obj"], 502, loc=be["loc"], rot_deg=rot_d, scale=(rx, ry, rz))
        ca.apply_auto_bezier_interpolation(be["obj"].animation_data)

    # Conceptual Quantum Electron Probability Cloud & Nucleus Cluster inside Cl atom (f=428..500)
    ca.key_transform(q_root, 1,   loc=cl_local_pos, scale=0.0001)
    ca.key_transform(q_root, 424, loc=cl_local_pos, scale=0.0001)
    ca.key_transform(q_root, 444, loc=cl_local_pos, rot_deg=(15, 0, 20),  scale=1.0)
    ca.key_transform(q_root, 475, loc=cl_local_pos, rot_deg=(28, 12, 160),scale=1.0)
    ca.key_transform(q_root, 492, loc=cl_local_pos, rot_deg=(18, 0, 260), scale=1.0)
    ca.key_transform(q_root, 504, loc=cl_local_pos, scale=0.0001)
    ca.key_transform(q_root, 600, scale=0.0001)
    ca.apply_auto_bezier_interpolation(q_root.animation_data)

    # HUD Titles
    for lbl, f_on, f_off, loc_h, sc_h in (
        (lbl_s4, 220, 295, (0.0, 0.0, 1.45), 1.0),
        (lbl_s6, 315, 392, (0.0, 0.0, 1.85), 1.0),
        (lbl_s9, 438, 494, (cl_world_mol_pos.x, cl_world_mol_pos.y, cl_world_mol_pos.z + 0.25), 0.19),
    ):
        for fr, s_m in ((1, 0.0001), (f_on - 6, 0.0001), (f_on + 8, sc_h), (f_off - 8, sc_h), (f_off + 6, 0.0001), (600, 0.0001)):
            ca.key_transform(lbl, fr, loc=loc_h, scale=s_m)
        ca.apply_auto_bezier_interpolation(lbl.animation_data)

    # Continuous Camera Journey: Complete Tablet -> Extreme Macro -> Cutaway Fly-Through -> Micro Dive -> Molecules -> Atom Dive -> Pull-Back
    ca.key_transform(cam_target, 1,   loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 290, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 355, loc=(0.25, 0.0, 0.05))
    ca.key_transform(cam_target, 415, loc=tuple(cl_world_mol_pos))
    ca.key_transform(cam_target, 488, loc=tuple(cl_world_mol_pos))
    ca.key_transform(cam_target, 530, loc=(0.0, 0.0, 0.0))
    ca.key_transform(cam_target, 600, loc=(0.0, 0.0, 0.0))
    ca.apply_auto_bezier_interpolation(cam_target.animation_data)

    ca.key_transform(cam, 1,   loc=(-1.5, -5.2, 1.15))   # 1. Full Tablet
    ca.key_transform(cam, 55,  loc=(0.65, -2.15, 0.48))   # 2. Extreme Macro Surface Grain Approach
    ca.key_transform(cam, 115, loc=(-0.45, -3.95, 0.88))  # 3. Scanning Beam & X-Ray Reveal
    ca.key_transform(cam, 175, loc=(0.05, -4.65, 1.05))   # 4. Cross-Section Open
    ca.key_transform(cam, 215, loc=(0.0,  -0.95, 0.15))   # Camera literally flies BETWEEN separated halves!
    ca.key_transform(cam, 265, loc=(0.20, -4.40, 0.65))   # 5. Microscopic Depth Strata
    ca.key_transform(cam, 345, loc=(-0.2, -10.8, 1.80))   # 6–7. Verified PubChem Molecules
    ca.key_transform(cam, 422, loc=(cl_world_mol_pos.x, cl_world_mol_pos.y - 0.85, cl_world_mol_pos.z + 0.12)) # 8. Atom fills screen!
    ca.key_transform(cam, 465, loc=(cl_world_mol_pos.x + 0.12, cl_world_mol_pos.y - 0.78, cl_world_mol_pos.z + 0.14)) # 9. Quantum Cloud inspection
    ca.key_transform(cam, 520, loc=(0.20, -8.50, 1.40))   # 10. Reverse Pull-Back through Molecule -> Cutaway
    ca.key_transform(cam, 560, loc=(0.35, -4.85, 1.05))   # Halves reclose smoothly
    ca.key_transform(cam, 600, loc=(-0.40, -4.55, 1.00))  # 11. Complete Tablet Finale
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Full Tablet"),
        (40,  "2. Macro Surface Approach"),
        (90,  "3. Scan & X-Ray Reveal"),
        (130, "4. Split Cutaway"),
        (210, "5. Microscopic World"),
        (300, "6. Verified Molecules"),
        (395, "7. Atom-Filling Dive"),
        (435, "8. Conceptual Quantum Cloud"),
        (515, "9. Reverse Return"),
        (560, "10. Restored Tablet"),
    ])

    blend_path = os.path.join(blend_dir, "Acemiz_Journey.blend")
    glb_path   = os.path.join(glb_dir,   "Acemiz_Journey.glb")
    cga.save_and_export(col, blend_path, glb_path)


if __name__ == "__main__":
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building Upgraded Acemiz Holistic Journey (v2, 600 Frames)")
    print("=" * 78)
    build_acemiz_journey_v2()
    print("\n" + "=" * 78)
    print("ACEMIZ HOLISTIC JOURNEY v2 COMPLETE!")
    print("=" * 78 + "\n")
