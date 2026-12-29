"""Build high-detail Pixar/Nintendo fairytale racing fairies in Blender 5.3 (v3):
1) fairy_star.glb    - Sterrenvleugels (Celestial Star Fairy with sculpted anatomy,
                       flowing Bezier golden locks, layered starry petal gown & ornate star butterfly wings)
2) fairy_rainbow.glb - Regenboogvleugels (Prism Rainbow Fairy with sculpted anatomy,
                       flowing pastel-rose wavy hair, blossom crown, rainbow petal gown & stained-glass rainbow wings)

Coordinate convention before glTF Y-up export:
- Forward is +Y (maps to -Z in Godot, Godot's native forward!), Up is +Z (+Y in Godot), Right is +X.
- Separate child nodes `WingLeft` and `WingRight` are pivoted cleanly at the shoulder blades.
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    BLENDER_DIR,
    MODELS_DIR,
    reset_scene,
    make_material,
    create_empty,
    create_mesh_obj,
    create_uv_sphere,
    create_cylinder,
    create_torus,
    create_star_3d,
    join_children_to_mesh,
    export_glb,
    render_preview,
    set_smooth,
    assign_material,
    link_obj,
)
from fairy_textures import (
    build_face_texture,
    build_wing_texture,
    build_silk_gradient_texture,
    make_textured_material,
)


# ==================== SCULPTING & BEZIER GEOMETRY HELPERS ====================

def _catmull_closed(pts: list[tuple[float, float]], subs: int = 4) -> list[tuple[float, float]]:
    n = len(pts)
    out = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for s in range(subs):
            t = s / subs
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * (
                (2.0 * p1[0])
                + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            z = 0.5 * (
                (2.0 * p1[1])
                + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, z))
    return out


def create_curve_tube(
    name: str,
    points: list[tuple[float, float, float, float]],
    mat=None,
    bevel_res: int = 3,
    curve_res: int = 5,
    flatness: float = 1.0,
    closed: bool = False,
):
    """Build a silky smooth tapered tube/ribbon mesh along a 3D spline!
    Each entry in `points` is (x, y, z, radius).
    If flatness < 1.0, cross-section becomes an elegant ribbon/lock (elliptical).
    """
    # Sample smooth Catmull-Rom along the control points so tubes never kink!
    m = len(points)
    samples = []
    if m < 2:
        return None
    segs = m if closed else (m - 1)
    for i in range(segs):
        p0 = points[(i - 1) % m] if closed else points[max(i - 1, 0)]
        p1 = points[i]
        p2 = points[(i + 1) % m]
        p3 = points[(i + 2) % m] if closed else points[min(i + 2, m - 1)]
        n_sub = curve_res
        for s in range(n_sub):
            t = s / n_sub
            t2 = t * t
            t3 = t2 * t
            vals = []
            for k in range(4):
                v = 0.5 * (
                    (2.0 * p1[k])
                    + (-p0[k] + p2[k]) * t
                    + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
                    + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3
                )
                vals.append(v)
            samples.append(vals)
    if not closed:
        samples.append(list(points[-1]))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    ring_segs = max(6, bevel_res * 2)
    rings = []

    # Parallel-transport smooth frames along curve so locks never twist awkwardly!
    prev_n = Vector((0.0, 0.0, 1.0))
    for idx, sp in enumerate(samples):
        pos = Vector((sp[0], sp[1], sp[2]))
        rad = max(0.002, sp[3])
        if idx == 0:
            t_vec = Vector(samples[1][:3]) - pos
        elif idx == len(samples) - 1:
            t_vec = pos - Vector(samples[idx - 1][:3])
        else:
            t_vec = Vector(samples[idx + 1][:3]) - Vector(samples[idx - 1][:3])
        if t_vec.length < 1e-6:
            t_vec = Vector((0, 0, -1))
        else:
            t_vec.normalize()

        # Project previous normal perpendicular to tangent
        n_vec = prev_n - t_vec * prev_n.dot(t_vec)
        if n_vec.length < 1e-5:
            ref = Vector((1, 0, 0)) if abs(t_vec.x) < 0.8 else Vector((0, 1, 0))
            n_vec = t_vec.cross(ref).normalized()
        else:
            n_vec.normalize()
        b_vec = t_vec.cross(n_vec).normalized()
        prev_n = n_vec

        ring = []
        for j in range(ring_segs):
            ang = 2.0 * math.pi * j / ring_segs
            ca, sa = math.cos(ang), math.sin(ang)
            vpos = pos + (b_vec * (rad * ca) + n_vec * (rad * flatness * sa))
            ring.append(bm.verts.new(vpos))
        rings.append((ring, idx / max(1, len(samples) - 1)))

    # Connect rings with clean UVs (u around tube, v = 1 at root -> 0 at tip)
    n_rings = len(rings)
    end_r = n_rings if closed else (n_rings - 1)
    for r in range(end_r):
        nr = (r + 1) % n_rings
        r0, t0 = rings[r]
        r1, t1 = rings[nr]
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            f = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = j / ring_segs
            u1 = (j + 1) / ring_segs
            uvs = [(u0, 1.0 - t0), (u1, 1.0 - t0), (u1, 1.0 - t1), (u0, 1.0 - t1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    if not closed:
        # Rounded dome caps at both ends
        p_st = Vector(samples[0][:3])
        c_st = bm.verts.new(p_st)
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            bm.faces.new((c_st, rings[0][0][nj], rings[0][0][j]))
        p_en = Vector(samples[-1][:3])
        c_en = bm.verts.new(p_en)
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            bm.faces.new((c_en, rings[-1][0][j], rings[-1][0][nj]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True)


def create_sculpted_head(face_mat, skin_mat, center_z: float = 1.36):
    """Build an adorable sculpted Pixar/Disney fairy head (heart chin, soft cheeks,
    petite upturned nose, clean frontal UV mapping for 1024x1024 painted face texture!).
    """
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=44, v_segments=30, radius=0.235)
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Sculpt every vertex smoothly into a charming fairy head silhouette!
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        r_orig = max(1e-5, math.sqrt(x * x + y * y + z * z))
        nx, ny, nz = x / r_orig, y / r_orig, z / r_orig

        # 1. Gentle vertical elongation & slightly full top cranium
        z_s = z * 1.04
        # 2. Taper jaw gently below nose level into a soft, adorable Disney fairy chin!
        jaw_t = max(0.0, min(1.0, (-nz - 0.12) / 0.85))
        x_scale = 1.0 - 0.20 * (jaw_t ** 1.35)
        y_scale = 0.96 - 0.10 * (jaw_t ** 1.6)
        # Cute soft rounded cheeks just below eyes!
        cheek_bump = math.exp(-(((abs(nx) - 0.48) / 0.28) ** 2 + ((nz + 0.16) / 0.22) ** 2)) * 0.015 * max(0.0, ny)
        # Gentle soft rounded chin forward slightly
        chin_bump = math.exp(-((nx / 0.28) ** 2 + ((nz + 0.78) / 0.24) ** 2)) * 0.010 * max(0.0, ny)
        # Subtle eye-socket softening (keeps face silky smooth from 3/4 view)
        eye_soft = -math.exp(-(((abs(nx) - 0.34) / 0.20) ** 2 + ((nz - 0.02) / 0.14) ** 2)) * 0.008 * max(0.0, ny)
        # Cute petite upturned storybook button nose!
        nose_bump = math.exp(-((nx / 0.13) ** 2 + ((nz + 0.12) / 0.11) ** 2)) * 0.028 * max(0.0, ny ** 3)
        # Slight delicate lip contour prominence
        lip_bump = math.exp(-((nx / 0.22) ** 2 + ((nz + 0.38) / 0.10) ** 2)) * 0.010 * max(0.0, ny ** 2)

        x_out = x * x_scale + (cheek_bump * (1.0 if x >= 0 else -1.0) * 0.5)
        y_out = y * y_scale + cheek_bump + chin_bump + eye_soft + nose_bump + lip_bump
        z_out = z_s - chin_bump * 0.55 + center_z
        v.co = Vector((x_out, y_out, z_out))

    # Assign crisp distortion-free frontal UV mapping for the painted 1024x1024 face texture!
    for f in bm.faces:
        for loop in f.loops:
            p = loop.vert.co
            dx = p.x
            dy = p.y
            dz = p.z - center_z
            if dy >= -0.02:
                ang = math.atan2(dx, max(0.01, dy))  # [-pi/2 .. pi/2] across front face
                u = 0.5 + (ang / math.pi) * 0.96
                v_uv = 0.5 + (dz / 0.48)
            else:
                # Back of head maps cleanly to pure skin edge area
                u = 0.04 if dx < 0 else 0.96
                v_uv = 0.5 + (dz / 0.52)
            loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v_uv)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    head_obj = create_mesh_obj("SculptedHead", bm, mat=face_mat, smooth=True)

    # Add graceful pointed fairy ears tucked neatly on the sides!
    ears = []
    for sx in (-1.0, 1.0):
        ear_pts = [
            (0.205 * sx, -0.015, center_z - 0.025, 0.036),
            (0.248 * sx, -0.038, center_z - 0.005, 0.028),
            (0.295 * sx, -0.068, center_z + 0.022, 0.016),
            (0.325 * sx, -0.088, center_z + 0.042, 0.004),
        ]
        ears.append(create_curve_tube(f"FairyEar_{sx}", ear_pts, mat=skin_mat, bevel_res=5, curve_res=6, flatness=0.52))
    return [head_obj] + ears


def create_sculpted_torso_and_bodice(skin_mat, bodice_mat, trim_mat, sleeve_mats: list, back_bow_mat):
    """Build continuous contoured neck -> shoulders -> sweetheart bodice -> waist -> hips,
    plus scalloped puff sleeves & sculpted 3D back waist bow with billowing ribbon tails!
    """
    parts = []

    # 1. Smooth anatomical skin neck + upper chest + collarbone (lofted rings)
    neck_profile = [
        # (z, rx, ry, y_off)
        (1.16, 0.056, 0.054, -0.005),
        (1.10, 0.053, 0.052,  0.000),
        (1.04, 0.082, 0.068,  0.002),
        (0.99, 0.145, 0.088,  0.005),
        (0.92, 0.138, 0.098,  0.010),
    ]
    parts.append(_loft_body_rings("NeckChest", neck_profile, skin_mat))

    # 2. Contoured fitted fairy bodice with subtle sweetheart neckline!
    bodice_profile = [
        (0.97, 0.138, 0.096, 0.008),
        (0.92, 0.142, 0.105, 0.014),
        (0.84, 0.122, 0.092, 0.008),
        (0.76, 0.106, 0.082, 0.002),
        (0.69, 0.118, 0.090, 0.000),
        (0.62, 0.145, 0.106, -0.002),
    ]
    parts.append(_loft_body_rings("Bodice", bodice_profile, bodice_mat, sweetheart_top=True))

    # Golden filigree sweetheart neckline trim!
    neck_trim_pts = []
    for i in range(13):
        t = -1.0 + 2.0 * i / 12.0
        ang = t * math.pi * 0.85
        dip = -0.032 * math.exp(-((t / 0.22) ** 2))
        x = 0.140 * math.sin(ang)
        y = 0.098 * math.cos(ang) + 0.010
        z = 0.968 + dip * max(0.0, math.cos(ang))
        neck_trim_pts.append((x, y, z, 0.013))
    parts.append(create_curve_tube("NecklineTrim", neck_trim_pts, mat=trim_mat, bevel_res=4, curve_res=4, closed=False))

    # Cinched golden filigree waist sash!
    waist_pts = []
    for i in range(16):
        a = 2.0 * math.pi * i / 16.0
        waist_pts.append((0.118 * math.sin(a), 0.092 * math.cos(a) + 0.002, 0.725, 0.020))
    parts.append(create_curve_tube("WaistSash", waist_pts, mat=trim_mat, bevel_res=4, curve_res=3, closed=True))

    # Sculpted fairy puff petal sleeves (2 layered dainty ruffles per shoulder!)
    for idx_s, sx in enumerate((-1.0, 1.0)):
        smat = sleeve_mats[idx_s % len(sleeve_mats)]
        parts.append(create_uv_sphere(
            f"PuffSleeve_{sx}", radius=0.078, segments=18, rings=12,
            scale=(1.08, 0.92, 0.86),
            location=(0.168 * sx, 0.002, 0.962),
            rotation=(0.0, math.radians(18 * sx), 0.0),
            mat=smat,
        ))
        # Cute golden sleeve cuff ring
        parts.append(create_torus(
            f"SleeveTrim_{sx}", major_radius=0.056, minor_radius=0.010,
            major_seg=18, minor_seg=8,
            location=(0.205 * sx, 0.006, 0.918),
            rotation=(0.0, math.radians(52 * sx), 0.0),
            mat=trim_mat,
        ))

    # Sculpted 3D Back Waist Bow + 2 Flowing Billowing Ribbon Tails (gorgeous in chase cam!)
    parts.append(create_uv_sphere("BowKnot", radius=0.036, segments=14, rings=10, location=(0.0, -0.105, 0.725), mat=back_bow_mat))
    for sx in (-1.0, 1.0):
        loop_pts = [
            (0.015 * sx, -0.105, 0.725, 0.018),
            (0.085 * sx, -0.145, 0.768, 0.036),
            (0.145 * sx, -0.175, 0.745, 0.042),
            (0.110 * sx, -0.155, 0.690, 0.032),
            (0.018 * sx, -0.108, 0.718, 0.016),
        ]
        parts.append(create_curve_tube(f"BowLoop_{sx}", loop_pts, mat=back_bow_mat, bevel_res=4, curve_res=6, flatness=0.38))
        # Flowing windswept ribbon tail streaming back & down!
        tail_pts = [
            (0.025 * sx, -0.110, 0.712, 0.024),
            (0.070 * sx, -0.195, 0.640, 0.030),
            (0.115 * sx, -0.295, 0.545, 0.034),
            (0.105 * sx, -0.405, 0.445, 0.026),
            (0.130 * sx, -0.485, 0.375, 0.010),
        ]
        parts.append(create_curve_tube(f"BowTail_{sx}", tail_pts, mat=back_bow_mat, bevel_res=4, curve_res=6, flatness=0.22))

    return parts


def _loft_body_rings(name: str, rings_spec: list, mat, sweetheart_top: bool = False):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs = 26
    rings = []
    n_r = len(rings_spec)
    for r_i, (z, rx, ry, y_off) in enumerate(rings_spec):
        ring = []
        v_uv = 1.0 - r_i / max(1, n_r - 1)
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            ca, sa = math.cos(a), math.sin(a)
            dz = 0.0
            if sweetheart_top and r_i == 0 and ca > 0:
                # Dainty sweetheart V-dip in front chest center
                dz = -0.028 * (ca ** 4)
            ring.append(bm.verts.new((rx * sa, ry * ca + y_off, z + dz)))
        rings.append((ring, v_uv))

    for r in range(n_r - 1):
        r0, v0 = rings[r]
        r1, v1 = rings[r + 1]
        for j in range(segs):
            nj = (j + 1) % segs
            f = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = j / segs
            u1 = (j + 1) / segs
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    # Cap top & bottom
    c_top = bm.verts.new((0.0, rings_spec[0][3], rings_spec[0][0]))
    c_bot = bm.verts.new((0.0, rings_spec[-1][3], rings_spec[-1][0]))
    for j in range(segs):
        nj = (j + 1) % segs
        bm.faces.new((c_top, rings[0][0][nj], rings[0][0][j]))
        bm.faces.new((c_bot, rings[-1][0][j], rings[-1][0][nj]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True)


def create_sculpted_petal(name: str, length: float, max_width: float, flare_angle_deg: float, curl_out: float, mat, waist_r: float, waist_z: float, azim_rad: float):
    """Build a genuine curved, spoon-cupped 3D flower petal draping softly from the waist!"""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rows = 8
    cols = 6
    flare = math.radians(flare_angle_deg)
    grid = []

    for r in range(rows + 1):
        t = r / rows  # 0 at waist -> 1 at pointed petal tip
        # Graceful botanical petal width profile: narrow at waist -> lush belly -> soft pointed tip!
        w_half = max_width * 0.5 * math.sin(t * math.pi) ** 0.72 * (0.28 + 0.72 * (1.0 - 0.18 * t))
        if r == 0:
            w_half = max_width * 0.22
        if r == rows:
            w_half = 0.004

        # Radial outward curve + gentle outward curl at the hem tip!
        rad_dist = waist_r + math.sin(flare) * (length * t) + curl_out * (t ** 2.6)
        z_pos = waist_z - math.cos(flare) * (length * t) + curl_out * 0.28 * (t ** 3.0)

        row_verts = []
        for c in range(cols + 1):
            s = -1.0 + 2.0 * c / cols  # -1..1 across petal width
            # Gentle concave/convex flower petal cupping (curved gently around skirt!)
            cup = -0.022 * (1.0 - s * s) * math.sin(t * math.pi)
            local_x = s * w_half
            local_r = rad_dist + cup
            # Rotate by azimuth around Z axis
            ca, sa = math.cos(azim_rad), math.sin(azim_rad)
            wx = local_x * ca + local_r * sa
            wy = -local_x * sa + local_r * ca
            row_verts.append(bm.verts.new((wx, wy, z_pos)))
        grid.append(row_verts)

    for r in range(rows):
        for c in range(cols):
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            u0, u1 = c / cols, (c + 1) / cols
            v0, v1 = 1.0 - r / rows, 1.0 - (r + 1) / rows
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    # Give subtle real thickness via solidify bmesh extrusion? Even cleaner & faster: double-sided!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True)


def create_layered_petal_skirt(inner_mat, lower_mats: list, upper_mats: list, trim_mat, is_star: bool):
    """Build a lush 3-tier fairytale petal skirt: flared inner bell + 10 curved lower petals + 10 staggered upper petals!"""
    parts = []
    # 1. Soft ruffled inner underskirt bell
    underskirt = [
        (0.72, 0.115, 0.090, 0.0),
        (0.60, 0.195, 0.170, 0.0),
        (0.46, 0.285, 0.265, 0.0),
        (0.35, 0.345, 0.330, 0.0),
    ]
    parts.append(_loft_body_rings("InnerSkirt", underskirt, inner_mat))

    # 2. Lower lush flower-petal tier (10 wide sweeping curved petals)
    n_low = 10
    for i in range(n_low):
        ang = 2.0 * math.pi * i / n_low
        pmat = lower_mats[i % len(lower_mats)]
        parts.append(create_sculpted_petal(
            f"PetalLow_{i}", length=0.45, max_width=0.25, flare_angle_deg=35.0, curl_out=0.065,
            mat=pmat, waist_r=0.112, waist_z=0.72, azim_rad=ang,
        ))

    # 3. Upper staggered delicate flower-petal tier (10 overlapping shorter ruffled petals!)
    n_up = 10
    for i in range(n_up):
        ang = 2.0 * math.pi * (i + 0.5) / n_up
        pmat = upper_mats[i % len(upper_mats)]
        parts.append(create_sculpted_petal(
            f"PetalUp_{i}", length=0.31, max_width=0.20, flare_angle_deg=44.0, curl_out=0.080,
            mat=pmat, waist_r=0.120, waist_z=0.73, azim_rad=ang,
        ))
        if is_star and i % 2 == 0:
            # Tiny twinkling golden 3D stars perched right on the upper petal tips!
            sa, ca = math.sin(ang), math.cos(ang)
            r_st = 0.345
            parts.append(create_star_3d(
                f"SkirtStar_{i}", outer_r=0.042, inner_r=0.018, thickness=0.020,
                location=(r_st * sa, r_st * ca, 0.50),
                rotation=(math.radians(-22) * ca, math.radians(22) * sa, -ang),
                mat=trim_mat,
            ))
    return parts


def create_arms_hands_and_wand(skin_mat, gold_mat, wand_gem_mat, petal_mats: list, is_star: bool):
    """Build gracefully sculpted arms with delicate hands & intricate fairytale magic wand!"""
    parts = []

    # Left arm: poised gracefully outward and slightly forward (balletic fairy poise!)
    arm_l = [
        (-0.165, 0.005, 0.945, 0.044),
        (-0.235, 0.035, 0.865, 0.036),
        (-0.305, 0.095, 0.785, 0.030),
        (-0.365, 0.165, 0.735, 0.024),
    ]
    parts.append(create_curve_tube("ArmL", arm_l, mat=skin_mat, bevel_res=5, curve_res=6))
    # Delicate sculpted left hand + graceful thumb & fingertips!
    parts.append(create_uv_sphere("PalmL", radius=0.032, segments=12, rings=8, scale=(0.85, 1.25, 0.62), location=(-0.388, 0.192, 0.722), rotation=(0.0, math.radians(22), math.radians(-38)), mat=skin_mat))
    parts.append(create_curve_tube("FingersL", [(-0.395, 0.205, 0.722, 0.024), (-0.432, 0.242, 0.714, 0.014)], mat=skin_mat, bevel_res=4, curve_res=3, flatness=0.55))
    parts.append(create_curve_tube("ThumbL", [(-0.372, 0.198, 0.728, 0.013), (-0.378, 0.236, 0.734, 0.009)], mat=skin_mat, bevel_res=4, curve_res=3))

    # Right arm: gracefully raised holding her glowing magic wand!
    arm_r = [
        (0.165, 0.005, 0.945, 0.044),
        (0.242, 0.055, 0.875, 0.036),
        (0.295, 0.155, 0.865, 0.030),
        (0.325, 0.265, 0.915, 0.024),
    ]
    parts.append(create_curve_tube("ArmR", arm_r, mat=skin_mat, bevel_res=5, curve_res=6))
    parts.append(create_uv_sphere("HandR", radius=0.035, segments=12, rings=8, scale=(0.95, 1.15, 0.85), location=(0.336, 0.292, 0.930), mat=skin_mat))

    # --- INTRICATE MAGIC WAND ---
    wand_base = Vector((0.320, 0.230, 0.820))
    wand_tip = Vector((0.405, 0.485, 1.325))
    wand_pts = []
    for i in range(6):
        t = i / 5.0
        p = wand_base.lerp(wand_tip, t)
        r = 0.011 + 0.007 * t
        wand_pts.append((p.x, p.y, p.z, r))
    parts.append(create_curve_tube("WandShaft", wand_pts, mat=gold_mat, bevel_res=5, curve_res=4))

    # Spiral golden vine wrapping the wand shaft!
    spiral_pts = []
    w_dir = (wand_tip - wand_base).normalized()
    w_side = w_dir.cross(Vector((1, 0, 0))).normalized()
    w_up = w_side.cross(w_dir).normalized()
    for i in range(18):
        t = 0.18 + 0.72 * (i / 17.0)
        ang = t * 5.0 * math.pi
        p = wand_base.lerp(wand_tip, t) + (w_side * math.cos(ang) + w_up * math.sin(ang)) * 0.022
        spiral_pts.append((p.x, p.y, p.z, 0.0055))
    parts.append(create_curve_tube("WandSpiral", spiral_pts, mat=gold_mat, bevel_res=3, curve_res=3))

    if is_star:
        # Radiant celestial star wand with miniature golden wings & orbiting halo ring!
        parts.append(create_star_3d(
            "WandStar", outer_r=0.115, inner_r=0.048, thickness=0.052,
            location=wand_tip,
            rotation=(math.radians(-22), 0.0, math.radians(16)),
            mat=wand_gem_mat,
        ))
        parts.append(create_torus(
            "WandHalo", major_radius=0.135, minor_radius=0.010,
            major_seg=24, minor_seg=8,
            location=wand_tip,
            rotation=(math.radians(70), math.radians(18), 0.0),
            mat=gold_mat,
        ))
        # Dainty miniature golden wings cradling the star!
        for sx in (-1.0, 1.0):
            mw = [
                (wand_tip.x + 0.02 * sx, wand_tip.y - 0.02, wand_tip.z - 0.07, 0.010),
                (wand_tip.x + 0.09 * sx, wand_tip.y - 0.03, wand_tip.z - 0.02, 0.016),
                (wand_tip.x + 0.13 * sx, wand_tip.y - 0.05, wand_tip.z + 0.04, 0.006),
            ]
            parts.append(create_curve_tube(f"WandWing_{sx}", mw, mat=gold_mat, bevel_res=3, curve_res=4, flatness=0.45))
    else:
        # Glowing rainbow-crystal prism wand crowned with a miniature 6-color rainbow arch!
        parts.append(create_uv_sphere("WandPrism", radius=0.072, segments=18, rings=12, location=wand_tip, mat=wand_gem_mat))
        for b in range(6):
            r_arc = 0.095 + b * 0.013
            arc_pts = []
            for k in range(9):
                ang = math.pi * k / 8.0
                px = wand_tip.x + r_arc * math.cos(ang) * 0.96
                py = wand_tip.y + r_arc * math.cos(ang) * 0.25
                pz = wand_tip.z + r_arc * math.sin(ang) * 0.92 - 0.01
                arc_pts.append((px, py, pz, 0.0085))
            parts.append(create_curve_tube(f"WandRB_{b}", arc_pts, mat=petal_mats[b % len(petal_mats)], bevel_res=3, curve_res=3))
        parts.append(create_star_3d("WandTopStar", outer_r=0.048, inner_r=0.020, thickness=0.022, location=(wand_tip.x, wand_tip.y, wand_tip.z + 0.185), mat=gold_mat))

    return parts


def create_graceful_legs_and_slippers(skin_mat, shoe_mat, ribbon_mat):
    """Build slender sculpted legs in an airy fairy hover pose with pointed ballet slippers & criss-cross ribbons!"""
    parts = []

    # Left leg: gracefully extended gently downward-back with pointed toe!
    leg_l = [
        (-0.082, -0.005, 0.62, 0.056),
        (-0.088,  0.005, 0.44, 0.044),
        (-0.092, -0.022, 0.26, 0.036),
        (-0.096, -0.058, 0.10, 0.025),
    ]
    # Right leg: adorably bent slightly forward at the knee in mid-flight poise!
    leg_r = [
        (0.082, -0.005, 0.62, 0.056),
        (0.092,  0.068, 0.45, 0.044),
        (0.096,  0.015, 0.29, 0.036),
        (0.098, -0.062, 0.16, 0.025),
    ]
    parts.append(create_curve_tube("LegL", leg_l, mat=skin_mat, bevel_res=6, curve_res=6))
    parts.append(create_curve_tube("LegR", leg_r, mat=skin_mat, bevel_res=6, curve_res=6))

    # Sculpted fairy ballet slippers with dainty pointed toes & golden toe-ribbon bows!
    for tag, ankle, toe_dir in (
        ("L", Vector((-0.096, -0.058, 0.10)), Vector((0.0, 0.095, -0.078))),
        ("R", Vector(( 0.098, -0.062, 0.16)), Vector((0.0, 0.085, -0.092))),
    ):
        slip_pts = [
            (ankle.x, ankle.y - 0.018, ankle.z + 0.005, 0.031),
            (ankle.x + toe_dir.x * 0.45, ankle.y + toe_dir.y * 0.45, ankle.z + toe_dir.z * 0.45, 0.030),
            (ankle.x + toe_dir.x * 0.88, ankle.y + toe_dir.y * 0.88, ankle.z + toe_dir.z * 0.88, 0.020),
            (ankle.x + toe_dir.x * 1.10, ankle.y + toe_dir.y * 1.10, ankle.z + toe_dir.z * 1.10, 0.006),
        ]
        parts.append(create_curve_tube(f"Slipper_{tag}", slip_pts, mat=shoe_mat, bevel_res=5, curve_res=4))
        # Cute dainty ankle-lacing spiral fairy ribbon up the calf!
        rib_pts = []
        base_z = ankle.z + 0.015
        for k in range(13):
            t = k / 12.0
            a = t * 3.8 * math.pi
            r_c = 0.027 + 0.010 * t
            cz = base_z + t * 0.165
            cy = ankle.y + (0.045 * t if tag == "R" else 0.025 * t)
            rib_pts.append((ankle.x + r_c * math.cos(a), cy + r_c * math.sin(a), cz, 0.006))
        parts.append(create_curve_tube(f"SlipperRibbon_{tag}", rib_pts, mat=ribbon_mat, bevel_res=3, curve_res=3))

    return parts


def create_lush_bezier_hair(hair_mat, hair_hi_mat, gold_mat, accent_mats: list, is_star: bool, head_z: float = 1.36):
    """Sculpt rich, silky multi-strand Bezier hair + ornate diadem / rainbow flower crown!"""
    parts = []

    # Smooth sculpted hair scalp cap WITH clean UVs and a carved hairline opening so face/eyes are 100% clear!
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=28, v_segments=18, radius=0.248)
    uv_cap = bm_cap.loops.layers.uv.new("UVMap")
    for v in bm_cap.verts:
        vx, vy, vz = v.co.x * 1.04, v.co.y * 1.04 - 0.032, v.co.z * 1.04 + 0.044
        # Pull lower front face area cleanly INSIDE the head so forehead, brows & sparkling eyes are completely exposed!
        if vy > 0.02 and vz < 0.155:
            pull = max(0.0, min(1.0, (0.155 - vz) / 0.12)) * max(0.0, min(1.0, (vy - 0.02) / 0.10))
            vy -= pull * 0.13
        v.co = Vector((vx, vy, vz + head_z))
    for f in bm_cap.faces:
        for loop in f.loops:
            p = loop.vert.co
            u_c = 0.5 + math.atan2(p.x, -p.y) / (2.0 * math.pi)
            v_c = max(0.05, min(0.95, 0.45 + (p.z - head_z) * 1.8))
            loop[uv_cap].uv = (u_c, v_c)
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    parts.append(create_mesh_obj("HairBaseCap", bm_cap, mat=hair_mat, smooth=True))

    # --- SWEEPING FRONT BANGS (graceful layered Bezier curls framing forehead cleanly ABOVE eyes!) ---
    bang_specs = [
        # Left sweeping bangs
        [(-0.02, 0.14, head_z + 0.25, 0.052), (-0.11, 0.22, head_z + 0.19, 0.058), (-0.20, 0.19, head_z + 0.10, 0.044), (-0.23, 0.13, head_z - 0.02, 0.018)],
        [(-0.06, 0.16, head_z + 0.24, 0.044), (-0.15, 0.21, head_z + 0.16, 0.046), (-0.22, 0.16, head_z + 0.05, 0.032), (-0.24, 0.10, head_z - 0.06, 0.014)],
        [(-0.01, 0.17, head_z + 0.23, 0.038), (-0.07, 0.23, head_z + 0.18, 0.032), (-0.14, 0.22, head_z + 0.12, 0.020), (-0.18, 0.19, head_z + 0.07, 0.008)],
        # Right sweeping bangs
        [( 0.02, 0.14, head_z + 0.25, 0.052), ( 0.12, 0.22, head_z + 0.19, 0.056), ( 0.21, 0.18, head_z + 0.10, 0.042), ( 0.23, 0.12, head_z - 0.02, 0.016)],
        [( 0.05, 0.16, head_z + 0.24, 0.042), ( 0.15, 0.21, head_z + 0.15, 0.044), ( 0.22, 0.15, head_z + 0.05, 0.028), ( 0.24, 0.09, head_z - 0.07, 0.012)],
        [( 0.01, 0.17, head_z + 0.23, 0.034), ( 0.08, 0.23, head_z + 0.18, 0.030), ( 0.15, 0.22, head_z + 0.12, 0.018), ( 0.19, 0.19, head_z + 0.07, 0.007)],
        # Delicate central wispy bangs softly covering the top forehead hairline!
        [(-0.02, 0.15, head_z + 0.25, 0.046), (-0.05, 0.23, head_z + 0.20, 0.038), (-0.02, 0.24, head_z + 0.13, 0.020), ( 0.02, 0.23, head_z + 0.10, 0.007)],
        [( 0.02, 0.15, head_z + 0.25, 0.044), ( 0.06, 0.23, head_z + 0.19, 0.035), ( 0.04, 0.24, head_z + 0.13, 0.018), ( 0.01, 0.23, head_z + 0.10, 0.006)],
    ]
    for i, pts in enumerate(bang_specs):
        parts.append(create_curve_tube(f"BangLock_{i}", pts, mat=hair_hi_mat if i in (2, 3) else hair_mat, bevel_res=5, curve_res=6, flatness=0.58))

    # --- GRACEFUL FACE-FRAMING SIDE CURL TENDRILS (wavy locks past cheeks & collarbone!) ---
    for sx in (-1.0, 1.0):
        tendril = [
            (0.185 * sx,  0.075, head_z + 0.16, 0.048),
            (0.240 * sx,  0.070, head_z + 0.02, 0.046),
            (0.235 * sx,  0.095, head_z - 0.14, 0.038),
            (0.205 * sx,  0.115, head_z - 0.26, 0.026),
            (0.225 * sx,  0.090, head_z - 0.36, 0.010),
        ]
        parts.append(create_curve_tube(f"SideTendril_{sx}", tendril, mat=hair_mat, bevel_res=5, curve_res=6, flatness=0.72))

        tendril_b = [
            (0.215 * sx, -0.020, head_z + 0.12, 0.052),
            (0.265 * sx, -0.055, head_z - 0.04, 0.048),
            (0.255 * sx, -0.105, head_z - 0.20, 0.038),
            (0.225 * sx, -0.145, head_z - 0.34, 0.022),
            (0.245 * sx, -0.175, head_z - 0.44, 0.008),
        ]
        parts.append(create_curve_tube(f"SideBackLock_{sx}", tendril_b, mat=hair_hi_mat, bevel_res=5, curve_res=6, flatness=0.68))

    # --- LUSH VOLUMINOUS BACK HAIR MANTLE + FLOWING LAYERED LOCKS (stunning in chase cam!) ---
    # 1. Soft undulating inner hair sheet curving gracefully down the back so hair looks full & silky!
    bm_m = bmesh.new()
    uv_m = bm_m.loops.layers.uv.new("UVMap")
    m_rows, m_cols = 8, 12
    m_grid = []
    for r in range(m_rows + 1):
        t = r / m_rows  # 0 at crown -> 1 at flowing wavy hem
        half_w = 0.22 + 0.11 * math.sin(t * math.pi * 0.82) - 0.08 * (t ** 2.2)
        z_r = head_z + 0.12 - 0.62 * (t ** 1.12)
        y_center = -0.18 - 0.24 * (t ** 1.15) - 0.03 * math.sin(t * 4.5)
        row_v = []
        for c in range(m_cols + 1):
            s = -1.0 + 2.0 * c / m_cols
            # Curve gently around the back of the head & drape slightly backward in the middle
            ang = s * math.radians(64)
            x_v = half_w * math.sin(ang) * 1.18
            y_v = y_center + (1.0 - math.cos(ang)) * 0.15
            z_v = z_r + (0.045 * (s * s)) * t + 0.015 * math.cos(s * 6.0) * t
            row_v.append(bm_m.verts.new((x_v, y_v, z_v)))
        m_grid.append(row_v)
    for r in range(m_rows):
        for c in range(m_cols):
            f = bm_m.faces.new((m_grid[r][c], m_grid[r][c + 1], m_grid[r + 1][c + 1], m_grid[r + 1][c]))
            for loop, uv in zip(f.loops, [(c / m_cols, 1.0 - r / m_rows), ((c + 1) / m_cols, 1.0 - r / m_rows), ((c + 1) / m_cols, 1.0 - (r + 1) / m_rows), (c / m_cols, 1.0 - (r + 1) / m_rows)]):
                loop[uv_m].uv = uv
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    # Make hair mantle solid-feeling by thickening slightly via solidify modifier applied on join or double-sided!
    mantle_obj = create_mesh_obj("BackHairMantle", bm_m, mat=hair_mat, smooth=True)
    solid = mantle_obj.modifiers.new("Solid", "SOLIDIFY")
    solid.thickness = 0.045
    solid.offset = 0.0
    bpy.context.view_layer.objects.active = mantle_obj
    bpy.ops.object.modifier_apply(modifier="Solid")
    parts.append(mantle_obj)

    # 2. Layered sculpted wavy ribbon-locks draping softly over the hair mantle!
    back_fan = [
        # (x_spread, z_drop, y_sweep, rad_scale, wave_phase, use_hi)
        ( 0.00, 0.66, -0.34, 1.25,  0.0, True),
        (-0.10, 0.62, -0.32, 1.15,  0.6, False),
        ( 0.10, 0.62, -0.32, 1.15, -0.6, False),
        (-0.20, 0.56, -0.26, 1.05,  1.2, True),
        ( 0.20, 0.56, -0.26, 1.05, -1.2, True),
        (-0.06, 0.58, -0.40, 1.02,  0.4, True),
        ( 0.06, 0.58, -0.40, 1.02, -0.4, True),
        (-0.16, 0.50, -0.36, 0.94,  1.0, False),
        ( 0.16, 0.50, -0.36, 0.94, -1.0, False),
    ]
    for i, (xs, zdrop, ysw, rsc, ph, use_hi) in enumerate(back_fan):
        lock_pts = []
        for k in range(6):
            t = k / 5.0
            wave_x = xs * (0.48 + 0.88 * t) + math.sin(t * 3.8 + ph) * 0.036
            wave_y = -0.19 + ysw * (t ** 1.12) - math.sin(t * 2.8) * 0.035
            z_k = head_z + 0.12 - zdrop * (t ** 1.14)
            r_k = (0.072 * math.sin(t * math.pi * 0.84 + 0.26) * (1.0 - 0.68 * (t ** 1.7))) * rsc
            if k == 5:
                r_k = 0.011
            lock_pts.append((wave_x, wave_y, z_k, r_k))
        lmat = hair_hi_mat if use_hi else hair_mat
        parts.append(create_curve_tube(f"BackHairLock_{i}", lock_pts, mat=lmat, bevel_res=4, curve_res=4, flatness=0.58))

    # --- CROWN / DIADEM ORNAMENT ---
    if is_star:
        # Celestial Golden Filigree Diadem + Glowing Central Star Gem + Side Mini Stars!
        diadem_pts = []
        for i in range(13):
            t = -1.0 + 2.0 * i / 12.0
            ang = t * math.radians(66)
            x = 0.205 * math.sin(ang)
            y = 0.195 * math.cos(ang) + 0.015
            z = head_z + 0.195 + 0.048 * math.cos(t * math.pi * 0.5) ** 2
            diadem_pts.append((x, y, z, 0.014 if abs(t) < 0.35 else 0.010))
        parts.append(create_curve_tube("StarDiademBand", diadem_pts, mat=gold_mat, bevel_res=4, curve_res=4))
        parts.append(create_star_3d("DiademHeroStar", outer_r=0.074, inner_r=0.032, thickness=0.030, location=(0.0, 0.215, head_z + 0.295), rotation=(math.radians(-12), 0.0, 0.0), mat=accent_mats[0]))
        for sx in (-1.0, 1.0):
            parts.append(create_star_3d(f"DiademMiniStar_{sx}", outer_r=0.042, inner_r=0.018, thickness=0.022, location=(0.105 * sx, 0.188, head_z + 0.255), rotation=(math.radians(-10), 0.0, math.radians(-22 * sx)), mat=gold_mat))
            # Delicate golden star hairpins tucked in the back hair!
            parts.append(create_star_3d(f"BackHairStar_{sx}", outer_r=0.046, inner_r=0.020, thickness=0.020, location=(0.135 * sx, -0.245, head_z + 0.06), rotation=(math.radians(15), 0.0, math.radians(24 * sx)), mat=accent_mats[0]))
    else:
        # Rainbow Floral Wreath Crown: sculpted 5-petal tiny rainbow fairy blossoms!
        vine_pts = []
        for i in range(13):
            t = -1.0 + 2.0 * i / 12.0
            ang = t * math.radians(70)
            vine_pts.append((0.208 * math.sin(ang), 0.195 * math.cos(ang) + 0.012, head_z + 0.205 + 0.030 * math.cos(t * math.pi * 0.5), 0.011))
        parts.append(create_curve_tube("FlowerVine", vine_pts, mat=gold_mat, bevel_res=4, curve_res=4))

        for fi in range(5):
            t = -0.82 + 0.41 * fi
            ang = t * math.radians(65)
            fx = 0.212 * math.sin(ang)
            fy = 0.202 * math.cos(ang) + 0.018
            fz = head_z + 0.222 + 0.032 * math.cos(t * math.pi * 0.5)
            fmat = accent_mats[fi % len(accent_mats)]
            parts.append(create_uv_sphere(f"FlowerCore_{fi}", radius=0.018, segments=10, rings=6, location=(fx, fy + 0.010, fz), mat=gold_mat))
            for pi in range(5):
                pa = 2.0 * math.pi * pi / 5.0
                parts.append(create_uv_sphere(
                    f"FlPet_{fi}_{pi}", radius=0.024, segments=10, rings=6,
                    scale=(0.85, 0.45, 1.15),
                    location=(fx + 0.026 * math.cos(pa) * math.cos(ang), fy + 0.008 - 0.026 * math.cos(pa) * math.sin(ang), fz + 0.026 * math.sin(pa)),
                    rotation=(math.radians(-14), 0.0, -ang),
                    mat=fmat,
                ))

        # Cute silk twin-loop hair bow on the back of Rainbow Fairy's hair!
        parts.append(create_uv_sphere("HairBowKnot", radius=0.034, segments=12, rings=8, location=(0.0, -0.268, head_z + 0.08), mat=gold_mat))
        for sx in (-1.0, 1.0):
            hb = [
                (0.015 * sx, -0.268, head_z + 0.08, 0.018),
                (0.095 * sx, -0.285, head_z + 0.13, 0.038),
                (0.145 * sx, -0.295, head_z + 0.08, 0.038),
                (0.090 * sx, -0.280, head_z + 0.04, 0.028),
                (0.018 * sx, -0.268, head_z + 0.075, 0.016),
            ]
            parts.append(create_curve_tube(f"HairBow_{sx}", hb, mat=accent_mats[0 if sx < 0 else 4], bevel_res=4, curve_res=5, flatness=0.36))

    return parts


# ==================== SHOWSTOPPER SCULPTED FILIGREE WINGS ====================

def _wing_camber_y(x_abs: float, z: float) -> float:
    """Graceful 3D aerodynamic sweep & gentle cupping along Y for realistic sculpted fairy wings!"""
    return -0.145 * (x_abs ** 1.65) + 0.035 * math.sin(x_abs * 2.2)


def _create_uv_wing_membrane(name: str, ctrl_2d: list[tuple[float, float]], side: float, thickness: float, mat):
    """Create a silky smooth, cambered, beveled-pillow wing membrane with clean UV mapping
    onto the 1024x1024 painted gossamer wing texture (u: root->tip, v: bottom->top)!
    """
    smooth_raw = _catmull_closed(ctrl_2d, subs=4)
    pts = [(x * side, z) for x, z in smooth_raw]
    if side < 0:
        pts.reverse()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    half_t = thickness * 0.5

    def to_uv(x, z):
        u = max(0.02, min(0.98, abs(x) / 1.48))
        v = max(0.02, min(0.98, (z + 0.82) / 1.72))
        return (u, v)

    rim = []
    mid_f, mid_b = [], []
    in_f, in_b = [], []
    for x, z in pts:
        by = _wing_camber_y(abs(x), z)
        rim.append(bm.verts.new((x, by, z)))
        mx = cx + (x - cx) * 0.82
        mz = cz + (z - cz) * 0.82
        mby = _wing_camber_y(abs(mx), mz)
        mid_f.append(bm.verts.new((mx, mby + half_t * 0.85, mz)))
        mid_b.append(bm.verts.new((mx, mby - half_t * 0.85, mz)))
        ix = cx + (x - cx) * 0.44
        iz = cz + (z - cz) * 0.44
        iby = _wing_camber_y(abs(ix), iz)
        in_f.append(bm.verts.new((ix, iby + half_t * 1.15, iz)))
        in_b.append(bm.verts.new((ix, iby - half_t * 1.15, iz)))

    cby = _wing_camber_y(abs(cx), cz)
    cf = bm.verts.new((cx, cby + half_t * 1.25, cz))
    cb = bm.verts.new((cx, cby - half_t * 1.25, cz))

    def add_face_uv(verts):
        f = bm.faces.new(verts)
        for loop in f.loops:
            loop[uv_layer].uv = to_uv(loop.vert.co.x, loop.vert.co.z)

    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        # Front face
        add_face_uv((rim[i], rim[ni], mid_f[ni], mid_f[i]))
        add_face_uv((mid_f[i], mid_f[ni], in_f[ni], in_f[i]))
        add_face_uv((in_f[i], in_f[ni], cf))
        # Back face
        add_face_uv((rim[ni], rim[i], mid_b[i], mid_b[ni]))
        add_face_uv((mid_b[ni], mid_b[i], in_b[i], in_b[ni]))
        add_face_uv((in_b[ni], in_b[i], cb))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True), smooth_raw


def build_ornate_wing(side: float, pivot_loc: tuple[float, float, float], parent, wing_mat, gold_mat, gem_mat, accent_mats: list, is_star: bool):
    """Build a showstopper scalloped butterfly/swallowtail fairy wing with painted gossamer texture,
    real 3D golden filigree rim & stained-glass branching veins, and raised 3D stars/jewels!
    """
    tag = "Right" if side > 0 else "Left"
    wing_root = create_empty(f"Wing{tag}", location=pivot_loc, parent=parent)
    parts = []

    # Sweeping arched butterfly upper wing with delicate scalloped outer margin!
    upper_ctrl = [
        (0.02,  0.03),
        (0.24,  0.34),
        (0.58,  0.64),
        (1.02,  0.84),
        (1.36,  0.86),
        (1.44,  0.68),  # Upper wingtip sweep
        (1.30,  0.52),  # Scallop 1 indent
        (1.34,  0.36),  # Scallop 2 lobe
        (1.16,  0.22),  # Scallop 2 indent
        (1.14,  0.08),  # Scallop 3 lobe
        (0.76, -0.04),
        (0.32, -0.06),
        (0.06, -0.04),
    ]
    # Graceful swallowtail lower fairy wing with delicate curled tail tip!
    lower_ctrl = [
        (0.03, -0.03),
        (0.34, -0.06),
        (0.74, -0.14),
        (0.96, -0.28),
        (0.98, -0.46),
        (0.84, -0.60),
        (0.76, -0.78),  # Swallowtail tip!
        (0.62, -0.74),
        (0.54, -0.58),
        (0.36, -0.54),
        (0.18, -0.34),
        (0.06, -0.14),
    ]

    m_up, up_curve = _create_uv_wing_membrane(f"WingUpMem_{tag}", upper_ctrl, side, thickness=0.030, mat=wing_mat)
    m_lo, lo_curve = _create_uv_wing_membrane(f"WingLoMem_{tag}", lower_ctrl, side, thickness=0.026, mat=wing_mat)
    parts.extend([m_up, m_lo])

    # Delicate raised 3D Golden Filigree Outer Rim tracing the entire upper & lower wing edges!
    for wtag, contour, rad in (("UpRim", up_curve, 0.017), ("LoRim", lo_curve, 0.015)):
        # Sample every 2nd point of the smoothed contour for crisp light-catching rim tube!
        rim_3d = []
        for x, z in contour[::2]:
            wx = x * side
            wy = _wing_camber_y(abs(x), z)
            rim_3d.append((wx, wy, z, rad))
        parts.append(create_curve_tube(f"{wtag}_{tag}", rim_3d, mat=gold_mat, bevel_res=3, curve_res=2, closed=True))

    # Graceful curved branching stained-glass golden filigree veins (proud of membrane on BOTH front & back!)
    vein_curves = [
        # Upper primary leading arch
        [(0.04, 0.02, 0.026), (0.42, 0.32, 0.022), (0.86, 0.58, 0.020), (1.32, 0.72, 0.015)],
        # Upper mid graceful swoop
        [(0.08, 0.01, 0.024), (0.48, 0.22, 0.021), (0.92, 0.36, 0.019), (1.28, 0.40, 0.014)],
        # Upper lower-branch
        [(0.12, -0.01, 0.022), (0.50, 0.09, 0.019), (0.88, 0.14, 0.017), (1.10, 0.11, 0.013)],
        # Decorative stained-glass inner curl scroll!
        [(0.42, 0.32, 0.019), (0.58, 0.48, 0.018), (0.76, 0.44, 0.017), (0.72, 0.28, 0.016)],
        # Lower wing primary swallowtail vein
        [(0.06, -0.04, 0.023), (0.36, -0.22, 0.020), (0.64, -0.46, 0.018), (0.72, -0.72, 0.013)],
        # Lower outer arch vein
        [(0.14, -0.06, 0.020), (0.52, -0.18, 0.018), (0.82, -0.34, 0.017), (0.92, -0.44, 0.013)],
    ]
    for vi, vc in enumerate(vein_curves):
        vpts = [(x * side, _wing_camber_y(abs(x), z), z, r) for (x, z, r) in vc]
        parts.append(create_curve_tube(f"Vein_{tag}_{vi}", vpts, mat=gold_mat, bevel_res=3, curve_res=3))

    # Shoulder filigree clasp medallion
    parts.append(create_uv_sphere(f"Clasp_{tag}", radius=0.055, segments=12, rings=8, scale=(0.8, 0.6, 1.3), location=(0.04 * side, -0.01, 0.0), mat=gold_mat))

    if is_star:
        # Radiant 3D faceted golden stars mounted cleanly along the celestial filigree!
        stars_spec = [
            (1.12,  0.66, 0.155, 0.078),
            (0.66,  0.42, 0.115, 0.068),
            (1.16,  0.34, 0.095, 0.062),
            (0.84,  0.14, 0.082, 0.058),
            (0.66, -0.44, 0.118, 0.068),
            (0.38, -0.26, 0.078, 0.058),
        ]
        for si, (sx, sz, sr, sth) in enumerate(stars_spec):
            wy = _wing_camber_y(sx, sz)
            parts.append(create_star_3d(
                f"WStar_{tag}_{si}", outer_r=sr, inner_r=sr * 0.43, thickness=sth,
                location=(sx * side, wy, sz),
                rotation=(0.0, math.radians(14 * side * (si % 2)), math.radians(-14 * side)),
                mat=gem_mat if si % 2 == 0 else gold_mat,
            ))
    else:
        # Glistening 3D jewel dewdrops & tiny golden stars tucked into the rainbow wing arches!
        gems_spec = [
            (1.18,  0.68, 0.056, 0),
            (1.16,  0.38, 0.050, 1),
            (0.98,  0.14, 0.046, 2),
            (0.76, -0.28, 0.048, 4),
            (0.66, -0.54, 0.050, 5),
            (0.64,  0.40, 0.044, 3),
        ]
        for gi, (gx, gz, gr, ci) in enumerate(gems_spec):
            wy = _wing_camber_y(gx, gz)
            parts.append(create_uv_sphere(
                f"WGem_{tag}_{gi}", radius=gr, segments=12, rings=8,
                scale=(1.0, 0.72, 1.25),
                location=(gx * side, wy, gz),
                mat=accent_mats[ci % len(accent_mats)],
            ))
            # Tiny golden bezel around gem
            parts.append(create_torus(
                f"WBezel_{tag}_{gi}", major_radius=gr * 1.02, minor_radius=0.011,
                major_seg=14, minor_seg=6,
                location=(gx * side, wy, gz),
                rotation=(math.radians(90), 0.0, 0.0),
                mat=gold_mat,
            ))

    join_children_to_mesh(parts, f"WingMesh{tag}", pivot=(0.0, 0.0, 0.0), parent=wing_root)
    return wing_root


# ==================== ASSEMBLE COMPLETE FAIRY ====================

def build_fairy(variant: str):
    """Build complete high-detail fairy (`star` or `rainbow`), export GLB + close-up & full previews."""
    reset_scene()
    is_star = (variant == "star")
    root = create_empty("FairyStar" if is_star else "FairyRainbow")

    # 1. Build 1024x1024 & 512x512 custom painterly textures packed directly into GLB!
    face_img = build_face_texture(variant, size=1024)
    wing_img = build_wing_texture(variant, size=1024)

    m_face = make_textured_material(f"FaceMat_{variant}", face_img, roughness=0.46, specular=0.22)
    m_skin = make_material("FairySkin", "#FFDEC7", roughness=0.48)
    m_gold = make_material("FairyGold", "#FFD84D", roughness=0.18, metallic=0.72, emission_hex="#FFC426", emission_strength=0.32)

    m_wing = make_textured_material(
        f"WingMat_{variant}",
        wing_img,
        roughness=0.18,
        metallic=0.08,
        emission_image=wing_img,
        emission_strength=0.42 if is_star else 0.36,
        double_sided=True,
        specular=0.55,
    )

    # Also make HairStarTex / HairRBTex rich from top to bottom (no pale white crown!)
    if is_star:
        hair_img = build_silk_gradient_texture("HairStarTex", (0.98, 0.80, 0.34), (1.00, 0.87, 0.48), (1.00, 0.93, 0.64), sparkle=False)
        hair_hi_img = build_silk_gradient_texture("HairStarHiTex", (1.00, 0.86, 0.44), (1.00, 0.92, 0.60), (1.00, 0.96, 0.74), sparkle=False)
        skirt_img = build_silk_gradient_texture("SkirtStarTex", (0.14, 0.26, 0.74), (0.24, 0.46, 0.94), (0.58, 0.84, 1.00), sparkle=True)
        skirt_up_img = build_silk_gradient_texture("SkirtStarUpTex", (0.22, 0.42, 0.90), (0.44, 0.74, 1.00), (0.80, 0.95, 1.00), sparkle=True)

        m_hair = make_textured_material("HairStarMat", hair_img, roughness=0.32, specular=0.48)
        m_hair_hi = make_textured_material("HairStarHiMat", hair_hi_img, roughness=0.28, specular=0.52)
        m_bodice = make_material("BodiceStar", "#1F3BA6", roughness=0.30, emission_hex="#183090", emission_strength=0.10)
        m_inner_skirt = make_textured_material("InnerSkirtStar", skirt_img, roughness=0.34, double_sided=True)
        m_petal_low = [make_textured_material("PetalStarLow", skirt_img, roughness=0.30, double_sided=True)]
        m_petal_up = [make_textured_material("PetalStarUp", skirt_up_img, roughness=0.26, emission_image=skirt_up_img, emission_strength=0.18, double_sided=True)]
        m_sleeves = [make_material("SleeveStar", "#8CCBFF", roughness=0.28, emission_hex="#6AB8FF", emission_strength=0.18)]
        m_bow = make_material("BowStar", "#6FB8FF", roughness=0.28, emission_hex="#4C9CFF", emission_strength=0.22)
        m_shoe = make_material("ShoeStar", "#2442B0", roughness=0.26)
        m_gem = make_material("GemStar", "#FFF6B0", roughness=0.10, emission_hex="#FFE85C", emission_strength=1.45)
        accent_mats = [m_gem, m_gold]
    else:
        hair_img = build_silk_gradient_texture("HairRBTex", (0.98, 0.32, 0.62), (1.00, 0.46, 0.72), (1.00, 0.62, 0.82), sparkle=False)
        hair_hi_img = build_silk_gradient_texture("HairRBHiTex", (1.00, 0.44, 0.72), (1.00, 0.58, 0.80), (1.00, 0.76, 0.86), sparkle=False)
        skirt_in_img = build_silk_gradient_texture("SkirtRBInTex", (1.00, 0.96, 0.99), (1.00, 0.84, 0.94), (0.96, 0.74, 1.00), sparkle=True)

        m_hair = make_textured_material("HairRBMat", hair_img, roughness=0.30, specular=0.48)
        m_hair_hi = make_textured_material("HairRBHiMat", hair_hi_img, roughness=0.26, specular=0.52)
        m_bodice = make_material("BodiceRB", "#FFF6FB", roughness=0.28, emission_hex="#FFEBF6", emission_strength=0.08)
        m_inner_skirt = make_textured_material("InnerSkirtRB", skirt_in_img, roughness=0.32, double_sided=True)

        rb_palette = [
            ("RBPet_Rose",   (1.00, 0.28, 0.52), (1.00, 0.68, 0.80)),
            ("RBPet_Orange", (1.00, 0.54, 0.18), (1.00, 0.82, 0.56)),
            ("RBPet_Gold",   (1.00, 0.84, 0.16), (1.00, 0.96, 0.64)),
            ("RBPet_Mint",   (0.20, 0.88, 0.52), (0.68, 0.98, 0.82)),
            ("RBPet_Sky",    (0.18, 0.74, 1.00), (0.68, 0.93, 1.00)),
            ("RBPet_Violet", (0.64, 0.34, 1.00), (0.86, 0.72, 1.00)),
        ]
        rb_silk_mats = []
        rb_gem_mats = []
        for nm, rich, pastel in rb_palette:
            tex = build_silk_gradient_texture(nm + "Tex", pastel, rich, rich, sparkle=True, size=256)
            rb_silk_mats.append(make_textured_material(nm + "Mat", tex, roughness=0.28, double_sided=True))
            hex_c = "#%02X%02X%02X" % (int(rich[0] * 255), int(rich[1] * 255), int(rich[2] * 255))
            rb_gem_mats.append(make_material(nm + "Gem", hex_c, roughness=0.14, emission_hex=hex_c, emission_strength=0.65))

        m_petal_low = rb_silk_mats
        m_petal_up = rb_silk_mats
        m_sleeves = [rb_silk_mats[0], rb_silk_mats[4]]
        m_bow = rb_silk_mats[0]
        m_shoe = make_material("ShoeRB", "#FF528E", roughness=0.26)
        m_gem = make_material("GemRB", "#6CF6FF", roughness=0.10, emission_hex="#3CEBFF", emission_strength=1.45)
        accent_mats = rb_gem_mats

    # 2. Assemble all sculpted body parts!
    body_parts = []
    body_parts.extend(create_sculpted_head(m_face, m_skin, center_z=1.36))
    body_parts.extend(create_lush_bezier_hair(m_hair, m_hair_hi, m_gold, accent_mats, is_star, head_z=1.36))
    body_parts.extend(create_sculpted_torso_and_bodice(m_skin, m_bodice, m_gold, m_sleeves, m_bow))
    body_parts.extend(create_layered_petal_skirt(m_inner_skirt, m_petal_low, m_petal_up, m_gold, is_star))
    body_parts.extend(create_arms_hands_and_wand(m_skin, m_gold, m_gem, accent_mats, is_star))
    body_parts.extend(create_graceful_legs_and_slippers(m_skin, m_shoe, m_gold))

    # Join static body cleanly into one fast node (origin at feet z = 0)
    body_mesh = join_children_to_mesh(body_parts, "BodyMesh", pivot=(0.0, 0.0, 0.0), parent=root)

    # 3. Build showstopper animated wings pivoted cleanly at shoulder blades!
    wing_pivot_r = (0.085, -0.105, 0.94)
    wing_pivot_l = (-0.085, -0.105, 0.94)
    build_ornate_wing( 1.0, wing_pivot_r, root, m_wing, m_gold, m_gem, accent_mats, is_star)
    build_ornate_wing(-1.0, wing_pivot_l, root, m_wing, m_gold, m_gem, accent_mats, is_star)

    # Print triangle count so we verify 60 FPS mobile efficiency!
    tri_total = 0
    for o in bpy.data.objects:
        if o.type == "MESH":
            tri_total += sum(len(p.vertices) - 2 for p in o.data.polygons)
    print(f"[STATS] {variant}: {tri_total} triangles total")

    # Save .blend and export GLB (with packed high-res textures!)
    blend_path = os.path.join(BLENDER_DIR, f"fairy_{variant}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    export_glb(root, os.path.join(MODELS_DIR, f"fairy_{variant}.glb"))

    # Render front 3/4, rear chase-view, AND close-up face portrait to verify craftsmanship!
    bg = "#1A2B66" if is_star else "#6EC4FF"
    render_preview(root, f"fairy_{variant}_front.png", cam_dir=(0.55, 2.35, 0.35), distance_mult=1.10, res=(720, 720), bg_hex=bg)
    render_preview(root, f"fairy_{variant}_back.png", cam_dir=(0.45, -2.35, 0.42), distance_mult=1.10, res=(720, 720), bg_hex=bg)

    # Render dedicated crisp face portrait close-up!
    head_marker = create_empty("FaceTarget", location=(0.0, 0.02, 1.38))
    tmp_box = create_uv_sphere("_tmp_box", radius=0.34, segments=8, rings=6, location=(0.0, 0.0, 0.0), parent=head_marker)
    tmp_box.hide_render = True
    render_preview(head_marker, f"fairy_{variant}_closeup.png", cam_dir=(0.28, 2.3, 0.10), distance_mult=1.35, res=(640, 640), bg_hex=bg, lens=65)
    bpy.data.objects.remove(tmp_box, do_unlink=True)
    bpy.data.objects.remove(head_marker, do_unlink=True)


if __name__ == "__main__":
    build_fairy("star")
    build_fairy("rainbow")
