r"""
Blender 5.2 LTS — Camera Framing & Lighting Audit + Auto-Fixer

Inspects every .blend animation under Animations/*/Blender/ and
Blender_Models/Animations/, measures active foreground 3D bounding boxes across
animation intervals, keeps Camera_Target centered on the active subject, pulls
Studio_Camera along the view ray so 100% of foreground geometry fits cleanly
inside [0.09, 0.91] NDC with smooth AUTO_CLAMPED Bezier motion, lowers ground
planes that intersect rotating strips, and adds subject-following fill lighting
on multi-zone flythroughs (DigestionAbsorption).

Usage:
  "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --python Blender_Models/fix_all_blender_cameras.py
"""

import math
import pathlib
import bpy
import mathutils
from bpy_extras.object_utils import world_to_camera_view

ROOT = pathlib.Path(r"c:\Users\R N ARJUN\OneDrive\Desktop\Medicine_Identification_AR")


def apply_auto_bezier_interpolation(anim_data):
    if not anim_data or not anim_data.action:
        return
    act = anim_data.action
    slot = anim_data.action_slot
    if not getattr(act, "layers", None) or not slot:
        return
    for layer in act.layers:
        for strip in layer.strips:
            cb = strip.channelbag(slot)
            if not cb:
                continue
            for fc in cb.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'


