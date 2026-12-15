"""
Blender Python Script — Independent 3D Medicine Tablets & Blister Strips Generator
Compatible with Blender 4.x / 5.2 LTS

Creates five visually distinct, independently modelled medicines, organized into
separate Blender Collections:
  - ACEMIZ          (ACEMIZ_TABLET, ACEMIZ_STRIP_FRONT, ACEMIZ_STRIP_BACK)
  - MEFTAL_250_DT   (MEFTAL_TABLET, MEFTAL_STRIP_FRONT, MEFTAL_STRIP_BACK)
  - MELECOBALAMINE  (MELECOBALAMINE_TABLET, MELECOBALAMINE_STRIP_FRONT, MELECOBALAMINE_STRIP_BACK)
  - MONTAIR         (MONTAIR_TABLET, MONTAIR_STRIP_FRONT, MONTAIR_STRIP_BACK)
  - ZINCOVIT        (ZINCOVIT_TABLET, ZINCOVIT_STRIP_FRONT, ZINCOVIT_STRIP_BACK)

Exports per-medicine GLBs in Frontend/models/:
  - Acemiz.glb, Meftal_250_DT.glb, Melecobalamine.glb, Montair.glb, Zincovit.glb
  (plus legacy *_tablet.glb / *_strip.glb / tablet.glb / strip.glb for compatibility)
"""

import math
import os
import bpy
import bmesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "Frontend", "models"))
TEX_DIR    = os.path.join(SCRIPT_DIR, "textures")
os.makedirs(MODELS_DIR, exist_ok=True)


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgb(hex_val):
    r = ((hex_val >> 16) & 255) / 255.0
    g = ((hex_val >> 8) & 255) / 255.0
    b = (hex_val & 255) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b))


