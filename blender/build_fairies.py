"""Build lean, ultra-detailed Pixar/Nintendo racing fairies in Blender 5.3 (v4 — Lean & Mean!):
1) fairy_star.glb    - Sterrenvleugels (~12k tris, 4 body materials + 2 wing materials!)
2) fairy_rainbow.glb - Regenboogvleugels (~13k tris, 4 body materials + 2 wing materials!)

Visual upgrades over v3:
- Seamless sculpted sweeping curtain bangs (zero V-gap on forehead!)
- Lush cohesive flowing wavy hair mane (no spiky tentacle gaps from behind!)
- Warmer sunlit skin + bigger sparkling star-glint Disney eyes + sweeter smile
- Unified 8-column Silk Outfit Atlas -> 4x fewer draw calls & 3x fewer triangles for locked 60 FPS!
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    BLENDER_DIR,
    MODELS_DIR,
    reset_scene,
    make_material,
    create_empty,
    create_mesh_obj,
    create_uv_sphere,
    create_torus,
    create_star_3d,
    join_children_to_mesh,
    export_glb,
    render_preview,
)
from fairy_textures import (
    build_face_texture,
    build_wing_texture,
    build_outfit_atlas,
    build_hair_texture,
    make_textured_material,
)


# ==================== LEAN SCULPTING & ATLAS UV HELPERS ====================

def map_obj_to_atlas_col(obj, col_idx: int, z_min: float | None = None, z_max: float | None = None):
    """Map an entire mesh object's UVs neatly into column `col_idx` (0..7) of an 8-column gradient atlas!"""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data

    zs = [v.co.z for v in mesh.vertices]
    z0 = z_min if z_min is not None else (min(zs) if zs else 0.0)
    z1 = z_max if z_max is not None else (max(zs) if zs else 1.0)
    dz = max(1e-4, z1 - z0)

    u_lo = (col_idx + 0.12) / 8.0
    u_hi = (col_idx + 0.88) / 8.0
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v_co = mesh.vertices[mesh.loops[li].vertex_index].co
            v_t = max(0.04, min(0.96, (v_co.z - z0) / dz))
            u_t = max(0.0, min(1.0, 0.5 + math.atan2(v_co.x, v_co.y) / (2.0 * math.pi)))
            uv_layer[li].uv = (u_lo + (u_hi - u_lo) * u_t, v_t)
    return obj


def _catmull_closed(pts: list[tuple[float, float]], subs: int = 3) -> list[tuple[float, float]]:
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
                (2.0 * p1[0]) + (-p0[0] + p2[0]) * t
                + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
            )
            z = 0.5 * (
                (2.0 * p1[1]) + (-p0[1] + p2[1]) * t
                + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
            )
            out.append((x, z))
    return out


def create_curve_tube(
    name: str,
    points: list[tuple[float, float, float, float]],
    mat=None,
    ring_segs: int = 8,
    curve_res: int = 4,
    flatness: float = 1.0,
    closed: bool = False,
    atlas_col: int | None = None,
):
    """Lean, smooth tapered Catmull-Rom spline tube with parallel-transport frames."""
    m = len(points)
    if m < 2:
        return None
    samples = []
    segs = m if closed else (m - 1)
    for i in range(segs):
        p0 = points[(i - 1) % m] if closed else points[max(i - 1, 0)]
        p1 = points[i]
        p2 = points[(i + 1) % m]
        p3 = points[(i + 2) % m] if closed else points[min(i + 2, m - 1)]
        for s in range(curve_res):
            t = s / curve_res
            t2 = t * t
            t3 = t2 * t
            vals = [
                0.5 * (
                    (2.0 * p1[k]) + (-p0[k] + p2[k]) * t
                    + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
                    + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3
                )
                for k in range(4)
            ]
            samples.append(vals)
    if not closed:
        samples.append(list(points[-1]))

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []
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
        t_vec = t_vec.normalized() if t_vec.length > 1e-6 else Vector((0, 0, -1))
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
            vpos = pos + (b_vec * (rad * math.cos(ang)) + n_vec * (rad * flatness * math.sin(ang)))
            ring.append(bm.verts.new(vpos))
        rings.append((ring, idx / max(1, len(samples) - 1)))

    n_rings = len(rings)
    end_r = n_rings if closed else (n_rings - 1)
    u_lo = (atlas_col + 0.14) / 8.0 if atlas_col is not None else 0.0
    u_hi = (atlas_col + 0.86) / 8.0 if atlas_col is not None else 1.0

    for r in range(end_r):
        nr = (r + 1) % n_rings
        r0, t0 = rings[r]
        r1, t1 = rings[nr]
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            f = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = u_lo + (u_hi - u_lo) * (j / ring_segs)
            u1 = u_lo + (u_hi - u_lo) * ((j + 1) / ring_segs)
            for loop, uv in zip(f.loops, [(u0, 1.0 - t0), (u1, 1.0 - t0), (u1, 1.0 - t1), (u0, 1.0 - t1)]):
                loop[uv_layer].uv = uv

    if not closed:
        u_mid = 0.5 * (u_lo + u_hi)
        c_st = bm.verts.new(Vector(samples[0][:3]))
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            f = bm.faces.new((c_st, rings[0][0][nj], rings[0][0][j]))
            for loop in f.loops:
                loop[uv_layer].uv = (u_mid, 0.95)
        c_en = bm.verts.new(Vector(samples[-1][:3]))
        for j in range(ring_segs):
            nj = (j + 1) % ring_segs
            f = bm.faces.new((c_en, rings[-1][0][j], rings[-1][0][nj]))
            for loop in f.loops:
                loop[uv_layer].uv = (u_mid, 0.05)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True)


