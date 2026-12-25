r"""
Blender 5.2 LTS — Dissolution / Drug Release Animations (All 5 Medicines) &
Interactive 6-Station Virtual Pharmaceutical Laboratory

Outputs:
  1. Animations/<Folder>/Blender/<Folder>_DissolutionRelease.blend + GLB/<Folder>_DissolutionRelease.glb
     (360 frames = 12.0s @ 30 FPS — formulation-aware coat breakdown, particle disintegration,
      and active API dissolution tracers)
  2. Animations/Virtual_Lab/Blender/Virtual_Pharm_Lab.blend + GLB/Virtual_Pharm_Lab.glb
     (240 frames = 8.0s @ 30 FPS — 6 distinct animated equipment stations: Mixing, Compression,
      Coating, Blister Packaging, Optical QC, Microscopic Examination)

Run:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/create_dissolution_and_lab.py
"""

import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
GALLERY_ROOT = os.path.join(ROOT_DIR, "Animations")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import create_tablet_models as ctm
import create_animations as ca
import create_gallery_animations as cga
import create_acemiz_redesign as acr

FPS = 30

DISS_SPECS = {
    "acemiz": {
        "folder": "Acemiz",
        "title": "ACEMIZ — COATING BREAKDOWN & DRUG DISSOLUTION",
        "sub": "Educational Simulation · Film Coat Hydration -> Matrix Disintegration -> API Release",
        "hasCoat": True,
        "apiColors": [0x06B6D4, 0xA855F7],  # Aceclofenac Cyan, Paracetamol Purple
        "fluidHex": 0x1E40AF,
        "coreHex": 0xF1E8D6,
    },
    "meftal": {
        "folder": "Meftal_250_DT",
        "title": "MEFTAL 250 DT — RAPID DISPERSIBLE DISINTEGRATION",
        "sub": "Educational Simulation · Uncoated Water Dispersion -> Fine Particle Release",
        "hasCoat": False,
        "apiColors": [0xF59E0B, 0xFBBF24],  # Mefenamic Acid Warm Amber
        "fluidHex": 0x0F766E,
        "coreHex": 0xF6E27A,
    },
    "melecobalamine": {
        "folder": "Melecobalamine",
        "title": "MELECOBALAMINE — SUGAR COAT DISSOLUTION & RELEASE",
        "sub": "Educational Simulation · Deep-Red Sugar Coat Erosion -> Mecobalamin Release",
        "hasCoat": True,
        "apiColors": [0xEC4899, 0xF472B6],  # Mecobalamin Magenta Rose
        "fluidHex": 0x1D4ED8,
        "coreHex": 0xF9EAEB,
    },
    "montair": {
        "folder": "Montair",
        "title": "MONTAIR — UNCOATED BILAYER DISINTEGRATION & RELEASE",
        "sub": "Educational Simulation · Bilayer Hydration -> Dual-API Dispersion (Montelukast / Levocetirizine)",
        "hasCoat": False,
        "apiColors": [0x14B8A6, 0x8B5CF6],  # Montelukast Teal, Levocetirizine Indigo Violet
        "fluidHex": 0x0E7490,
        "coreHex": 0xF6F2EA,
    },
    "zincovit": {
        "folder": "Zincovit",
        "title": "ZINCOVIT — GLAZED SHELL EROSION & NUTRIENT RELEASE",
        "sub": "Educational Simulation · Sugar/Polymer Glaze -> Granular Matrix -> Vitamin Dispersion",
        "hasCoat": True,
        "apiColors": [0x22C55E, 0x06B6D4],  # Emerald + Vitamin C Cyan
        "fluidHex": 0x047857,
        "coreHex": 0x5C4838,
    },
}


def smooth_obj(obj):
    if obj and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True


def make_metal_mat(name, hex_col, roughness=0.22, metallic=0.80):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgb = ctm.hex_to_linear_rgb(hex_col)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