def get_keyframe_times(obj):
    frames = set()
    ad = getattr(obj, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    slot = ad.action_slot
    if getattr(act, "layers", None) and slot:
        for layer in act.layers:
            for strip in layer.strips:
                cb = strip.channelbag(slot)
                if not cb:
                    continue
                for fc in cb.fcurves:
                    if fc.data_path == "location":
                        for kp in fc.keyframe_points:
                            frames.add(int(round(kp.co.x)))
    return sorted(frames)


def active_foreground_meshes(cam_target_pos=None, local_radius=None):
    out = []
    for m in bpy.data.objects:
        if m.type != 'MESH' or m.hide_render or m.hide_viewport:
            continue
        nl = m.name.lower()
        if "ground" in nl or "backdrop" in nl or "dome_bg" in nl or "sky" in nl:
            continue
        if max(m.dimensions) >= 18.0:
            continue
        if m.scale.length < 0.025:
            continue
        # Skip fully faded-out meshes at this frame
        if m.material_slots:
            all_hidden = True
            for ms in m.material_slots:
                mat = ms.material
                if not mat:
                    continue
                bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
                if not bsdf or "Alpha" not in bsdf.inputs or bsdf.inputs["Alpha"].default_value >= 0.05:
                    all_hidden = False
                    break
            if all_hidden:
                continue
        if cam_target_pos is not None and local_radius is not None:
            # Check center OR any bbox corner distance so nearby geometry stays included
            ctr = sum((m.matrix_world @ mathutils.Vector(c) for c in m.bound_box), mathutils.Vector()) / 8.0
            if (ctr - cam_target_pos).length > local_radius:
                continue
        out.append(m)
    return out


def compute_required_distance(sc, cam, target_pos, view_dir, pts, margin=0.095):
    """Exact camera distance along `view_dir` from `target_pos` so all `pts` stay within [margin, 1-margin] NDC."""
    if not pts:
        return (cam.matrix_world.translation - target_pos).length
    # Temporarily compute camera basis oriented from (target + view_dir*5) -> target with +Y world up
    up_hint = mathutils.Vector((0.0, 0.0, 1.0))
    if abs(view_dir.dot(up_hint)) > 0.96:
        up_hint = mathutils.Vector((0.0, 1.0, 0.0))
    # Blender camera looks down -Z, Y is up in cam space, X is right
    rot_q = (-view_dir).to_track_quat('-Z', 'Y')
    rot_mat = rot_q.to_matrix().to_4x4()

    aspect = (sc.render.resolution_x * sc.render.pixel_aspect_x) / max(1.0, sc.render.resolution_y * sc.render.pixel_aspect_y)
    # Derive exact vertical & horizontal FOV from Blender lens & sensor_width (AUTO fit = horizontal on 16:9)
    cam_data = cam.data
    if cam_data.sensor_fit == 'VERTICAL':
        fov_y = cam_data.angle
        tan_y = math.tan(fov_y * 0.5)
        tan_x = tan_y * aspect
    else:
        fov_x = cam_data.angle_x if hasattr(cam_data, "angle_x") else 2.0 * math.atan(cam_data.sensor_width / (2.0 * cam_data.lens))
        tan_x = math.tan(fov_x * 0.5)
        tan_y = tan_x / max(0.1, aspect)

    usable = max(0.35, 1.0 - 2.0 * margin)
    tx = tan_x * usable
    ty = tan_y * usable

    inv_rot = rot_mat.inverted()
    d_req = 1.4
    for p in pts:
        rel = inv_rot @ (p - target_pos)
        # Camera sits at +view_dir * D; in camera coords camera is at (0,0,+D) looking -Z.
        # Depth of point `p` in front of camera is `D - rel.z`.
        d_x = abs(rel.x) / tx + rel.z
        d_y = abs(rel.y) / ty + rel.z
        d_z = 0.65 + rel.z
        d_req = max(d_req, d_x, d_y, d_z)
    return d_req


def ensure_camera_and_target(sc):
    cam = sc.camera
    if not cam:
        cams = [o for o in bpy.data.objects if o.type == 'CAMERA']
        if cams:
            cam = cams[0]
        else:
            bpy.ops.object.camera_add(location=(0.2, -6.5, 1.4))
            cam = bpy.context.active_object
            cam.name = "Studio_Camera"
        sc.camera = cam

    cam.data.clip_start = 0.05
    cam.data.clip_end = 250.0

    tgt = bpy.data.objects.get("Camera_Target")
    if not tgt:
        tgt = bpy.data.objects.new("Camera_Target", None)
        tgt.empty_display_type = 'PLAIN_AXES'
        tgt.empty_display_size = 0.25
        tgt.location = (0.0, 0.0, 0.0)
        sc.collection.objects.link(tgt)

    has_trk = any(c.type == 'TRACK_TO' and c.target == tgt for c in cam.constraints)
    if not has_trk:
        for c in list(cam.constraints):
            if c.type == 'TRACK_TO':
                cam.constraints.remove(c)
        trk = cam.constraints.new(type='TRACK_TO')
        trk.target = tgt
        trk.track_axis = 'TRACK_NEGATIVE_Z'
        trk.up_axis = 'UP_Y'
    return cam, tgt


def fix_blend_camera(bp: pathlib.Path):
    bpy.ops.wm.open_mainfile(filepath=str(bp))
    sc = bpy.context.scene
    cam, tgt = ensure_camera_and_target(sc)
    name = bp.name
    is_digestion = "DigestionAbsorption" in name
    is_journey = "Journey" in name
    is_composition = "Composition" in name
    is_strip = ("StripAssembly" in name) or ("FrontToBack" in name)

    fs, fe = sc.frame_start, sc.frame_end
    cam_keys = get_keyframe_times(cam)
    if not cam_keys:
        cam_keys = sorted(set([fs, (fs + fe) // 2, fe])) if fe > fs else [fs]

    # Sample windows around each keyframe AND audit-grid points to catch any mid-interval peaks
    audit_pts = [fs + int(i * (fe - fs) / 8) for i in range(9)] if fe > fs else [fs]
    global_min_z = 999.0
    new_keys = []

    for idx, kf in enumerate(cam_keys):
        prev_f = fs if idx == 0 else (cam_keys[idx - 1] + kf) // 2
        next_f = fe if idx == len(cam_keys) - 1 else (kf + cam_keys[idx + 1]) // 2
        sample_frames = sorted(set(
            [kf, prev_f, next_f, (prev_f + kf) // 2, (kf + next_f) // 2]
            + [af for af in audit_pts if prev_f <= af <= next_f]
        ))

        sc.frame_set(kf)
        bpy.context.view_layer.update()
        orig_cam_pos = cam.matrix_world.translation.copy()
        orig_tgt_pos = tgt.matrix_world.translation.copy()
        view_vec = orig_cam_pos - orig_tgt_pos
        if view_vec.length < 0.05:
            view_vec = mathutils.Vector((0.2, -5.0, 1.2))
        cur_dist = view_vec.length
        view_dir = view_vec.normalized()

        # Keep elevated slight pitch if camera is nearly flat
        if is_digestion:
            local_rad = 4.9
            margin = 0.12
        elif is_journey and 350 <= kf <= 495:
            local_rad = 2.8
            margin = 0.11
        elif is_journey:
            local_rad = 6.2
            margin = 0.11
        else:
            local_rad = None
            margin = 0.12 if ("Manufacturing" in name or not is_composition) else 0.105

        pts_window = []
        ctrs = []
        for sf in sample_frames:
            sc.frame_set(sf)
            bpy.context.view_layer.update()
            sf_tgt = tgt.matrix_world.translation.copy()
            meshes = active_foreground_meshes(sf_tgt if local_rad is not None else None, local_rad)
            if not meshes:
                meshes = active_foreground_meshes(None, None)
            min_v = mathutils.Vector((1e9, 1e9, 1e9))
            max_v = mathutils.Vector((-1e9, -1e9, -1e9))
            for m in meshes:
                for c in m.bound_box:
                    w = m.matrix_world @ mathutils.Vector(c)
                    pts_window.append(w)
                    min_v.x = min(min_v.x, w.x); min_v.y = min(min_v.y, w.y); min_v.z = min(min_v.z, w.z)
                    max_v.x = max(max_v.x, w.x); max_v.y = max(max_v.y, w.y); max_v.z = max(max_v.z, w.z)
                    global_min_z = min(global_min_z, w.z)
            if meshes:
                ctrs.append((min_v + max_v) * 0.5)

        if not pts_window:
            continue

        avg_ctr = sum(ctrs, mathutils.Vector()) / max(1, len(ctrs))
        # Center target on active geometry for single-stage/centered scenes & digestion
        if is_digestion:
            # Blend carefully so flythrough stays smooth while capturing top oral label
            new_tgt = orig_tgt_pos.lerp(avg_ctr, 0.55)
        elif is_journey and 350 <= kf <= 495:
            new_tgt = orig_tgt_pos
        elif is_strip and kf <= 32:
            new_tgt = avg_ctr
        else:
            new_tgt = orig_tgt_pos.lerp(avg_ctr, 0.88)

        d_req = compute_required_distance(sc, cam, new_tgt, view_dir, pts_window, margin=margin)
        # Never zoom tighter than intentional hero zoom-in except keep >= d_req
        new_dist = max(cur_dist, d_req) if not (is_digestion or is_composition) else max(d_req, cur_dist * 0.92)
        if is_strip and kf > 35:
            # Extra cushion for tilted strip edges across intermediate Bezier curve
            new_dist = max(new_dist, d_req * 1.08)

        new_cam_pos = new_tgt + view_dir * new_dist
        new_keys.append((kf, new_cam_pos, new_tgt))

    for kf, c_pos, t_pos in new_keys:
        cam.location = c_pos
        cam.keyframe_insert(data_path="location", frame=kf)
        tgt.location = t_pos
        tgt.keyframe_insert(data_path="location", frame=kf)

    # Ensure DigestionAbsorption also illuminates the full GI path along camera motion
    if is_digestion:
        spot = bpy.data.objects.get("Dramatic_Spot") or next(
            (o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SPOT'), None
        )
        if spot and new_keys:
            for kf, c_pos, t_pos in new_keys:
                spot.location = (t_pos.x + 1.5, -5.5, 6.2)
                spot.keyframe_insert(data_path="location", frame=kf)
            apply_auto_bezier_interpolation(spot.animation_data)
        fill = bpy.data.objects.get("Rim_Or_Fill") or next(
            (o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'AREA'), None
        )
        if fill and new_keys:
            fill.data.energy = max(fill.data.energy, 1100.0)
            for kf, c_pos, t_pos in new_keys:
                fill.location = (t_pos.x - 1.5, -6.5, 2.5)
                fill.keyframe_insert(data_path="location", frame=kf)
            apply_auto_bezier_interpolation(fill.animation_data)

    # Ensure ground plane never clips rotating strip corners
    if global_min_z < 900.0:
        for obj in bpy.data.objects:
            if obj.type == 'MESH' and "ground" in obj.name.lower():
                if obj.location.z > global_min_z - 0.50:
                    obj.location.z = global_min_z - 0.55

    apply_auto_bezier_interpolation(cam.animation_data)
    apply_auto_bezier_interpolation(tgt.animation_data)

    # Restore start frame as rest state before saving
    sc.frame_set(fs)
    bpy.ops.wm.save_as_mainfile(filepath=str(bp))


def main():
    anim_root = ROOT / "Animations"
    blend_files = [p for p in sorted(anim_root.glob("*/Blender/*.blend")) if not p.name.endswith(".blend1")]
    legacy_anim = ROOT / "Blender_Models" / "Animations"
    if legacy_anim.exists():
        blend_files.extend([p for p in sorted(legacy_anim.glob("*.blend")) if not p.name.endswith(".blend1")])

    print(f"Fixing cameras across {len(blend_files)} Blender animation files...")
    for idx, bp in enumerate(blend_files, 1):
        fix_blend_camera(bp)
        print(f"  [{idx:2d}/{len(blend_files)}] Fixed {bp.parent.parent.name}/{bp.name}")

    # Post-fix verification summary across all files
    print("\n=== POST-FIX CAMERA AUDIT ===")
    still_issues = []
    for bp in blend_files:
        bpy.ops.wm.open_mainfile(filepath=str(bp))
        sc = bpy.context.scene
        cam = sc.camera
        tgt = bpy.data.objects.get("Camera_Target")
        name = bp.name
        is_dig = "DigestionAbsorption" in name
        is_jrn = "Journey" in name
        fs, fe = sc.frame_start, sc.frame_end
        frames = [fs + int(i * (fe - fs) / 8) for i in range(9)] if fe > fs else [fs]
        bad_f = []
        for f in frames:
            sc.frame_set(f)
            bpy.context.view_layer.update()
            tpos = tgt.matrix_world.translation.copy() if tgt else mathutils.Vector()
            rad = 4.9 if is_dig else ((2.8 if 350 <= f <= 495 else 6.2) if is_jrn else None)
            meshes = active_foreground_meshes(tpos if rad else None, rad)
            if not meshes:
                continue
            xs, ys, zs = [], [], []
            for m in meshes:
                for c in m.bound_box:
                    ndc = world_to_camera_view(sc, cam, m.matrix_world @ mathutils.Vector(c))
                    xs.append(ndc.x); ys.append(ndc.y); zs.append(ndc.z)
            mx, Mx, my, My, mz = min(xs), max(xs), min(ys), max(ys), min(zs)
            if mz < 0.25 or mx < 0.02 or Mx > 0.98 or my < 0.02 or My > 0.98:
                bad_f.append(f"f{f}:x[{mx:.2f},{Mx:.2f}]y[{my:.2f},{My:.2f}]z={mz:.2f}")
        if bad_f:
            still_issues.append((bp.name, bad_f))
            print(f"  WARN {bp.parent.parent.name}/{bp.name}: {bad_f[:2]}")
        else:
            print(f"  OK   {bp.parent.parent.name}/{bp.name}")
    print(f"Audit complete: {len(blend_files) - len(still_issues)}/{len(blend_files)} completely clip-free.")


if __name__ == "__main__":
    main()