# Independent specifications for all 5 medicines (no shared Acemiz geometry/material)
MEDICINES = {
    "acemiz": {
        "label": "Acemiz",
        "collection": "ACEMIZ",
        "prefix": "ACEMIZ",
        "glb_name": "Acemiz.glb",
        "tablet_hex": 0xF39221,
        "tablet_hex2": 0xE67E16,
        "is_bilayer": False,
        "shape": "oblong-sleek",
        # Sleek capsule-shaped film-coated oblong
        "geom": dict(length=2.04, width=0.84, thickness=0.56, band_h=0.16, dome_drop=0.06, edge_s=0.84, arc_segs=28, line_segs=12),
        "surface": "film-coated",
        "cols": 5, "rows": 2, "pattern": "grid", "is_alu_alu": False,
        "foil_hex": 0xD4DCE5, "bubble_hex": 0xF4F9FF,
        "front_tex": "acemiz_front.png", "back_tex": "acemiz_back.png",
    },
    "meftal": {
        "label": "Meftal 250 DT",
        "collection": "MEFTAL_250_DT",
        "prefix": "MEFTAL",
        "glb_name": "Meftal_250_DT.glb",
        "tablet_hex": 0xF6E27A,
        "tablet_hex2": 0xE8CF58,
        "is_bilayer": False,
        "shape": "oblong-dt",
        # Shorter, broader, flatter-crowned compressed dispersible oblong
        "geom": dict(length=1.82, width=0.96, thickness=0.48, band_h=0.18, dome_drop=0.04, edge_s=0.88, arc_segs=22, line_segs=8),
        "surface": "slightly-glossy",
        "cols": 3, "rows": 4, "pattern": "4-2-4", "is_alu_alu": False,
        "foil_hex": 0xCFD6DF, "bubble_hex": 0xFFFCEE,
        "front_tex": "meftal_front.png", "back_tex": "meftal_back.png",
    },
    "melecobalamine": {
        "label": "Melecobalamine",
        "collection": "MELECOBALAMINE",
        "prefix": "MELECOBALAMINE",
        "glb_name": "Melecobalamine.glb",
        "tablet_hex": 0x8E1022,
        "tablet_hex2": 0x6A0917,
        "is_bilayer": False,
        "shape": "soft-oval",
        # Plump soft-oval high-dome glossy film/sugar-coated tablet
        "geom": dict(length=1.38, width=1.18, thickness=0.66, band_h=0.14, dome_drop=0.14, edge_s=0.72, arc_segs=24, line_segs=6),
        "surface": "glossy-film",
        "cols": 5, "rows": 3, "pattern": "grid", "is_alu_alu": False,
        "foil_hex": 0x831124, "bubble_hex": 0xFFF0F2,
        "front_tex": "melecobalamine_front.png", "back_tex": "melecobalamine_back.png",
    },
    "montair": {
        "label": "Montair",
        "collection": "MONTAIR",
        "prefix": "MONTAIR",
        "glb_name": "Montair.glb",
        "tablet_hex": 0xF3B7B2,   # Top layer: light pink/peach
        "tablet_hex2": 0xF6F2EA,  # Bottom layer: white to off-white
        "is_bilayer": True,
        "shape": "round-bilayer",
        # Round biconvex bilayered uncoated tablet
        "geom": dict(length=1.26, width=1.26, thickness=0.54, band_h=0.18, dome_drop=0.065, edge_s=0.84, arc_segs=32, line_segs=0),
        "surface": "smooth",
        "cols": 5, "rows": 3, "pattern": "grid", "is_alu_alu": True,
        "foil_hex": 0xD4DCE4, "bubble_hex": 0xD4DCE4,
        "front_tex": "montair_front.png", "back_tex": "montair_back.png",
    },
    "zincovit": {
        "label": "Zincovit",
        "collection": "ZINCOVIT",
        "prefix": "ZINCOVIT",
        "glb_name": "Zincovit.glb",
        "tablet_hex": 0x1A5E34,
        "tablet_hex2": 0x134A28,
        "is_bilayer": False,
        "shape": "round-coated",
        # Round high-domed dark green glossy film/sugar-coated tablet
        "geom": dict(length=1.30, width=1.30, thickness=0.62, band_h=0.14, dome_drop=0.10, edge_s=0.78, arc_segs=36, line_segs=0),
        "surface": "glossy-film",
        "cols": 5, "rows": 3, "pattern": "grid", "is_alu_alu": True,
        "foil_hex": 0xD4DCE4, "bubble_hex": 0xD4DCE4,
        "front_tex": "zincovit_front.png", "back_tex": "zincovit_back.png",
    },
}

SAMPLE_SPEC = {
    "label": "Sample",
    "collection": "SAMPLE",
    "prefix": "SAMPLE",
    "glb_name": "tablet.glb",
    "tablet_hex": 0xCBD5E1,
    "tablet_hex2": 0xB8C4D4,
    "is_bilayer": False,
    "shape": "oblong-sample",
    "geom": dict(length=1.80, width=0.90, thickness=0.52, band_h=0.16, dome_drop=0.05, edge_s=0.84, arc_segs=20, line_segs=6),
    "surface": "smooth",
    "cols": 5, "rows": 2, "pattern": "grid", "is_alu_alu": False,
    "foil_hex": 0xCFD6DF, "bubble_hex": 0xEEF6FF,
    "front_tex": "sample_front.png", "back_tex": "sample_back.png",
}


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for col in (bpy.data.materials, bpy.data.meshes, bpy.data.images):
        for item in list(col):
            try:
                col.remove(item)
            except Exception:
                pass


def get_or_create_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def load_image(filename, colorspace="sRGB"):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_tablet_material(name, hex_col, surface="film-coated"):
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear_rgb(hex_col), 1.0)
    bsdf.inputs["Metallic"].default_value = 0.02

    if surface == "glossy-film":
        bsdf.inputs["Roughness"].default_value = 0.14
        coat, coat_r = 0.92, 0.08
    elif surface == "film-coated":
        bsdf.inputs["Roughness"].default_value = 0.22
        coat, coat_r = 0.72, 0.16
    elif surface == "slightly-glossy":
        bsdf.inputs["Roughness"].default_value = 0.25
        coat, coat_r = 0.48, 0.20
    else:
        bsdf.inputs["Roughness"].default_value = 0.34
        coat, coat_r = 0.20, 0.30

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_r
    return mat