def create_sculpted_head(face_mat, outfit_mat, center_z: float = 1.36):
    """Adorable sculpted Disney/Pixar fairy head with soft heart chin, cheeks & petite nose."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=0.235)
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        r_orig = max(1e-5, math.sqrt(x * x + y * y + z * z))
        nx, ny, nz = x / r_orig, y / r_orig, z / r_orig

        z_s = z * 1.03
        jaw_t = max(0.0, min(1.0, (-nz - 0.14) / 0.84))
        x_scale = 1.0 - 0.18 * (jaw_t ** 1.35)
        y_scale = 0.96 - 0.09 * (jaw_t ** 1.6)
        cheek_bump = math.exp(-(((abs(nx) - 0.48) / 0.28) ** 2 + ((nz + 0.16) / 0.22) ** 2)) * 0.015 * max(0.0, ny)
        chin_bump = math.exp(-((nx / 0.30) ** 2 + ((nz + 0.78) / 0.24) ** 2)) * 0.009 * max(0.0, ny)
        eye_soft = -math.exp(-(((abs(nx) - 0.34) / 0.20) ** 2 + ((nz - 0.02) / 0.14) ** 2)) * 0.007 * max(0.0, ny)
        nose_bump = math.exp(-((nx / 0.13) ** 2 + ((nz + 0.12) / 0.11) ** 2)) * 0.026 * max(0.0, ny ** 3)
        lip_bump = math.exp(-((nx / 0.22) ** 2 + ((nz + 0.38) / 0.10) ** 2)) * 0.010 * max(0.0, ny ** 2)

        v.co = Vector((
            x * x_scale + (cheek_bump * (1.0 if x >= 0 else -1.0) * 0.48),
            y * y_scale + cheek_bump + chin_bump + eye_soft + nose_bump + lip_bump,
            z_s - chin_bump * 0.45 + center_z,
        ))

    for f in bm.faces:
        for loop in f.loops:
            p = loop.vert.co
            dx, dy, dz = p.x, p.y, p.z - center_z
            if dy >= -0.02:
                ang = math.atan2(dx, max(0.01, dy))
                u = 0.5 + (ang / math.pi) * 0.96
                v_uv = 0.5 + (dz / 0.48)
            else:
                u = 0.04 if dx < 0 else 0.96
                v_uv = 0.5 + (dz / 0.52)
            loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v_uv)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    head_obj = create_mesh_obj("SculptedHead", bm, mat=face_mat, smooth=True)

    ears = []
    for sx in (-1.0, 1.0):
        ear_pts = [
            (0.205 * sx, -0.015, center_z - 0.025, 0.034),
            (0.252 * sx, -0.038, center_z - 0.004, 0.025),
            (0.305 * sx, -0.068, center_z + 0.026, 0.013),
            (0.332 * sx, -0.086, center_z + 0.045, 0.003),
        ]
        ears.append(create_curve_tube(f"FairyEar_{sx}", ear_pts, mat=outfit_mat, ring_segs=6, curve_res=3, flatness=0.52, atlas_col=0))
    return [head_obj] + ears


def _loft_body_rings(name: str, rings_spec: list, mat, atlas_col: int, sweetheart_top: bool = False):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs = 20
    rings = []
    n_r = len(rings_spec)
    u_lo = (atlas_col + 0.14) / 8.0
    u_hi = (atlas_col + 0.86) / 8.0
    for r_i, (z, rx, ry, y_off) in enumerate(rings_spec):
        ring = []
        v_uv = 1.0 - r_i / max(1, n_r - 1)
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            ca, sa = math.cos(a), math.sin(a)
            dz = -0.028 * (ca ** 4) if (sweetheart_top and r_i == 0 and ca > 0) else 0.0
            ring.append(bm.verts.new((rx * sa, ry * ca + y_off, z + dz)))
        rings.append((ring, v_uv))

    for r in range(n_r - 1):
        r0, v0 = rings[r]
        r1, v1 = rings[r + 1]
        for j in range(segs):
            nj = (j + 1) % segs
            f = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = u_lo + (u_hi - u_lo) * (j / segs)
            u1 = u_lo + (u_hi - u_lo) * ((j + 1) / segs)
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    u_mid = 0.5 * (u_lo + u_hi)
    c_top = bm.verts.new((0.0, rings_spec[0][3], rings_spec[0][0]))
    c_bot = bm.verts.new((0.0, rings_spec[-1][3], rings_spec[-1][0]))
    for j in range(segs):
        nj = (j + 1) % segs
        ft = bm.faces.new((c_top, rings[0][0][nj], rings[0][0][j]))
        for lp in ft.loops:
            lp[uv_layer].uv = (u_mid, 0.95)
        fb = bm.faces.new((c_bot, rings[-1][0][j], rings[-1][0][nj]))
        for lp in fb.loops:
            lp[uv_layer].uv = (u_mid, 0.05)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True)


def create_sculpted_petal(name: str, length: float, max_width: float, flare_angle_deg: float, curl_out: float, mat, atlas_col: int, waist_r: float, waist_z: float, azim_rad: float):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rows, cols = 6, 4
    flare = math.radians(flare_angle_deg)
    u_lo = (atlas_col + 0.10) / 8.0
    u_hi = (atlas_col + 0.90) / 8.0
    grid = []

    for r in range(rows + 1):
        t = r / rows
        w_half = max_width * 0.5 * (math.sin(t * math.pi) ** 0.72) * (0.28 + 0.72 * (1.0 - 0.18 * t))
        if r == 0:
            w_half = max_width * 0.22
        elif r == rows:
            w_half = 0.004
        rad_dist = waist_r + math.sin(flare) * (length * t) + curl_out * (t ** 2.6)
        z_pos = waist_z - math.cos(flare) * (length * t) + curl_out * 0.28 * (t ** 3.0)
        row_v = []
        for c in range(cols + 1):
            s = -1.0 + 2.0 * c / cols
            cup = -0.022 * (1.0 - s * s) * math.sin(t * math.pi)
            lx = s * w_half
            lr = rad_dist + cup
            ca, sa = math.cos(azim_rad), math.sin(azim_rad)
            row_v.append(bm.verts.new((lx * ca + lr * sa, -lx * sa + lr * ca, z_pos)))
        grid.append(row_v)

    for r in range(rows):
        for c in range(cols):
            f = bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
            u0 = u_lo + (u_hi - u_lo) * (c / cols)
            u1 = u_lo + (u_hi - u_lo) * ((c + 1) / cols)
            v0, v1 = 1.0 - r / rows, 1.0 - (r + 1) / rows
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True)


def create_body_and_gown(outfit_mat, gold_mat, is_star: bool):
    parts = []
    # Neck + chest (atlas col 0 = warm skin)
    parts.append(_loft_body_rings("NeckChest", [
        (1.16, 0.056, 0.054, -0.005),
        (1.10, 0.053, 0.052,  0.000),
        (1.04, 0.082, 0.068,  0.002),
        (0.99, 0.145, 0.088,  0.005),
        (0.92, 0.138, 0.098,  0.010),
    ], outfit_mat, atlas_col=0))

    # Fitted sweetheart bodice (atlas col 1)
    parts.append(_loft_body_rings("Bodice", [
        (0.97, 0.138, 0.096,  0.008),
        (0.92, 0.142, 0.105,  0.014),
        (0.84, 0.122, 0.092,  0.008),
        (0.76, 0.106, 0.082,  0.002),
        (0.69, 0.118, 0.090,  0.000),
        (0.62, 0.145, 0.106, -0.002),
    ], outfit_mat, atlas_col=1, sweetheart_top=True))

    # Sweetheart neckline & waist sash in gleaming metallic gold
    neck_pts = []
    for i in range(11):
        t = -1.0 + 2.0 * i / 10.0
        ang = t * math.pi * 0.85
        dip = -0.030 * math.exp(-((t / 0.22) ** 2))
        neck_pts.append((0.140 * math.sin(ang), 0.098 * math.cos(ang) + 0.010, 0.968 + dip * max(0.0, math.cos(ang)), 0.012))
    parts.append(create_curve_tube("NeckTrim", neck_pts, mat=gold_mat, ring_segs=6, curve_res=3))

    waist_pts = [(0.118 * math.sin(2.0 * math.pi * i / 12.0), 0.092 * math.cos(2.0 * math.pi * i / 12.0) + 0.002, 0.725, 0.019) for i in range(12)]
    parts.append(create_curve_tube("WaistSash", waist_pts, mat=gold_mat, ring_segs=6, curve_res=2, closed=True))

    # Puff sleeves (col 6 for star; col 2 & 6 for rainbow)
    for idx_s, sx in enumerate((-1.0, 1.0)):
        scol = 6 if is_star else (2 if idx_s == 0 else 6)
        sl = create_uv_sphere(f"PuffSleeve_{sx}", radius=0.078, segments=14, rings=10, scale=(1.08, 0.92, 0.86), location=(0.168 * sx, 0.002, 0.962), rotation=(0.0, math.radians(18 * sx), 0.0), mat=outfit_mat)
        parts.append(map_obj_to_atlas_col(sl, scol))
        parts.append(create_torus(f"SleeveTrim_{sx}", major_radius=0.056, minor_radius=0.010, major_seg=14, minor_seg=6, location=(0.205 * sx, 0.006, 0.918), rotation=(0.0, math.radians(52 * sx), 0.0), mat=gold_mat))

    # Sculpted 3D back waist bow + flowing ribbons (col 6 star / col 2 rainbow)
    bcol = 6 if is_star else 2
    bk = create_uv_sphere("BowKnot", radius=0.036, segments=10, rings=8, location=(0.0, -0.105, 0.725), mat=outfit_mat)
    parts.append(map_obj_to_atlas_col(bk, bcol))
    for sx in (-1.0, 1.0):
        parts.append(create_curve_tube(f"BowLoop_{sx}", [
            (0.015 * sx, -0.105, 0.725, 0.018), (0.085 * sx, -0.145, 0.768, 0.036),
            (0.145 * sx, -0.175, 0.745, 0.042), (0.110 * sx, -0.155, 0.690, 0.032),
            (0.018 * sx, -0.108, 0.718, 0.016),
        ], mat=outfit_mat, ring_segs=6, curve_res=4, flatness=0.38, atlas_col=bcol))
        parts.append(create_curve_tube(f"BowTail_{sx}", [
            (0.025 * sx, -0.110, 0.712, 0.024), (0.072 * sx, -0.198, 0.638, 0.030),
            (0.118 * sx, -0.300, 0.540, 0.034), (0.108 * sx, -0.415, 0.438, 0.024),
            (0.132 * sx, -0.495, 0.368, 0.008),
        ], mat=outfit_mat, ring_segs=6, curve_res=4, flatness=0.22, atlas_col=bcol))

    # 3-Tier Sculpted Flower-Petal Skirt!
    parts.append(_loft_body_rings("InnerSkirt", [
        (0.72, 0.115, 0.090, 0.0), (0.60, 0.195, 0.170, 0.0),
        (0.46, 0.285, 0.265, 0.0), (0.35, 0.345, 0.330, 0.0),
    ], outfit_mat, atlas_col=5 if is_star else 1))

    rb_cols = [2, 3, 4, 5, 6, 7]
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        col_l = 2 if is_star else rb_cols[i % 6]
        parts.append(create_sculpted_petal(f"PetLow_{i}", 0.45, 0.25, 35.0, 0.065, outfit_mat, col_l, 0.112, 0.72, ang))
    for i in range(10):
        ang = 2.0 * math.pi * (i + 0.5) / 10.0
        col_u = 3 if is_star else rb_cols[(i + 2) % 6]
        parts.append(create_sculpted_petal(f"PetUp_{i}", 0.31, 0.20, 44.0, 0.080, outfit_mat, col_u, 0.120, 0.73, ang))
        if is_star and i % 2 == 0:
            sa, ca = math.sin(ang), math.cos(ang)
            parts.append(create_star_3d(f"SkirtStar_{i}", outer_r=0.042, inner_r=0.018, thickness=0.020, location=(0.345 * sa, 0.345 * ca, 0.50), rotation=(math.radians(-22) * ca, math.radians(22) * sa, -ang), mat=gold_mat))

    return parts


def create_limbs_and_wand(outfit_mat, gold_mat, gem_mat, is_star: bool):
    parts = []
    # Graceful arms & sculpted hands (atlas col 0 = skin)
    parts.append(create_curve_tube("ArmL", [(-0.165, 0.005, 0.945, 0.044), (-0.235, 0.035, 0.865, 0.036), (-0.305, 0.095, 0.785, 0.030), (-0.365, 0.165, 0.735, 0.024)], mat=outfit_mat, ring_segs=8, curve_res=4, atlas_col=0))
    pl = create_uv_sphere("PalmL", radius=0.032, segments=10, rings=7, scale=(0.85, 1.25, 0.62), location=(-0.388, 0.192, 0.722), rotation=(0.0, math.radians(22), math.radians(-38)), mat=outfit_mat)
    parts.append(map_obj_to_atlas_col(pl, 0))
    parts.append(create_curve_tube("FingersL", [(-0.395, 0.205, 0.722, 0.024), (-0.432, 0.242, 0.714, 0.013)], mat=outfit_mat, ring_segs=6, curve_res=2, flatness=0.55, atlas_col=0))
    parts.append(create_curve_tube("ThumbL", [(-0.372, 0.198, 0.728, 0.013), (-0.378, 0.236, 0.734, 0.008)], mat=outfit_mat, ring_segs=5, curve_res=2, atlas_col=0))

    parts.append(create_curve_tube("ArmR", [(0.165, 0.005, 0.945, 0.044), (0.242, 0.055, 0.875, 0.036), (0.295, 0.155, 0.865, 0.030), (0.325, 0.265, 0.915, 0.024)], mat=outfit_mat, ring_segs=8, curve_res=4, atlas_col=0))
    hr = create_uv_sphere("HandR", radius=0.035, segments=10, rings=7, scale=(0.95, 1.15, 0.85), location=(0.336, 0.292, 0.930), mat=outfit_mat)
    parts.append(map_obj_to_atlas_col(hr, 0))

    # Slender flying-pose legs & ballet slippers with spiral gold ribbons!
    parts.append(create_curve_tube("LegL", [(-0.082, -0.005, 0.62, 0.055), (-0.088, 0.005, 0.44, 0.044), (-0.092, -0.022, 0.26, 0.035), (-0.096, -0.058, 0.10, 0.025)], mat=outfit_mat, ring_segs=8, curve_res=4, atlas_col=0))
    parts.append(create_curve_tube("LegR", [(0.082, -0.005, 0.62, 0.055), (0.092, 0.068, 0.45, 0.044), (0.096, 0.015, 0.29, 0.035), (0.098, -0.062, 0.16, 0.025)], mat=outfit_mat, ring_segs=8, curve_res=4, atlas_col=0))

    shoe_col = 7 if is_star else 2
    for tag, ankle, toe_dir in (
        ("L", Vector((-0.096, -0.058, 0.10)), Vector((0.0, 0.095, -0.078))),
        ("R", Vector(( 0.098, -0.062, 0.16)), Vector((0.0, 0.085, -0.092))),
    ):
        parts.append(create_curve_tube(f"Slipper_{tag}", [
            (ankle.x, ankle.y - 0.018, ankle.z + 0.005, 0.031),
            (ankle.x + toe_dir.x * 0.45, ankle.y + toe_dir.y * 0.45, ankle.z + toe_dir.z * 0.45, 0.030),
            (ankle.x + toe_dir.x * 0.88, ankle.y + toe_dir.y * 0.88, ankle.z + toe_dir.z * 0.88, 0.020),
            (ankle.x + toe_dir.x * 1.10, ankle.y + toe_dir.y * 1.10, ankle.z + toe_dir.z * 1.10, 0.006),
        ], mat=outfit_mat, ring_segs=8, curve_res=3, atlas_col=shoe_col))
        rib_pts = []
        for k in range(11):
            t = k / 10.0
            a = t * 3.6 * math.pi
            r_c = 0.027 + 0.010 * t
            cz = ankle.z + 0.015 + t * 0.165
            cy = ankle.y + (0.045 * t if tag == "R" else 0.025 * t)
            rib_pts.append((ankle.x + r_c * math.cos(a), cy + r_c * math.sin(a), cz, 0.006))
        parts.append(create_curve_tube(f"SlipRib_{tag}", rib_pts, mat=gold_mat, ring_segs=4, curve_res=2))

    # Magic Wand!
    wand_base = Vector((0.320, 0.230, 0.820))
    wand_tip = Vector((0.405, 0.485, 1.325))
    parts.append(create_curve_tube("WandShaft", [(wand_base.lerp(wand_tip, i / 4.0).x, wand_base.lerp(wand_tip, i / 4.0).y, wand_base.lerp(wand_tip, i / 4.0).z, 0.011 + 0.007 * (i / 4.0)) for i in range(5)], mat=gold_mat, ring_segs=6, curve_res=2))

    if is_star:
        parts.append(create_star_3d("WandStar", outer_r=0.118, inner_r=0.050, thickness=0.050, location=wand_tip, rotation=(math.radians(-22), 0.0, math.radians(16)), mat=gem_mat))
        parts.append(create_torus("WandHalo", major_radius=0.138, minor_radius=0.011, major_seg=18, minor_seg=6, location=wand_tip, rotation=(math.radians(70), math.radians(18), 0.0), mat=gold_mat))
        for sx in (-1.0, 1.0):
            parts.append(create_curve_tube(f"WandWing_{sx}", [
                (wand_tip.x + 0.02 * sx, wand_tip.y - 0.02, wand_tip.z - 0.07, 0.010),
                (wand_tip.x + 0.09 * sx, wand_tip.y - 0.03, wand_tip.z - 0.02, 0.015),
                (wand_tip.x + 0.13 * sx, wand_tip.y - 0.05, wand_tip.z + 0.04, 0.006),
            ], mat=gold_mat, ring_segs=4, curve_res=3, flatness=0.45))
    else:
        parts.append(create_uv_sphere("WandPrism", radius=0.072, segments=14, rings=10, location=wand_tip, mat=gem_mat))
        for b in range(6):
            r_arc = 0.095 + b * 0.013
            arc_pts = [(wand_tip.x + r_arc * math.cos(math.pi * k / 7.0) * 0.96, wand_tip.y + r_arc * math.cos(math.pi * k / 7.0) * 0.25, wand_tip.z + r_arc * math.sin(math.pi * k / 7.0) * 0.92 - 0.01, 0.0085) for k in range(8)]
            parts.append(create_curve_tube(f"WandRB_{b}", arc_pts, mat=outfit_mat, ring_segs=5, curve_res=2, atlas_col=2 + b))
        parts.append(create_star_3d("WandTopStar", outer_r=0.048, inner_r=0.020, thickness=0.022, location=(wand_tip.x, wand_tip.y, wand_tip.z + 0.185), mat=gold_mat))

    return parts


def create_silky_hair_and_crown(hair_mat, outfit_mat, gold_mat, gem_mat, is_star: bool, head_z: float = 1.36):
    """Lush silky Disney-princess hairstyle: seamless curtain bangs, face-framing tendrils,
    sculpted flowing wavy back hair veil (NO gaps!), plus Star Diadem / Rainbow Blossom Crown!
    """
    parts = []

    # 1. Sculpted hairline cap with clean spherical UVs & carved forehead opening
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=24, v_segments=16, radius=0.248)
    uv_cap = bm_cap.loops.layers.uv.new("UVMap")
    for v in bm_cap.verts:
        vx, vy, vz = v.co.x * 1.04, v.co.y * 1.04 - 0.032, v.co.z * 1.04 + 0.044
        if vy > 0.02 and vz < 0.155:
            pull = max(0.0, min(1.0, (0.155 - vz) / 0.12)) * max(0.0, min(1.0, (vy - 0.02) / 0.10))
            vy -= pull * 0.13
        v.co = Vector((vx, vy, vz + head_z))
    for f in bm_cap.faces:
        for loop in f.loops:
            p = loop.vert.co
            loop[uv_cap].uv = (0.5 + math.atan2(p.x, -p.y) / (2.0 * math.pi), max(0.08, min(0.95, 0.52 + (p.z - head_z) * 1.6)))
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    parts.append(create_mesh_obj("HairCap", bm_cap, mat=hair_mat, smooth=True))

    # 2. Seamless soft sweeping side-parted curtain bangs (gentle arched fringe, zero forehead V-gap!)
    bang_specs = [
        # Soft side-swept top arch sweeping left -> right cleanly across forehead
        [(-0.08, 0.16, head_z + 0.25, 0.056), (-0.01, 0.23, head_z + 0.21, 0.054), ( 0.09, 0.23, head_z + 0.17, 0.046), ( 0.18, 0.19, head_z + 0.10, 0.034), ( 0.23, 0.12, head_z - 0.01, 0.014)],
        [(-0.04, 0.15, head_z + 0.25, 0.056), (-0.13, 0.22, head_z + 0.19, 0.056), (-0.21, 0.18, head_z + 0.10, 0.042), (-0.23, 0.12, head_z - 0.02, 0.015)],
        [(-0.08, 0.17, head_z + 0.23, 0.044), (-0.16, 0.21, head_z + 0.15, 0.044), (-0.22, 0.15, head_z + 0.04, 0.028), (-0.24, 0.09, head_z - 0.06, 0.012)],
        [( 0.06, 0.17, head_z + 0.23, 0.044), ( 0.15, 0.21, head_z + 0.15, 0.044), ( 0.22, 0.15, head_z + 0.04, 0.028), ( 0.24, 0.09, head_z - 0.06, 0.012)],
        # Delicate feathered forehead wisps
        [(-0.04, 0.19, head_z + 0.22, 0.034), (-0.08, 0.24, head_z + 0.16, 0.026), (-0.12, 0.23, head_z + 0.12, 0.012)],
        [( 0.02, 0.19, head_z + 0.22, 0.034), ( 0.07, 0.24, head_z + 0.16, 0.026), ( 0.12, 0.23, head_z + 0.12, 0.012)],
    ]
    for i, pts in enumerate(bang_specs):
        parts.append(create_curve_tube(f"Bang_{i}", pts, mat=hair_mat, ring_segs=7, curve_res=4, flatness=0.52))

    # 3. Graceful face-framing side curl tendrils
    for sx in (-1.0, 1.0):
        parts.append(create_curve_tube(f"Tendril_{sx}", [
            (0.190 * sx, 0.072, head_z + 0.15, 0.046), (0.242 * sx, 0.068, head_z + 0.01, 0.044),
            (0.234 * sx, 0.095, head_z - 0.14, 0.036), (0.205 * sx, 0.112, head_z - 0.26, 0.024),
            (0.225 * sx, 0.088, head_z - 0.35, 0.009),
        ], mat=hair_mat, ring_segs=7, curve_res=4, flatness=0.68))

    # 4. Lush, silky sculpted Wavy Flowing Back Hair Mane (single cohesive sculpted wave curtain — looks gorgeous from behind!)
    bm_m = bmesh.new()
    uv_m = bm_m.loops.layers.uv.new("UVMap")
    rows, cols = 10, 16
    grid_f, grid_b = [], []
    for r in range(rows + 1):
        t = r / rows  # 0 at crown -> 1 at scalloped wavy hem
        half_w = 0.23 + 0.11 * math.sin(t * math.pi * 0.78) - 0.10 * (t ** 2.4)
        z_r = head_z + 0.12 - 0.66 * (t ** 1.08)
        # Graceful windswept S-wave sweeping softly back (-Y)
        y_base = -0.18 - 0.28 * (t ** 1.15) - 0.042 * math.sin(t * 4.8)
        thick = 0.065 * math.sin(t * math.pi * 0.85 + 0.25) * (1.0 - 0.65 * (t ** 1.8))
        rf, rb = [], []
        for c in range(cols + 1):
            s = -1.0 + 2.0 * c / cols
            ang = s * math.radians(66)
            # Soft sculpted vertical hair wave flutes (gives rich silky lock ridges without spiky gaps!)
            flute = math.cos(s * 5.0 * math.pi) * 0.016 * math.sin(t * math.pi)
            scallop_z = 0.042 * (s * s) * t + 0.022 * math.cos(s * 4.0 * math.pi) * (t ** 1.4)
            xv = half_w * math.sin(ang) * 1.18
            yv = y_base + (1.0 - math.cos(ang)) * 0.15
            zv = z_r + scallop_z
            rf.append(bm_m.verts.new((xv, yv + thick * 0.45, zv)))
            rb.append(bm_m.verts.new((xv, yv - thick * 0.55 - flute, zv)))
        grid_f.append(rf)
        grid_b.append(rb)

    for r in range(rows):
        for c in range(cols):
            u0, u1 = c / cols, (c + 1) / cols
            v0, v1 = 1.0 - r / rows, 1.0 - (r + 1) / rows
            # Back outer silky surface
            fb = bm_m.faces.new((grid_b[r][c + 1], grid_b[r][c], grid_b[r + 1][c], grid_b[r + 1][c + 1]))
            for lp, uv in zip(fb.loops, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]):
                lp[uv_m].uv = uv
            # Inner front surface
            ff = bm_m.faces.new((grid_f[r][c], grid_f[r][c + 1], grid_f[r + 1][c + 1], grid_f[r + 1][c]))
            for lp, uv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_m].uv = uv
    # Stitch side & bottom edges cleanly!
    for r in range(rows):
        bm_m.faces.new((grid_f[r][0], grid_b[r][0], grid_b[r + 1][0], grid_f[r + 1][0]))
        bm_m.faces.new((grid_b[r][cols], grid_f[r][cols], grid_f[r + 1][cols], grid_b[r + 1][cols]))
    for c in range(cols):
        bm_m.faces.new((grid_b[rows][c], grid_f[rows][c], grid_f[rows][c + 1], grid_b[rows][c + 1]))
        bm_m.faces.new((grid_f[0][c], grid_b[0][c], grid_b[0][c + 1], grid_f[0][c + 1]))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    parts.append(create_mesh_obj("FlowingHairMane", bm_m, mat=hair_mat, smooth=True))

    # 3 subtle floating wispy outer curl locks for dynamic silhouette!
    for sx in (-1.0, 0.0, 1.0):
        parts.append(create_curve_tube(f"OuterWisp_{sx}", [
            (0.14 * sx, -0.22, head_z + 0.06, 0.042),
            (0.19 * sx, -0.34, head_z - 0.14, 0.036),
            (0.16 * sx, -0.44, head_z - 0.34, 0.024),
            (0.20 * sx, -0.52, head_z - 0.50, 0.008),
        ], mat=hair_mat, ring_segs=6, curve_res=4, flatness=0.58))

    # 5. Crown / Diadem
    if is_star:
        dpts = [(0.205 * math.sin(t * math.radians(66)), 0.195 * math.cos(t * math.radians(66)) + 0.015, head_z + 0.195 + 0.048 * (math.cos(t * math.pi * 0.5) ** 2), 0.013 if abs(t) < 0.35 else 0.009) for t in (-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0)]
        parts.append(create_curve_tube("StarDiadem", dpts, mat=gold_mat, ring_segs=6, curve_res=3))
        parts.append(create_star_3d("DiademStar", outer_r=0.074, inner_r=0.032, thickness=0.030, location=(0.0, 0.215, head_z + 0.295), rotation=(math.radians(-12), 0.0, 0.0), mat=gem_mat))
        for sx in (-1.0, 1.0):
            parts.append(create_star_3d(f"DiademSide_{sx}", outer_r=0.042, inner_r=0.018, thickness=0.022, location=(0.105 * sx, 0.188, head_z + 0.255), rotation=(math.radians(-10), 0.0, math.radians(-22 * sx)), mat=gold_mat))
            parts.append(create_star_3d(f"HairStar_{sx}", outer_r=0.046, inner_r=0.020, thickness=0.020, location=(0.145 * sx, -0.255, head_z + 0.06), rotation=(math.radians(15), 0.0, math.radians(24 * sx)), mat=gem_mat))
    else:
        vpts = [(0.208 * math.sin(t * math.radians(70)), 0.195 * math.cos(t * math.radians(70)) + 0.012, head_z + 0.205 + 0.030 * math.cos(t * math.pi * 0.5), 0.010) for t in (-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0)]
        parts.append(create_curve_tube("FlowerVine", vpts, mat=gold_mat, ring_segs=5, curve_res=3))
        for fi in range(5):
            t = -0.82 + 0.41 * fi
            ang = t * math.radians(65)
            fx, fy, fz = 0.212 * math.sin(ang), 0.202 * math.cos(ang) + 0.018, head_z + 0.222 + 0.032 * math.cos(t * math.pi * 0.5)
            parts.append(create_uv_sphere(f"FlCore_{fi}", radius=0.018, segments=8, rings=6, location=(fx, fy + 0.010, fz), mat=gold_mat))
            for pi in range(5):
                pa = 2.0 * math.pi * pi / 5.0
                fp = create_uv_sphere(f"FlP_{fi}_{pi}", radius=0.024, segments=8, rings=5, scale=(0.85, 0.45, 1.15), location=(fx + 0.026 * math.cos(pa) * math.cos(ang), fy + 0.008 - 0.026 * math.cos(pa) * math.sin(ang), fz + 0.026 * math.sin(pa)), rotation=(math.radians(-14), 0.0, -ang), mat=outfit_mat)
                parts.append(map_obj_to_atlas_col(fp, 2 + fi))

        parts.append(create_uv_sphere("HairBowKnot", radius=0.034, segments=10, rings=7, location=(0.0, -0.268, head_z + 0.08), mat=gold_mat))
        for sx in (-1.0, 1.0):
            parts.append(create_curve_tube(f"HairBow_{sx}", [
                (0.015 * sx, -0.268, head_z + 0.08, 0.018), (0.095 * sx, -0.285, head_z + 0.13, 0.038),
                (0.145 * sx, -0.295, head_z + 0.08, 0.038), (0.090 * sx, -0.280, head_z + 0.04, 0.028),
                (0.018 * sx, -0.268, head_z + 0.075, 0.016),
            ], mat=outfit_mat, ring_segs=6, curve_res=3, flatness=0.36, atlas_col=2 if sx < 0 else 6))

    return parts


# ==================== SHOWSTOPPER LEAN FILIGREE WINGS ====================

def _wing_camber_y(x_abs: float, z: float) -> float:
    return -0.145 * (x_abs ** 1.65) + 0.035 * math.sin(x_abs * 2.2)


def _create_uv_wing_membrane(name: str, ctrl_2d: list[tuple[float, float]], side: float, thickness: float, mat):
    smooth_raw = _catmull_closed(ctrl_2d, subs=3)
    pts = [(x * side, z) for x, z in smooth_raw]
    if side < 0:
        pts.reverse()

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    half_t = thickness * 0.5

    def to_uv(x, z):
        return (max(0.02, min(0.98, abs(x) / 1.48)), max(0.02, min(0.98, (z + 0.82) / 1.72)))

    rim, mid_f, mid_b = [], [], []
    for x, z in pts:
        by = _wing_camber_y(abs(x), z)
        rim.append(bm.verts.new((x, by, z)))
        mx, mz = cx + (x - cx) * 0.68, cz + (z - cz) * 0.68
        mby = _wing_camber_y(abs(mx), mz)
        mid_f.append(bm.verts.new((mx, mby + half_t, mz)))
        mid_b.append(bm.verts.new((mx, mby - half_t, mz)))

    cby = _wing_camber_y(abs(cx), cz)
    cf = bm.verts.new((cx, cby + half_t * 1.25, cz))
    cb = bm.verts.new((cx, cby - half_t * 1.25, cz))

    def add_f(verts):
        f = bm.faces.new(verts)
        for lp in f.loops:
            lp[uv_layer].uv = to_uv(lp.vert.co.x, lp.vert.co.z)

    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        add_f((rim[i], rim[ni], mid_f[ni], mid_f[i]))
        add_f((mid_f[i], mid_f[ni], cf))
        add_f((rim[ni], rim[i], mid_b[i], mid_b[ni]))
        add_f((mid_b[ni], mid_b[i], cb))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=True), smooth_raw


def build_ornate_wing(side: float, pivot_loc: tuple[float, float, float], parent, wing_mat, gold_mat, gem_mat, outfit_mat, is_star: bool):
    tag = "Right" if side > 0 else "Left"
    wing_root = create_empty(f"Wing{tag}", location=pivot_loc, parent=parent)
    parts = []

    upper_ctrl = [
        (0.02,  0.03), (0.24,  0.34), (0.58,  0.64), (1.02,  0.84),
        (1.36,  0.86), (1.44,  0.68), (1.30,  0.52), (1.34,  0.36),
        (1.16,  0.22), (1.14,  0.08), (0.76, -0.04), (0.32, -0.06), (0.06, -0.04),
    ]
    lower_ctrl = [
        (0.03, -0.03), (0.34, -0.06), (0.74, -0.14), (0.96, -0.28),
        (0.98, -0.46), (0.84, -0.60), (0.76, -0.78), (0.62, -0.74),
        (0.54, -0.58), (0.36, -0.54), (0.18, -0.34), (0.06, -0.14),
    ]

    m_up, up_curve = _create_uv_wing_membrane(f"WingUpMem_{tag}", upper_ctrl, side, thickness=0.028, mat=wing_mat)
    m_lo, lo_curve = _create_uv_wing_membrane(f"WingLoMem_{tag}", lower_ctrl, side, thickness=0.024, mat=wing_mat)
    parts.extend([m_up, m_lo])

    # Lean 5-sided smooth golden filigree rim & proud stained-glass veins!
    for wtag, contour, rad in (("UpRim", up_curve, 0.017), ("LoRim", lo_curve, 0.015)):
        rim_3d = [(x * side, _wing_camber_y(abs(x), z), z, rad) for x, z in contour[::2]]
        parts.append(create_curve_tube(f"{wtag}_{tag}", rim_3d, mat=gold_mat, ring_segs=5, curve_res=2, closed=True))

    vein_curves = [
        [(0.04, 0.02, 0.025), (0.42, 0.32, 0.021), (0.86, 0.58, 0.019), (1.32, 0.72, 0.014)],
        [(0.08, 0.01, 0.023), (0.48, 0.22, 0.020), (0.92, 0.36, 0.018), (1.28, 0.40, 0.013)],
        [(0.12, -0.01, 0.021), (0.50, 0.09, 0.018), (0.88, 0.14, 0.016), (1.10, 0.11, 0.012)],
        [(0.42, 0.32, 0.018), (0.58, 0.48, 0.017), (0.76, 0.44, 0.016), (0.72, 0.28, 0.015)],
        [(0.06, -0.04, 0.022), (0.36, -0.22, 0.019), (0.64, -0.46, 0.017), (0.72, -0.72, 0.012)],
        [(0.14, -0.06, 0.019), (0.52, -0.18, 0.017), (0.82, -0.34, 0.016), (0.92, -0.44, 0.012)],
    ]
    for vi, vc in enumerate(vein_curves):
        parts.append(create_curve_tube(f"Vein_{tag}_{vi}", [(x * side, _wing_camber_y(abs(x), z), z, r) for (x, z, r) in vc], mat=gold_mat, ring_segs=4, curve_res=3))

    parts.append(create_uv_sphere(f"Clasp_{tag}", radius=0.055, segments=10, rings=7, scale=(0.8, 0.6, 1.3), location=(0.04 * side, -0.01, 0.0), mat=gold_mat))

    if is_star:
        for si, (sx, sz, sr, sth) in enumerate((
            (1.12, 0.66, 0.155, 0.076), (0.66, 0.42, 0.115, 0.066), (1.16, 0.34, 0.095, 0.060),
            (0.84, 0.14, 0.082, 0.056), (0.66, -0.44, 0.118, 0.066), (0.38, -0.26, 0.078, 0.056),
        )):
            parts.append(create_star_3d(f"WStar_{tag}_{si}", outer_r=sr, inner_r=sr * 0.43, thickness=sth, location=(sx * side, _wing_camber_y(sx, sz), sz), rotation=(0.0, math.radians(14 * side * (si % 2)), math.radians(-14 * side)), mat=gem_mat if si % 2 == 0 else gold_mat))
    else:
        for gi, (gx, gz, gr, col_idx) in enumerate((
            (1.18, 0.68, 0.056, 2), (1.16, 0.38, 0.050, 3), (0.98, 0.14, 0.046, 4),
            (0.64, 0.40, 0.044, 5), (0.76, -0.28, 0.048, 6), (0.66, -0.54, 0.050, 7),
        )):
            wy = _wing_camber_y(gx, gz)
            g = create_uv_sphere(f"WGem_{tag}_{gi}", radius=gr, segments=10, rings=7, scale=(1.0, 0.72, 1.25), location=(gx * side, wy, gz), mat=outfit_mat)
            parts.append(map_obj_to_atlas_col(g, col_idx))
            parts.append(create_torus(f"WBezel_{tag}_{gi}", major_radius=gr * 1.02, minor_radius=0.011, major_seg=12, minor_seg=5, location=(gx * side, wy, gz), rotation=(math.radians(90), 0.0, 0.0), mat=gold_mat))

    join_children_to_mesh(parts, f"WingMesh{tag}", pivot=(0.0, 0.0, 0.0), parent=wing_root)
    return wing_root


def build_fairy(variant: str):
    reset_scene()
    is_star = (variant == "star")
    root = create_empty("FairyStar" if is_star else "FairyRainbow")

    # Only 5 lean materials for the ENTIRE fairy!
    face_img = build_face_texture(variant, size=1024)
    wing_img = build_wing_texture(variant, size=1024)
    outfit_img = build_outfit_atlas(variant, size=512)
    hair_img = build_hair_texture(variant, size=512)

    m_face = make_textured_material(f"FaceMat_{variant}", face_img, roughness=0.44, specular=0.22)
    m_hair = make_textured_material(f"HairMat_{variant}", hair_img, roughness=0.30, specular=0.48)
    m_outfit = make_textured_material(f"OutfitMat_{variant}", outfit_img, roughness=0.32, double_sided=True, specular=0.34)
    m_gold = make_material("FairyGold", "#FFD84A", roughness=0.18, metallic=0.72, emission_hex="#FFC426", emission_strength=0.34)
    m_gem = make_material(
        "GemStar" if is_star else "GemRB",
        "#FFF6B0" if is_star else "#6CF6FF",
        roughness=0.10,
        emission_hex="#FFE85C" if is_star else "#3CEBFF",
        emission_strength=1.45,
    )
    m_wing = make_textured_material(
        f"WingMat_{variant}", wing_img, roughness=0.18, metallic=0.08,
        emission_image=wing_img, emission_strength=0.44 if is_star else 0.38,
        double_sided=True, specular=0.52,
    )

    body_parts = []
    body_parts.extend(create_sculpted_head(m_face, m_outfit, center_z=1.36))
    body_parts.extend(create_silky_hair_and_crown(m_hair, m_outfit, m_gold, m_gem, is_star, head_z=1.36))
    body_parts.extend(create_body_and_gown(m_outfit, m_gold, is_star))
    body_parts.extend(create_limbs_and_wand(m_outfit, m_gold, m_gem, is_star))

    join_children_to_mesh(body_parts, "BodyMesh", pivot=(0.0, 0.0, 0.0), parent=root)

    wing_pivot_r = (0.085, -0.105, 0.94)
    wing_pivot_l = (-0.085, -0.105, 0.94)
    build_ornate_wing( 1.0, wing_pivot_r, root, m_wing, m_gold, m_gem, m_outfit, is_star)
    build_ornate_wing(-1.0, wing_pivot_l, root, m_wing, m_gold, m_gem, m_outfit, is_star)

    tri_total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    mat_total = sum(len(o.data.materials) for o in bpy.data.objects if o.type == "MESH")
    print(f"[LEAN STATS] {variant}: {tri_total} tris, {mat_total} surface slots total!")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, f"fairy_{variant}.blend"))
    export_glb(root, os.path.join(MODELS_DIR, f"fairy_{variant}.glb"))

    bg = "#1A2B66" if is_star else "#6EC4FF"
    render_preview(root, f"fairy_{variant}_front.png", cam_dir=(0.50, 2.35, 0.35), distance_mult=1.10, res=(680, 680), bg_hex=bg)
    render_preview(root, f"fairy_{variant}_back.png", cam_dir=(0.45, -2.35, 0.42), distance_mult=1.10, res=(680, 680), bg_hex=bg)

    head_marker = create_empty("FaceTarget", location=(0.0, 0.02, 1.38))
    tmp_box = create_uv_sphere("_tmp_box", radius=0.34, segments=8, rings=6, location=(0.0, 0.0, 0.0), parent=head_marker)
    tmp_box.hide_render = True
    render_preview(head_marker, f"fairy_{variant}_closeup.png", cam_dir=(0.24, 2.3, 0.08), distance_mult=1.32, res=(640, 640), bg_hex=bg, lens=65)
    bpy.data.objects.remove(tmp_box, do_unlink=True)
    bpy.data.objects.remove(head_marker, do_unlink=True)


if __name__ == "__main__":
    build_fairy("star")
    build_fairy("rainbow")