# ── PART A: TABLET DISSOLUTION & DRUG RELEASE ANIMATIONS (ALL 5 MEDICINES) ───
def build_dissolution_release(key):
    spec = ctm.MEDICINES[key]
    cfg = DISS_SPECS[key]
    pfx = spec["prefix"]
    blend_dir, glb_dir, _ = cga.ensure_med_dirs(cfg["folder"])

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-2.25)
    cga.configure_eevee(1, 360)
    cam.data.dof.use_dof = False
    acr.animate_stage_lighting(bg, spot, rim, fill)

    col = ctm.get_or_create_collection(spec["collection"])
    root = ca.create_empty(f"{pfx}_DISS_ROOT", col, (0.0, 0.0, 0.0))

    # Dissolution Beaker / Medium Vessel
    glass_mat = acr.make_xray_hologram_mat(f"{pfx}_DISS_Glass", cfg["fluidHex"], alpha=0.14)
    fluid_ring_mat = acr.make_emissive_mat(f"{pfx}_DISS_FluidRing", 0x38BDF8, roughness=0.18, metallic=0.1, emit_strength=0.95, alpha=0.45)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.95, depth=2.55, location=(0, 0, -0.10))
    vessel = bpy.context.active_object
    vessel.name = f"{pfx}_DISS_VESSEL"
    smooth_obj(vessel)
    vessel.data.materials.append(glass_mat)
    vessel.parent = root
    ctm.link_to_collection(vessel, col)

    bpy.ops.mesh.primitive_torus_add(major_radius=1.90, minor_radius=0.035, location=(0, 0, 1.08))
    meniscus = bpy.context.active_object
    meniscus.name = f"{pfx}_DISS_MENISCUS"
    smooth_obj(meniscus)
    meniscus.data.materials.append(fluid_ring_mat)
    meniscus.parent = root
    ctm.link_to_collection(meniscus, col)

    lbl = acr.create_scientific_label(
        f"{pfx}_DISS_TITLE", cfg["title"], cfg["sub"], col, 0xF8FAFC, sub_hex=0x38BDF8, align='CENTER'
    )
    lbl.parent = root

    # Tablet Materials & Inner Core Mesh
    tab_mats = ca.create_medicine_tablet_materials(spec)
    core_mat = acr.make_granular_matrix_mat(f"{pfx}_DISS_CoreMat", cfg["coreHex"])

    if cfg["hasCoat"]:
        # Hollow outer coating caps crack open cleanly + inner shrinking core
        coat_top, coat_bot = acr.build_hollow_coating_caps(spec, col, tab_mats[0])
        coat_top.name = f"{pfx}_DISS_COAT_TOP"
        coat_bot.name = f"{pfx}_DISS_COAT_BOT"
        coat_top.parent = root
        coat_bot.parent = root

        core_mesh = ctm.build_tablet_mesh(f"{pfx}_DISS_CoreM", spec, 0.90)
        core_obj = bpy.data.objects.new(f"{pfx}_DISS_MATRIX_CORE", core_mesh)
        core_obj.data.materials.append(core_mat)
        core_obj.parent = root
        ctm.link_to_collection(core_obj, col)
    else:
        coat_top, coat_bot = None, None
        core_mesh = ctm.build_tablet_mesh(f"{pfx}_DISS_CoreM", spec, 1.04)
        ca.assign_tablet_materials(core_mesh, tab_mats, spec["is_bilayer"])
        core_obj = bpy.data.objects.new(f"{pfx}_DISS_MATRIX_CORE", core_mesh)
        core_obj.parent = root
        ctm.link_to_collection(core_obj, col)

    # Disintegrating Granule Particles (14 octahedral matrix grains)
    granules = []
    for i in range(14):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.095, location=(0, 0, 0))
        gr = bpy.context.active_object
        gr.name = f"{pfx}_DISS_GRANULE_{i:02d}"
        gr.data.materials.append(core_mat)
        gr.parent = root
        ctm.link_to_collection(gr, col)
        granules.append(gr)

    # Released Active Ingredient Molecular Tracers (18 glowing hex wafers in 2 API colors)
    api_mats = [
        acr.make_emissive_mat(f"{pfx}_DISS_API_Mat0", cfg["apiColors"][0], roughness=0.20, metallic=0.2, emit_strength=1.4),
        acr.make_emissive_mat(f"{pfx}_DISS_API_Mat1", cfg["apiColors"][1], roughness=0.20, metallic=0.2, emit_strength=1.4),
    ]
    api_wafers = []
    for i in range(18):
        wf = acr.build_beveled_hex_wafer(f"{pfx}_DISS_API_MOLECULE_{i:02d}", 0.095, 0.055, col, api_mats[i % 2])
        wf.parent = root
        api_wafers.append(wf)

    # ── KEYFRAME CHOREOGRAPHY (Frames 1–360) ─────────────────────────────────
    ca.key_transform(lbl, 1, loc=(0, 0, 1.88), scale=1.0)
    ca.key_transform(lbl, 360, loc=(0, 0, 1.88), scale=1.0)

    # Vessel gentle framing
    ca.key_transform(vessel, 1, loc=(0, 0, -0.10), scale=1.0)
    ca.key_transform(vessel, 360, loc=(0, 0, -0.10), scale=1.0)
    ca.key_transform(meniscus, 1, loc=(0, 0, 1.05), scale=1.0)
    ca.key_transform(meniscus, 180, loc=(0, 0, 1.12), scale=1.02)
    ca.key_transform(meniscus, 360, loc=(0, 0, 1.05), scale=1.0)
    ca.apply_auto_bezier_interpolation(meniscus.animation_data)

    # Phase 1: Immersed Tablet & Coating Hydration/Peel (f=1..145)
    if coat_top and coat_bot:
        for obj_c, sign in ((coat_top, 1.0), (coat_bot, -1.0)):
            ca.key_transform(obj_c, 1, loc=(0, 0, 0.65), rot_deg=(24, 0, 0), scale=1.05)
            ca.key_transform(obj_c, 42, loc=(0, 0, 0.0), rot_deg=(20, 0, 60), scale=1.05)
            ca.key_transform(obj_c, 78, loc=(0, 0, sign * 0.06), rot_deg=(22, 6 * sign, 110), scale=1.08)
            ca.key_transform(obj_c, 128, loc=(sign * 0.55, 0.15 * sign, sign * 0.68), rot_deg=(35, 32 * sign, 180), scale=0.65)
            ca.key_transform(obj_c, 152, loc=(sign * 0.85, 0.2 * sign, sign * 0.92), rot_deg=(45, 50 * sign, 210), scale=0.0001)
            ca.key_transform(obj_c, 360, scale=0.0001)
            ca.apply_auto_bezier_interpolation(obj_c.animation_data)

        ca.key_transform(core_obj, 1, loc=(0, 0, 0.65), rot_deg=(24, 0, 0), scale=1.0)
        ca.key_transform(core_obj, 42, loc=(0, 0, 0.0), rot_deg=(20, 0, 60), scale=1.0)
        ca.key_transform(core_obj, 110, loc=(0, 0, 0.0), rot_deg=(24, 0, 150), scale=1.04)
        ca.key_transform(core_obj, 185, loc=(0, 0, -0.05), rot_deg=(26, 0, 270), scale=0.58)
        ca.key_transform(core_obj, 225, loc=(0, 0, -0.10), rot_deg=(28, 0, 340), scale=0.0001)
        ca.key_transform(core_obj, 360, scale=0.0001)
    else:
        # Uncoated Dispersible / Bilayer: Drops directly into fluid & swells/erodes immediately (faster onset!)
        ca.key_transform(core_obj, 1, loc=(0, 0, 0.72), rot_deg=(22, 0, 0), scale=1.0)
        ca.key_transform(core_obj, 36, loc=(0, 0, 0.0), rot_deg=(22, 0, 55), scale=1.0)
        ca.key_transform(core_obj, 82, loc=(0, 0, -0.02), rot_deg=(24, 0, 130), scale=1.10)
        ca.key_transform(core_obj, 165, loc=(0, 0, -0.08), rot_deg=(26, 0, 240), scale=0.52)
        ca.key_transform(core_obj, 205, loc=(0, 0, -0.12), rot_deg=(28, 0, 320), scale=0.0001)
        ca.key_transform(core_obj, 360, scale=0.0001)
    ca.apply_auto_bezier_interpolation(core_obj.animation_data)

    # Phase 2: Granular Matrix Disintegration Burst (f=95..275)
    for i, gr in enumerate(granules):
        ang = (i / 14.0) * math.pi * 2.0
        elev = ((i % 5) - 2) * 0.22
        r_mid = 0.72 + (i % 3) * 0.22
        r_far = 1.32 + (i % 3) * 0.14
        start_f = 95 if not cfg["hasCoat"] else 115
        ca.key_transform(gr, 1, loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(gr, start_f, loc=(0.15 * math.cos(ang), 0.15 * math.sin(ang), elev * 0.2), scale=0.0001)
        ca.key_transform(gr, start_f + 35, loc=(r_mid * math.cos(ang), r_mid * math.sin(ang), elev), rot_deg=(60, 120, 45), scale=1.05)
        ca.key_transform(gr, start_f + 95, loc=(r_far * math.cos(ang + 0.7), r_far * math.sin(ang + 0.7), elev * 1.4 - 0.18), rot_deg=(180, 240, 140), scale=0.72)
        ca.key_transform(gr, start_f + 135, loc=(r_far * math.cos(ang + 1.0), r_far * math.sin(ang + 1.0), elev * 1.6 - 0.25), scale=0.0001)
        ca.key_transform(gr, 360, scale=0.0001)
        ca.apply_auto_bezier_interpolation(gr.animation_data)

    # Phase 3: Active Molecular Drug-Release Swirling Diffusion (f=160..360)
    for i, wf in enumerate(api_wafers):
        ang0 = (i / 18.0) * math.pi * 2.0
        z_off = ((i % 6) - 2.5) * 0.26
        r1 = 0.65 + (i % 3) * 0.18
        r2 = 1.38 + (i % 4) * 0.10
        ca.key_transform(wf, 1, loc=(0, 0, 0), scale=0.0001)
        ca.key_transform(wf, 155, loc=(0.22 * math.cos(ang0), 0.22 * math.sin(ang0), z_off * 0.3), scale=0.0001)
        ca.key_transform(wf, 195, loc=(r1 * math.cos(ang0 + 0.5), r1 * math.sin(ang0 + 0.5), z_off), rot_deg=(45, 80, 60), scale=1.05)
        ca.key_transform(wf, 275, loc=(r2 * math.cos(ang0 + 1.8), r2 * math.sin(ang0 + 1.8), z_off * 1.35 + 0.12), rot_deg=(160, 210, 180), scale=1.12)
        ca.key_transform(wf, 360, loc=(r2 * math.cos(ang0 + 3.1), r2 * math.sin(ang0 + 3.1), z_off * 1.2), rot_deg=(280, 320, 310), scale=1.05)
        ca.apply_auto_bezier_interpolation(wf.animation_data)

    ca.key_transform(cam_target, 1, loc=(0, 0, 0.15))
    ca.key_transform(cam_target, 180, loc=(0, 0, 0.05))
    ca.key_transform(cam_target, 360, loc=(0, 0, 0.10))
    ca.key_transform(cam, 1, loc=(0.35, -5.20, 1.30))
    ca.key_transform(cam, 120, loc=(-0.55, -4.45, 1.05))
    ca.key_transform(cam, 240, loc=(0.70, -5.30, 1.35))
    ca.key_transform(cam, 360, loc=(0.20, -5.40, 1.25))
    ca.apply_auto_bezier_interpolation(cam.animation_data)

    cga.set_markers([
        (1,   "1. Oral Hydration Immersion"),
        (60,  "2. Coating Breakdown" if cfg["hasCoat"] else "2. Uncoated Matrix Wetting"),
        (125, "3. Granule Disintegration"),
        (200, "4. Active Drug Dissolution"),
        (300, "5. Solution Diffusion Dispersion"),
    ])

    fname = cfg["folder"]
    cga.save_and_export(
        col,
        os.path.join(blend_dir, f"{fname}_DissolutionRelease.blend"),
        os.path.join(glb_dir, f"{fname}_DissolutionRelease.glb"),
    )


# ── PART B: VIRTUAL PHARMACEUTICAL LABORATORY (6 INTERACTIVE STATIONS) ───────
def build_virtual_pharmaceutical_lab():
    v_blend = os.path.join(GALLERY_ROOT, "Virtual_Lab", "Blender")
    v_glb = os.path.join(GALLERY_ROOT, "Virtual_Lab", "GLB")
    os.makedirs(v_blend, exist_ok=True)
    os.makedirs(v_glb, exist_ok=True)

    ctm.clear_scene()
    _, cam, cam_target, spot, rim, fill, bg = acr.setup_dramatic_stage(ground_z=-0.02)
    cga.configure_eevee(1, 240)
    cam.data.dof.use_dof = False
    spot.data.energy = 2600
    fill.data.energy = 1200

    col = ctm.get_or_create_collection("VIRTUAL_PHARM_LAB")

    steel = make_metal_mat("VLab_Steel", 0xDCE6F2, roughness=0.22, metallic=0.78)
    chrome = make_metal_mat("VLab_Chrome", 0xF8FAFC, roughness=0.14, metallic=0.88)
    dark = make_metal_mat("VLab_DarkBench", 0x1E293B, roughness=0.45, metallic=0.45)
    teal = acr.make_emissive_mat("VLab_TealAccent", 0x14B8A6, roughness=0.25, metallic=0.3, emit_strength=0.6)
    cyan_glow = acr.make_emissive_mat("VLab_CyanLaser", 0x22D3EE, roughness=0.15, metallic=0.1, emit_strength=1.8, alpha=0.65)
    amber_mist = acr.make_emissive_mat("VLab_MistGlow", 0xF59E0B, roughness=0.25, metallic=0.1, emit_strength=1.2, alpha=0.50)
    glass = acr.make_xray_hologram_mat("VLab_Glass", 0x93C5FD, alpha=0.26)

    def make_bench(name, x_pos):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_pos, 0.0, 0.25))
        b = bpy.context.active_object
        b.name = name
        b.scale = (1.55, 1.30, 0.50)
        bpy.context.view_layer.objects.active = b
        bpy.ops.object.transform_apply(scale=True)
        b.data.materials.append(dark)
        ctm.link_to_collection(b, col)
        return b

    # Station 1: Powder Mixing Equipment (x = -5.0)
    s1 = ca.create_empty("Station_1_Mixing", col, (-5.0, 0.0, 0.0))
    make_bench("S1_Pedestal", -5.0).parent = s1
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.42, depth=0.90, location=(0, 0, 1.05))
    vblender = bpy.context.active_object
    vblender.name = "S1_VBlender_Drum"
    smooth_obj(vblender)
    vblender.data.materials.append(steel)
    vblender.parent = s1
    ctm.link_to_collection(vblender, col)
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.44, depth=0.22, location=(0, 0, 0))
    vwin = bpy.context.active_object
    vwin.name = "S1_ViewWindow"
    vwin.data.materials.append(glass)
    vwin.parent = vblender
    ctm.link_to_collection(vwin, col)
    ca.key_transform(vblender, 1, loc=(0, 0, 1.05), rot_deg=(28, 0, 0))
    ca.key_transform(vblender, 120, loc=(0, 0, 1.05), rot_deg=(28, 180, 180))
    ca.key_transform(vblender, 240, loc=(0, 0, 1.05), rot_deg=(28, 360, 360))

    # Station 2: Rotary Tablet Compression Machine (x = -3.0)
    s2 = ca.create_empty("Station_2_Compression", col, (-3.0, 0.0, 0.0))
    make_bench("S2_Pedestal", -3.0).parent = s2
    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=0.62, depth=0.14, location=(0, 0, 0.65))
    turret = bpy.context.active_object
    turret.name = "S2_Die_Turret"
    smooth_obj(turret)
    turret.data.materials.append(steel)
    turret.parent = s2
    ctm.link_to_collection(turret, col)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.22, depth=0.58, location=(0, 0, 1.25))
    punch = bpy.context.active_object
    punch.name = "S2_Upper_Punch"
    smooth_obj(punch)
    punch.data.materials.append(chrome)
    punch.parent = s2
    ctm.link_to_collection(punch, col)
    for fr, pz in ((1, 1.26), (60, 0.94), (120, 1.26), (180, 0.94), (240, 1.26)):
        ca.key_transform(punch, fr, loc=(0, 0, pz))
    ca.apply_auto_bezier_interpolation(punch.animation_data)
    ca.key_transform(turret, 1, rot_deg=(0, 0, 0))
    ca.key_transform(turret, 240, rot_deg=(0, 0, 360))

    # Station 3: Coating Machine (x = -1.0)
    s3 = ca.create_empty("Station_3_Coating", col, (-1.0, 0.0, 0.0))
    make_bench("S3_Pedestal", -1.0).parent = s3
    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=0.54, depth=0.65, location=(0, 0, 1.02))
    pan = bpy.context.active_object
    pan.name = "S3_Coating_Pan"
    smooth_obj(pan)
    pan.data.materials.append(steel)
    pan.parent = s3
    ctm.link_to_collection(pan, col)
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.24, radius2=0.04, depth=0.45, location=(0, -0.35, 1.18))
    spray = bpy.context.active_object
    spray.name = "S3_Atomizer_Mist"
    spray.rotation_euler = (math.radians(-48), 0, 0)
    spray.data.materials.append(amber_mist)
    spray.parent = s3
    ctm.link_to_collection(spray, col)
    ca.key_transform(pan, 1, loc=(0, 0, 1.02), rot_deg=(58, 0, 0))
    ca.key_transform(pan, 240, loc=(0, 0, 1.02), rot_deg=(58, 0, 720))

    # Station 4: Blister Packaging Equipment (x = +1.0)
    s4 = ca.create_empty("Station_4_Packaging", col, (1.0, 0.0, 0.0))
    make_bench("S4_Pedestal", 1.0).parent = s4
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.24, depth=0.72, location=(0, 0, 1.25))
    reel = bpy.context.active_object
    reel.name = "S4_Foil_Spool"
    reel.rotation_euler = (0, math.radians(90), 0)
    smooth_obj(reel)
    reel.data.materials.append(chrome)
    reel.parent = s4
    ctm.link_to_collection(reel, col)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.62))
    strip_demo = bpy.context.active_object
    strip_demo.name = "S4_Thermoform_Web"
    strip_demo.scale = (1.15, 0.62, 0.05)
    bpy.context.view_layer.objects.active = strip_demo
    bpy.ops.object.transform_apply(scale=True)
    strip_demo.data.materials.append(teal)
    strip_demo.parent = s4
    ctm.link_to_collection(strip_demo, col)
    ca.key_transform(reel, 1, loc=(0, 0, 1.25), rot_deg=(0, 90, 0))
    ca.key_transform(reel, 240, loc=(0, 0, 1.25), rot_deg=(360, 90, 0))

    # Station 5: Optical Quality Inspection System (x = +3.0)
    s5 = ca.create_empty("Station_5_QualityInspection", col, (3.0, 0.0, 0.0))
    make_bench("S5_Pedestal", 3.0).parent = s5
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 1.32))
    vision_cam = bpy.context.active_object
    vision_cam.name = "S5_Vision_Head"
    vision_cam.scale = (0.42, 0.42, 0.24)
    bpy.context.view_layer.objects.active = vision_cam
    bpy.ops.object.transform_apply(scale=True)
    vision_cam.data.materials.append(chrome)
    vision_cam.parent = s5
    ctm.link_to_collection(vision_cam, col)
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.52, radius2=0.05, depth=0.68, location=(0, 0, 0.92))
    qc_laser = bpy.context.active_object
    qc_laser.name = "S5_QC_Laser_Beam"
    qc_laser.data.materials.append(cyan_glow)
    qc_laser.parent = s5
    ctm.link_to_collection(qc_laser, col)
    for fr, lx in ((1, -0.25), (120, 0.25), (240, -0.25)):
        ca.key_transform(qc_laser, fr, loc=(lx, 0, 0.92))
    ca.apply_auto_bezier_interpolation(qc_laser.animation_data)

    # Station 6: Microscopic Examination Bench (x = +5.0)
    s6 = ca.create_empty("Station_6_Microscopy", col, (5.0, 0.0, 0.0))
    make_bench("S6_Pedestal", 5.0).parent = s6
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.09, depth=0.95, location=(0, 0.24, 1.02))
    arm = bpy.context.active_object
    arm.name = "S6_Microscope_Arm"
    smooth_obj(arm)
    arm.data.materials.append(steel)
    arm.parent = s6
    ctm.link_to_collection(arm, col)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.14, depth=0.55, location=(0, 0.0, 1.38))
    tube = bpy.context.active_object
    tube.name = "S6_Optical_Tube"
    tube.rotation_euler = (math.radians(22), 0, 0)
    smooth_obj(tube)
    tube.data.materials.append(chrome)
    tube.parent = s6
    ctm.link_to_collection(tube, col)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.04, 0.72))
    slide_stage = bpy.context.active_object
    slide_stage.name = "S6_Specimen_Stage"
    slide_stage.scale = (0.58, 0.48, 0.05)
    bpy.context.view_layer.objects.active = slide_stage
    bpy.ops.object.transform_apply(scale=True)
    slide_stage.data.materials.append(teal)
    slide_stage.parent = s6
    ctm.link_to_collection(slide_stage, col)
    for fr, sy in ((1, -0.04), (120, 0.06), (240, -0.04)):
        ca.key_transform(slide_stage, fr, loc=(0, sy, 0.72))

    # Camera Overview
    ca.key_transform(cam_target, 1, loc=(0.0, 0.0, 0.55))
    ca.key_transform(cam, 1, loc=(0.0, -10.5, 4.4))
    ca.key_transform(cam, 240, loc=(0.0, -10.5, 4.4))

    cga.set_markers([
        (1,   "Station 1-6 Continuous Lab Loop"),
        (120, "Mid-Cycle Inspection & Pressing"),
    ])

    cga.save_and_export(
        col,
        os.path.join(v_blend, "Virtual_Pharm_Lab.blend"),
        os.path.join(v_glb, "Virtual_Pharm_Lab.glb"),
    )


def main():
    print("\n" + "=" * 78)
    print("Blender 5.2 — Building 5 Dissolution Animations & Virtual Lab 3D Scene")
    print("=" * 78)
    for k in ("acemiz", "meftal", "melecobalamine", "montair", "zincovit"):
        build_dissolution_release(k)
    build_virtual_pharmaceutical_lab()
    print("\nALL DISSOLUTION ANIMATIONS & VIRTUAL PHARMACEUTICAL LAB EXPORTED!\n")


if __name__ == "__main__":
    main()