def make_foil_material(name, base_hex=0xD4DCE4, tex_file=None, bump_file="knurl_bump.png",
                       metallic=0.84, roughness=0.24, bump_dist=0.008):
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if tex_file:
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = load_image(tex_file, "sRGB")
        tex_node.extension = 'CLIP'
        uv_node = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(uv_node.outputs["UV"], tex_node.inputs["Vector"])
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*hex_to_linear_rgb(base_hex), 1.0)

    if bump_file and os.path.exists(os.path.join(TEX_DIR, bump_file)):
        b_tex = nt.nodes.new("ShaderNodeTexImage")
        b_tex.image = load_image(bump_file, "Non-Color")
        uv_b = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (4.0, 4.0, 1.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(uv_b.outputs["UV"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], b_tex.inputs["Vector"])
        nt.links.new(b_tex.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_plastic_dome_material(name, bubble_hex=0xF4F9FF, alpha=0.16):
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*hex_to_linear_rgb(bubble_hex), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Metallic"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.49
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    try:
        mat.blend_method = 'BLEND'
    except Exception:
        pass
    return mat


# ── Procedural BMesh Geometry Builders ────────────────────────────────────────
def stadium_perimeter(length, width, arc_segs=24, line_segs=10):
    r = width * 0.5
    hs = max(0.0, (length - width) * 0.5)
    pts = []
    for i in range(arc_segs + 1):
        ang = -math.pi * 0.5 + (i / arc_segs) * math.pi
        pts.append((hs + r * math.cos(ang), r * math.sin(ang), hs))
    if hs > 1e-5 and line_segs > 0:
        for i in range(1, line_segs):
            px = hs - (i / line_segs) * (2.0 * hs)
            pts.append((px, r, px))
    for i in range(arc_segs + 1):
        ang = math.pi * 0.5 + (i / arc_segs) * math.pi
        pts.append((-hs + r * math.cos(ang), r * math.sin(ang), -hs))
    if hs > 1e-5 and line_segs > 0:
        for i in range(1, line_segs):
            px = -hs + (i / line_segs) * (2.0 * hs)
            pts.append((px, -r, px))
    return pts


def build_tablet_mesh(name, spec, scale=1.0):
    g = spec["geom"]
    length = g["length"] * scale
    width = g["width"] * scale
    thickness = g["thickness"] * scale
    band_h = g["band_h"] * scale
    dome_drop = g["dome_drop"] * scale
    edge_s = g["edge_s"]

    perim = stadium_perimeter(length, width, g["arc_segs"], g["line_segs"])
    nP = len(perim)

    half_t = thickness * 0.5
    band_half = band_h * 0.5
    bevel_base_z = half_t - dome_drop

    profile = []
    for i in range(7):
        u = i / 6.0
        profile.append((edge_s * u, half_t - dome_drop * (u * u)))
    for i in range(1, 7):
        phi = (math.pi * 0.5) * (1.0 - i / 6.0)
        s = edge_s + (1.0 - edge_s) * math.cos(phi)
        z = band_half + (bevel_base_z - band_half) * math.sin(phi)
        profile.append((s, z))
    profile.append((1.0, 0.0))
    profile.append((1.0, -band_half))
    for i in range(1, 7):
        phi = (math.pi * 0.5) * (i / 6.0)
        s = edge_s + (1.0 - edge_s) * math.cos(phi)
        z = -band_half - (bevel_base_z - band_half) * math.sin(phi)
        profile.append((s, z))
    for i in range(1, 7):
        u = 1.0 - i / 6.0
        profile.append((edge_s * u, -(half_t - dome_drop * (u * u))))

    nR = len(profile)
    verts = []
    for s, z in profile:
        for px, py, sx in perim:
            vx = sx + s * (px - sx)
            vy = s * py
            verts.append((vx, vy, z))

    faces = []
    for r_idx in range(nR - 1):
        for p_idx in range(nP):
            next_p = (p_idx + 1) % nP
            a = r_idx * nP + p_idx
            b = r_idx * nP + next_p
            c = (r_idx + 1) * nP + p_idx
            d = (r_idx + 1) * nP + next_p
            faces.append((a, c, d, b))

    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    for p in mesh.polygons:
        p.use_smooth = True
    mesh.update()
    return mesh


def build_blister_dome_mesh(name, length, width, height, arc_segs=24, line_segs=10):
    perim = stadium_perimeter(length, width, arc_segs, line_segs)
    nP = len(perim)

    profile = [(1.13, 0.004), (1.00, 0.004)]
    for i in range(1, 13):
        theta = (i / 12.0) * (math.pi * 0.5)
        profile.append((math.cos(theta), math.sin(theta) * height))

    nR = len(profile)
    verts = []
    for s, d in profile:
        for px, py, sx in perim:
            vx = sx + s * (px - sx)
            vz = s * py
            verts.append((vx, -d, vz))

    faces = []
    for r_idx in range(nR - 1):
        for p_idx in range(nP):
            next_p = (p_idx + 1) % nP
            a = r_idx * nP + p_idx
            b = r_idx * nP + next_p
            c = (r_idx + 1) * nP + p_idx
            d = (r_idx + 1) * nP + next_p
            faces.append((a, b, d, c))

    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    for p in mesh.polygons:
        p.use_smooth = True
    mesh.update()
    return mesh


def rounded_rect_points(w, h, r, segs=8):
    hw, hh = w * 0.5, h * 0.5
    corners = [
        (hw - r, -hh + r, -math.pi * 0.5, 0.0),
        (hw - r,  hh - r,  0.0, math.pi * 0.5),
        (-hw + r, hh - r,  math.pi * 0.5, math.pi),
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def build_rounded_foil_plate(name, w, h, thickness, corner_r):
    pts = rounded_rect_points(w, h, corner_r, 8)
    n = len(pts)
    hy = thickness * 0.5
    verts = [(px, -hy, pz) for (px, pz) in pts] + [(px, hy, pz) for (px, pz) in pts]
    faces = []
    for i in range(n):
        ni = (i + 1) % n
        faces.append((i, ni, n + ni, n + i))
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range(n, 2 * n)))

    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def build_uv_face_plate(name, face_w, face_h, corner_r, y_pos, flip_u=False):
    pts = rounded_rect_points(face_w, face_h, corner_r, 8)
    n = len(pts)
    verts = [(0.0, y_pos, 0.0)] + [(px, y_pos, pz) for (px, pz) in pts]
    faces = []
    for i in range(1, n + 1):
        ni = (i % n) + 1
        faces.append((0, ni, i) if flip_u else (0, i, ni))

    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)

    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v = mesh.vertices[mesh.loops[loop_idx].vertex_index]
            u_val = 0.5 - (v.co.x / face_w) if flip_u else (v.co.x / face_w) + 0.5
            v_val = (v.co.z / face_h) + 0.5
            uv_layer.data[loop_idx].uv = (u_val, v_val)

    mesh.update()
    return mesh


def join_objects_as(target_name, obj_list, col):
    """Join list of Blender objects cleanly into a single named mesh object inside col."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in obj_list:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_list[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = target_name
    joined.data.name = target_name + "_mesh"
    link_to_collection(joined, col)
    return joined


# ── Medicine Collection Builder ───────────────────────────────────────────────
def create_individual_tablet_obj(obj_name, spec, col, scale=1.08, location=(0, 0, 0)):
    mesh = build_tablet_mesh(obj_name, spec, scale)
    obj = bpy.data.objects.new(obj_name, mesh)
    obj.location = location
    link_to_collection(obj, col)

    pfx = spec["prefix"]
    if spec["is_bilayer"]:
        mat_top = make_tablet_material(f"{pfx}_TopLayer_Mat", spec["tablet_hex"], spec["surface"])
        mat_bot = make_tablet_material(f"{pfx}_BotLayer_Mat", spec["tablet_hex2"], spec["surface"])
        obj.data.materials.append(mat_top)
        obj.data.materials.append(mat_bot)
        for poly in obj.data.polygons:
            poly.material_index = 0 if poly.center.z >= 0.0 else 1
    else:
        mat = make_tablet_material(f"{pfx}_Tablet_Mat", spec["tablet_hex"], spec["surface"])
        obj.data.materials.append(mat)

    return obj


def build_medicine_collection(key, spec, base_x=0.0):
    """
    Creates the medicine's dedicated Blender Collection containing exactly 3 objects:
      - <PREFIX>_TABLET
      - <PREFIX>_STRIP_FRONT
      - <PREFIX>_STRIP_BACK
    """
    col = get_or_create_collection(spec["collection"])
    pfx = spec["prefix"]

    # 1. Individual Tablet (distinct mesh & material per medicine)
    tab_obj = create_individual_tablet_obj(f"{pfx}_TABLET", spec, col, scale=1.08, location=(base_x, 0.0, 0.0))

    # Strip spacing based on medicine shape & count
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

    tab_len   = g["length"] * tab_scale
    tab_wid   = g["width"] * tab_scale
    tab_thick = g["thickness"] * tab_scale
    total_w   = (cols - 1) * sp_x
    total_h   = (rows - 1) * sp_y
    foil_thick = 0.042
    corner_r = 0.24

    face_w, face_h = foil_w - 0.06, foil_h - 0.06
    face_r = max(0.08, corner_r - 0.03)
    is_melecob = (key == "melecobalamine")

    # 2. Front strip assembly -> joined into <PREFIX>_STRIP_FRONT
    front_parts = []

    base_mat = make_foil_material(
        f"{pfx}_BaseFoil_Mat",
        base_hex=spec["foil_hex"],
        metallic=0.50 if is_melecob else 0.86,
        roughness=0.28 if is_melecob else 0.24,
    )
    foil_obj = bpy.data.objects.new(
        f"{pfx}_FoilBody_tmp",
        build_rounded_foil_plate(f"{pfx}_FoilBody_tmp", foil_w, foil_h, foil_thick, corner_r),
    )
    foil_obj.data.materials.append(base_mat)
    link_to_collection(foil_obj, col)
    front_parts.append(foil_obj)

    front_mat = make_foil_material(
        f"{pfx}_FrontFoil_Mat",
        tex_file=spec["front_tex"],
        metallic=0.45 if is_melecob else 0.85,
        roughness=0.28 if is_melecob else 0.22,
    )
    front_face = bpy.data.objects.new(
        f"{pfx}_FrontFace_tmp",
        build_uv_face_plate(f"{pfx}_FrontFace_tmp", face_w, face_h, face_r, -(foil_thick * 0.5 + 0.005), flip_u=False),
    )
    front_face.data.materials.append(front_mat)
    link_to_collection(front_face, col)
    front_parts.append(front_face)

    # Blister dome material (opaque silver for Alu-Alu, transparent plastic otherwise)
    if spec["is_alu_alu"]:
        dome_mat = make_foil_material(
            f"{pfx}_AluDome_Mat",
            base_hex=spec["foil_hex"],
            metallic=0.88,
            roughness=0.22,
        )
    else:
        dome_mat = make_plastic_dome_material(
            f"{pfx}_PlasticDome_Mat",
            bubble_hex=spec["bubble_hex"],
            alpha=0.14 if is_melecob else 0.16,
        )

    pocket_len = tab_len + 0.22
    pocket_wid = tab_wid + 0.22
    pocket_h   = tab_thick + 0.14
    front_y    = -(foil_thick * 0.5 + 0.006)
    tab_half_h = tab_thick * 0.5

    pocket_count = 0
    for r in range(rows):
        for c in range(cols):
            if spec["pattern"] == "4-2-4" and c == 1 and r in (1, 2):
                continue
            x = -total_w * 0.5 + c * sp_x
            z = -total_h * 0.5 + r * sp_y

            if not spec["is_alu_alu"]:
                ptab = create_individual_tablet_obj(
                    f"{pfx}_PocketTab_{pocket_count}",
                    spec, col, scale=tab_scale,
                    location=(x, front_y - tab_half_h - 0.006, z),
                )
                # Horizontal left-to-right orientation inside pocket
                ptab.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
                front_parts.append(ptab)

            dome_mesh = build_blister_dome_mesh(
                f"{pfx}_Dome_{r}_{c}", pocket_len, pocket_wid, pocket_h,
                g["arc_segs"], g["line_segs"],
            )
            dome_obj = bpy.data.objects.new(f"{pfx}_Dome_tmp_{r}_{c}", dome_mesh)
            dome_obj.location = (x, front_y, z)
            dome_obj.data.materials.append(dome_mat)
            link_to_collection(dome_obj, col)
            front_parts.append(dome_obj)
            pocket_count += 1

    # Apply transforms & join front parts into <PREFIX>_STRIP_FRONT
    bpy.ops.object.select_all(action='DESELECT')
    for o in front_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = front_parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    strip_front_obj = join_objects_as(f"{pfx}_STRIP_FRONT", front_parts, col)
    strip_front_obj.location = (base_x, 0.0, 0.0)

    # 3. Reverse / Back strip face -> <PREFIX>_STRIP_BACK
    back_mat = make_foil_material(
        f"{pfx}_BackFoil_Mat",
        tex_file=spec["back_tex"],
        metallic=0.82 if key in ("melecobalamine", "montair", "zincovit") else (0.78 if key == "meftal" else 0.72),
        roughness=0.24,
    )
    strip_back_obj = bpy.data.objects.new(
        f"{pfx}_STRIP_BACK",
        build_uv_face_plate(f"{pfx}_STRIP_BACK", face_w, face_h, face_r, (foil_thick * 0.5 + 0.005), flip_u=True),
    )
    strip_back_obj.location = (base_x, 0.0, 0.0)
    strip_back_obj.data.materials.append(back_mat)
    link_to_collection(strip_back_obj, col)

    print(f"  [Collection {spec['collection']}] {tab_obj.name}, {strip_front_obj.name} ({pocket_count} pockets), {strip_back_obj.name}")
    return tab_obj, strip_front_obj, strip_back_obj


def export_glb(filepath, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_materials='EXPORT',
        export_animations=False,
    )
    size_kb = os.path.getsize(filepath) / 1024.0
    print(f"  [GLB] {os.path.basename(filepath)} ({size_kb:.1f} KB)")


def main():
    print("\n" + "=" * 70)
    print("Independent 5-Medicine Blender & GLB Builder")
    print("=" * 70)

    # Build & export each medicine cleanly centered at (0,0,0) into its exact <Medicine>.glb
    for key, spec in MEDICINES.items():
        print(f"\nBuilding {spec['label']} ...")
        clear_scene()
        tab_obj, front_obj, back_obj = build_medicine_collection(key, spec, base_x=0.0)

        # Primary medicine GLB containing all 3 named objects (*_TABLET, *_STRIP_FRONT, *_STRIP_BACK)
        export_glb(os.path.join(MODELS_DIR, spec["glb_name"]), [tab_obj, front_obj, back_obj])

        # Also keep helper tablet/strip GLBs synced
        export_glb(os.path.join(MODELS_DIR, f"{key}_tablet.glb"), [tab_obj])
        export_glb(os.path.join(MODELS_DIR, f"{key}_strip.glb"), [front_obj, back_obj])

    # Neutral fallback sample GLBs
    clear_scene()
    tab_obj, front_obj, back_obj = build_medicine_collection("sample", SAMPLE_SPEC, base_x=0.0)
    export_glb(os.path.join(MODELS_DIR, "tablet.glb"), [tab_obj])
    export_glb(os.path.join(MODELS_DIR, "strip.glb"), [front_obj, back_obj])

    print("\n" + "=" * 70)
    print("EXPORT COMPLETE — ALL 5 MEDICINE GLBS READY!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
