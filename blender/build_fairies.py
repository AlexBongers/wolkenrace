"""Build delicate, graceful, genuinely feminine Pixar/Disney-style fairy girls in Blender 5.3 (v6)!
1) fairy_star.glb    - Sterrenvleugels (~10.5k tris, mobile-lean!)
2) fairy_rainbow.glb - Regenboogvleugels (~12k tris, mobile-lean!)

Major anatomical & artistic upgrades in v6:
- Delicate heart-V feminine face sculpt (petite tapered chin, soft cheekbones, gentle eye sockets,
  cute upturned fairy nose, sculpted smiling lips — ZERO balloon/potato head!)
- REAL 3D glossy almond fairy eyes + sculpted swept 3D curled upper eyelashes!
- Delicate slender fairy-girl build (slender swan neck, narrow graceful shoulders, slim waist,
  dainty ballerina legs & ankles, graceful fairy-girl arms & hands!)
- Romantic sweeping silky princess bangs hugging the brow cleanly + soft wavy flowing princess hair!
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
    build_eye_texture,
    build_wing_texture,
    build_outfit_atlas,
    build_hair_texture,
    make_textured_material,
)


# ==================== LEAN SCULPTING & ATLAS UV HELPERS ====================

def map_obj_to_atlas_col(obj, col_idx: int, z_min: float | None = None, z_max: float | None = None):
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


def _catmull_closed(pts: list[tuple[float, float]], subs: int = 2) -> list[tuple[float, float]]:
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
    ring_segs: int = 6,
    curve_res: int = 3,
    flatness: float = 1.0,
    closed: bool = False,
    atlas_col: int | None = None,
):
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


# ==================== DELICATE FEMININE HEAD, 3D EYES & CURLED LASHES ====================

def _create_3d_almond_eye(name: str, sx: float, head_z: float, eye_mat, lash_mat):
    """Create a big, luminous, joyful 3D Disney/Pixar fairy doe-eye + delicate curled 3D lashes!
    Mathematically seated flush inside the sculpted eye socket so 100% of the glossy iris & catchlight
    are cleanly visible (ZERO skin clipping, ZERO angry squint, ZERO floating bug-eyes!).
    """
    parts = []
    # Seated cleanly in the sculpted socket right below the head's vertical midpoint (youthful & sweet!)
    cx = 0.060 * sx
    cy = 0.137
    cz = head_z - 0.014

    # 1. Curved glossy rounded-almond doe-eye lens!
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings, segs = 5, 16
    tilt = math.radians(2.8) * sx      # Soft, gentle feminine doe-eye lift (sweet & open, NEVER fierce!)
    yaw = math.radians(-22.0) * sx     # Follows exact facial curvature!
    rx_e = 0.044
    rz_e = 0.0365
    depth_e = 0.024
    base_off = 0.006

    grid = []
    for r_i in range(rings + 1):
        frac = r_i / rings
        row = []
        for s_i in range(segs):
            ang = 2.0 * math.pi * s_i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            # Soft feminine smiling almond eye: graceful upper arch hugging iris top + soft gentle lower curve!
            almond_z = sa * (1.00 if sa >= 0 else 0.88)
            lx = frac * rx_e * ca
            lz = frac * rz_e * almond_z
            tx = lx * math.cos(tilt) - lz * math.sin(tilt)
            tz = lx * math.sin(tilt) + lz * math.cos(tilt)
            ly = base_off + depth_e * math.cos(frac * math.pi * 0.45)
            wx = cx + tx * math.cos(yaw) - ly * math.sin(yaw)
            wy = cy + tx * math.sin(yaw) + ly * math.cos(yaw)
            wz = cz + tz
            row.append((bm.verts.new((wx, wy, wz)), 0.5 + 0.48 * frac * ca, 0.5 + 0.48 * frac * sa))
        grid.append(row)

    for r_i in range(rings):
        for s_i in range(segs):
            ns = (s_i + 1) % segs
            v00, u00, w00 = grid[r_i][s_i]
            v01, u01, w01 = grid[r_i][ns]
            v11, u11, w11 = grid[r_i + 1][ns]
            v10, u10, w10 = grid[r_i + 1][s_i]
            if r_i == 0:
                f = bm.faces.new((v00, v10, v11))
                for lp, uv in zip(f.loops, [(0.5, 0.5), (u10, w10), (u11, w11)]):
                    lp[uv_layer].uv = uv
            else:
                f = bm.faces.new((v00, v10, v11, v01))
                for lp, uv in zip(f.loops, [(u00, w00), (u10, w10), (u11, w11), (u01, w01)]):
                    lp[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(create_mesh_obj(f"Eye_{name}", bm, mat=eye_mat, smooth=True))

    # 2. Lush, sleek, organically curled 3D feminine upper eyelash line + graceful winged mascara flick!
    lash_pts = []
    for k in range(9):
        t = k / 8.0  # 0 = inner corner -> 1 = sleek outer mascara wing!
        u_local = (-0.84 + 2.02 * t) * sx
        if abs(u_local) <= 1.0:
            z_local = (math.sqrt(max(0.0, 1.0 - u_local * u_local)) ** 0.85) * 1.00
        else:
            over = abs(u_local) - 1.0
            z_local = 0.18 + over * 1.35  # Graceful outward-upward feminine mascara wing!
        lx = rx_e * u_local
        lz = rz_e * z_local
        tx = lx * math.cos(tilt) - lz * math.sin(tilt)
        tz = lx * math.sin(tilt) + lz * math.cos(tilt)
        ly = base_off + depth_e * max(0.32, math.cos(min(abs(u_local), 1.0) * math.pi * 0.43)) + (0.005 if t > 0.75 else 0.0025)
        wx = cx + tx * math.cos(yaw) - ly * math.sin(yaw)
        wy = cy + tx * math.sin(yaw) + ly * math.cos(yaw)
        wz = cz + tz
        # Lush feminine mascara line: fine inner -> rich lush outer arch -> whisper-thin tapered wing!
        rad = 0.0026 + 0.0038 * math.sin(t * math.pi) * (0.60 + 0.65 * t)
        if k == 8:
            rad = 0.0012
        lash_pts.append((wx, wy, wz, rad))

    parts.append(create_curve_tube(f"UpperLash_{name}", lash_pts, mat=lash_mat, ring_segs=5, curve_res=2, flatness=0.58))

    # Sleek cohesive outer curled lash fan sweeping gracefully OUTWARD & gently upward (never poking straight up!)
    p_b1 = lash_pts[6]
    p_t1 = lash_pts[8]
    parts.append(create_curve_tube(f"LashWingA_{name}", [
        (p_b1[0], p_b1[1], p_b1[2], 0.0032),
        (p_t1[0] + 0.006 * sx, p_t1[1] + 0.004, p_t1[2] + 0.007, 0.0020),
        (p_t1[0] + 0.013 * sx, p_t1[1] + 0.006, p_t1[2] + 0.014, 0.0008),
    ], mat=lash_mat, ring_segs=4, curve_res=2, flatness=0.55))

    p_b2 = lash_pts[7]
    parts.append(create_curve_tube(f"LashWingB_{name}", [
        (p_b2[0], p_b2[1], p_b2[2], 0.0026),
        (p_b2[0] + 0.009 * sx, p_b2[1] + 0.003, p_b2[2] + 0.004, 0.0016),
        (p_b2[0] + 0.016 * sx, p_b2[1] + 0.004, p_b2[2] + 0.008, 0.0007),
    ], mat=lash_mat, ring_segs=4, curve_res=2, flatness=0.55))

    return parts


def create_sculpted_head(face_mat, eye_mat, lash_mat, outfit_mat, center_z: float = 1.38):
    """Sweet, delicate, genuinely feminine Disney/Pixar fairy head (v7):
    - Petite balanced heart-oval proportions (NO elongated alien chin, NO balloon head!)
    - Youthful eye placement slightly below vertical midpoint with generous smooth sockets
    - Cute soft button fairy nose (ZERO harsh shadow triangle!)
    - Gently sculpted smiling lips aligned to FaceTex + soft feminine cheekbones + delicate elf ears!
    """
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=34, v_segments=24, radius=0.176)
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        r_orig = max(1e-5, math.sqrt(x * x + y * y + z * z))
        nx, ny, nz = x / r_orig, y / r_orig, z / r_orig

        # Balanced sweet Disney-Pixar oval-heart head (petite chin, graceful softly rounded cheeks!)
        z_s = z * 1.03
        # Shorten bottom-most chin very slightly so lower face stays youthful, sweet & dainty!
        if nz < -0.50:
            z_s += (-0.50 - nz) * 0.018
        jaw_t = max(0.0, min(1.0, (-nz - 0.14) / 0.84))
        # Soft heart-shaped jawline: gently full feminine cheeks tapering sweetly to a petite dainty chin!
        x_scale = 0.94 - 0.28 * (jaw_t ** 1.65)
        y_scale = 0.96 - 0.10 * (jaw_t ** 1.65)

        front = max(0.0, ny)
        # Soft high feminine smiling cheeks
        cheek_hi = math.exp(-(((abs(nx) - 0.45) / 0.26) ** 2 + ((nz + 0.22) / 0.20) ** 2)) * 0.012 * front
        # Generous smooth eye sockets so 100% of our glossy 3D doe-eyes sit cleanly without clipping!
        socket = -math.exp(-(((abs(nx) - 0.37) / 0.24) ** 2 + ((nz + 0.05) / 0.22) ** 2)) * 0.022 * (front ** 1.4)
        # Cute petite upturned button fairy nose (soft & dainty, zero harsh triangle shadow!)
        nose_bridge = math.exp(-((nx / 0.09) ** 2 + ((nz + 0.16) / 0.12) ** 2)) * 0.005 * (front ** 3)
        nose_tip = math.exp(-((nx / 0.10) ** 2 + ((nz + 0.30) / 0.085) ** 2)) * 0.0125 * (front ** 3)
        # Gently sculpted smiling lips aligned to painted Cupid's-bow lips (nz = -0.46..-0.54 -> v = 0.262!)
        mouth_u = math.exp(-((nx / 0.22) ** 2 + ((nz + 0.46) / 0.065) ** 2)) * 0.0065 * (front ** 2.5)
        mouth_l = math.exp(-((nx / 0.18) ** 2 + ((nz + 0.54) / 0.065) ** 2)) * 0.0075 * (front ** 2.5)
        # Subtle delicate chin cushion
        chin_pt = math.exp(-((nx / 0.22) ** 2 + ((nz + 0.78) / 0.16) ** 2)) * 0.006 * (front ** 2)

        v.co = Vector((
            x * x_scale + cheek_hi * (1.0 if x >= 0 else -1.0) * 0.45,
            y * y_scale + cheek_hi + socket + nose_bridge + nose_tip + mouth_u + mouth_l + chin_pt,
            z_s + nose_tip * 0.16 - chin_pt * 0.12 + center_z,
        ))

    for f in bm.faces:
        for loop in f.loops:
            p = loop.vert.co
            dx, dy, dz = p.x, p.y, p.z - center_z
            if dy >= -0.02:
                ang = math.atan2(dx, max(0.01, dy))
                u = 0.5 + (ang / math.pi) * 0.96
                v_uv = 0.5 + (dz / 0.37)
            else:
                u = 0.04 if dx < 0 else 0.96
                v_uv = 0.5 + (dz / 0.39)
            loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v_uv)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [create_mesh_obj("SculptedHead", bm, mat=face_mat, smooth=True)]

    # Glossy 3D almond fairy doe-eyes + fluttery curled 3D eyelashes!
    parts.extend(_create_3d_almond_eye("L", -1.0, center_z, eye_mat, lash_mat))
    parts.extend(_create_3d_almond_eye("R",  1.0, center_z, eye_mat, lash_mat))

    # Graceful delicate curved fairy elf ears peeking sweetly from behind cheek-framing locks
    for sx in (-1.0, 1.0):
        ear_pts = [
            (0.150 * sx, -0.015, center_z - 0.028, 0.022),
            (0.184 * sx, -0.036, center_z - 0.014, 0.020),
            (0.222 * sx, -0.056, center_z + 0.010, 0.012),
            (0.246 * sx, -0.070, center_z + 0.034, 0.0025),
        ]
        parts.append(create_curve_tube(f"FairyEar_{sx}", ear_pts, mat=outfit_mat, ring_segs=6, curve_res=2, flatness=0.42, atlas_col=0))

    return parts


# ==================== DELICATE, SLENDER FAIRY-GIRL BODY & GOWN ====================

def _loft_body_rings(name: str, rings_spec: list, mat, atlas_col: int, sweetheart_top: bool = False):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs = 16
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
            dz = -0.024 * (ca ** 4) if (sweetheart_top and r_i == 0 and ca > 0) else 0.0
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
    rows, cols = 4, 3
    flare = math.radians(flare_angle_deg)
    u_lo = (atlas_col + 0.10) / 8.0
    u_hi = (atlas_col + 0.90) / 8.0
    grid = []

    for r in range(rows + 1):
        t = r / rows
        w_half = max_width * 0.5 * (math.sin(t * math.pi) ** 0.68) * (0.30 + 0.70 * (1.0 - 0.16 * t))
        if r == 0:
            w_half = max_width * 0.24
        elif r == rows:
            w_half = 0.004
        rad_dist = waist_r + math.sin(flare) * (length * t) + curl_out * (t ** 2.4)
        z_pos = waist_z - math.cos(flare) * (length * t) + curl_out * 0.30 * (t ** 2.8)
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


def create_body_and_gown(outfit_mat, gold_mat, gem_mat, is_star: bool):
    """Delicately built slender fairy-girl torso: swan neck, narrow sloping shoulders, slim waist & petal dress!"""
    parts = []
    # Slender swan neck + gracefully sloping feminine collarbone & shoulders (atlas col 0 = velvety peach skin)
    parts.append(_loft_body_rings("NeckChest", [
        (1.22, 0.036, 0.034, -0.004),
        (1.15, 0.035, 0.034,  0.000),
        (1.105, 0.046, 0.040, 0.002),
        (1.080, 0.084, 0.056, 0.004),
        (1.045, 0.114, 0.068, 0.006),
        (0.990, 0.114, 0.078, 0.010),
    ], outfit_mat, atlas_col=0))

    # Slender fitted princess sweetheart bodice (atlas col 1)
    parts.append(_loft_body_rings("Bodice", [
        (1.04, 0.116, 0.078,  0.008),
        (0.98, 0.120, 0.090,  0.015),  # Gentle feminine bust silhouette
        (0.90, 0.098, 0.076,  0.008),
        (0.82, 0.080, 0.064,  0.002),  # Delicate slim fairy waist!
        (0.75, 0.095, 0.074,  0.000),
        (0.68, 0.122, 0.090, -0.002),
    ], outfit_mat, atlas_col=1, sweetheart_top=True))

    # Sweetheart golden trim, bodice brooch & slim waist sash
    neck_pts = []
    for i in range(11):
        t = -1.0 + 2.0 * i / 10.0
        ang = t * math.pi * 0.85
        dip = -0.026 * math.exp(-((t / 0.22) ** 2))
        neck_pts.append((0.118 * math.sin(ang), 0.080 * math.cos(ang) + 0.010, 1.036 + dip * max(0.0, math.cos(ang)), 0.009))
    parts.append(create_curve_tube("NeckTrim", neck_pts, mat=gold_mat, ring_segs=5, curve_res=2))

    if is_star:
        parts.append(create_star_3d("BodiceBrooch", outer_r=0.036, inner_r=0.016, thickness=0.016, location=(0.0, 0.098, 0.996), mat=gem_mat))
    else:
        parts.append(create_uv_sphere("BodiceBrooch", radius=0.024, segments=10, rings=7, scale=(1.05, 0.55, 1.25), location=(0.0, 0.098, 0.996), mat=gem_mat))
        parts.append(create_torus("BroochBezel", major_radius=0.027, minor_radius=0.005, major_seg=12, minor_seg=4, location=(0.0, 0.096, 0.996), rotation=(math.radians(90), 0.0, 0.0), mat=gold_mat))

    waist_pts = [(0.088 * math.sin(2.0 * math.pi * i / 12.0), 0.072 * math.cos(2.0 * math.pi * i / 12.0) + 0.002, 0.805, 0.014) for i in range(12)]
    parts.append(create_curve_tube("WaistSash", waist_pts, mat=gold_mat, ring_segs=5, curve_res=2, closed=True))

    # Dainty delicate puff sleeves
    for idx_s, sx in enumerate((-1.0, 1.0)):
        scol = 6 if is_star else (2 if idx_s == 0 else 6)
        sl = create_uv_sphere(f"PuffSleeve_{sx}", radius=0.062, segments=10, rings=7, scale=(1.05, 0.90, 0.88), location=(0.140 * sx, 0.002, 1.028), rotation=(0.0, math.radians(18 * sx), 0.0), mat=outfit_mat)
        parts.append(map_obj_to_atlas_col(sl, scol))
        parts.append(create_torus(f"SleeveTrim_{sx}", major_radius=0.044, minor_radius=0.008, major_seg=10, minor_seg=4, location=(0.172 * sx, 0.006, 0.992), rotation=(0.0, math.radians(52 * sx), 0.0), mat=gold_mat))

    # Graceful 3D back waist bow + flowing silk ribbons
    bcol = 6 if is_star else 2
    bk = create_uv_sphere("BowKnot", radius=0.028, segments=8, rings=6, location=(0.0, -0.082, 0.805), mat=outfit_mat)
    parts.append(map_obj_to_atlas_col(bk, bcol))
    for sx in (-1.0, 1.0):
        parts.append(create_curve_tube(f"BowLoop_{sx}", [
            (0.012 * sx, -0.082, 0.805, 0.014), (0.072 * sx, -0.122, 0.842, 0.030),
            (0.124 * sx, -0.148, 0.822, 0.034), (0.092 * sx, -0.130, 0.775, 0.026),
            (0.014 * sx, -0.085, 0.798, 0.013),
        ], mat=outfit_mat, ring_segs=5, curve_res=3, flatness=0.36, atlas_col=bcol))
        parts.append(create_curve_tube(f"BowTail_{sx}", [
            (0.020 * sx, -0.088, 0.792, 0.020), (0.064 * sx, -0.175, 0.715, 0.026),
            (0.105 * sx, -0.275, 0.610, 0.028), (0.098 * sx, -0.385, 0.500, 0.020),
            (0.118 * sx, -0.460, 0.425, 0.006),
        ], mat=outfit_mat, ring_segs=5, curve_res=3, flatness=0.22, atlas_col=bcol))

    # Graceful 3-Tier Flower-Petal Fairy Dress flaring softly from slim waist!
    parts.append(_loft_body_rings("InnerSkirt", [
        (0.80, 0.088, 0.072, 0.0), (0.68, 0.168, 0.150, 0.0),
        (0.54, 0.255, 0.240, 0.0), (0.42, 0.315, 0.300, 0.0),
    ], outfit_mat, atlas_col=5 if is_star else 1))

    rb_cols = [2, 3, 4, 5, 6, 7]
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        col_l = 2 if is_star else rb_cols[i % 6]
        parts.append(create_sculpted_petal(f"PetLow_{i}", 0.46, 0.29, 37.0, 0.068, outfit_mat, col_l, 0.086, 0.80, ang))
    for i in range(8):
        ang = 2.0 * math.pi * (i + 0.5) / 8.0
        col_u = 3 if is_star else rb_cols[(i + 2) % 6]
        parts.append(create_sculpted_petal(f"PetUp_{i}", 0.32, 0.23, 46.0, 0.080, outfit_mat, col_u, 0.094, 0.81, ang))
        if is_star and i % 2 == 0:
            sa, ca = math.sin(ang), math.cos(ang)
            parts.append(create_star_3d(f"SkirtStar_{i}", outer_r=0.036, inner_r=0.015, thickness=0.016, location=(0.310 * sa, 0.310 * ca, 0.57), rotation=(math.radians(-22) * ca, math.radians(22) * sa, -ang), mat=gold_mat))

    return parts


def create_limbs_and_wand(outfit_mat, gold_mat, gem_mat, is_star: bool):
    """Slender, graceful ballerina fairy limbs, dainty hands & sleek magic wand!"""
    parts = []
    # Delicate slender arms & graceful fairy wrists/hands
    parts.append(create_curve_tube("ArmL", [(-0.140, 0.005, 1.015, 0.030), (-0.212, 0.042, 0.925, 0.024), (-0.280, 0.115, 0.848, 0.020), (-0.340, 0.188, 0.812, 0.016)], mat=outfit_mat, ring_segs=6, curve_res=3, atlas_col=0))
    pl = create_uv_sphere("PalmL", radius=0.024, segments=8, rings=5, scale=(0.82, 1.28, 0.58), location=(-0.358, 0.210, 0.802), rotation=(0.0, math.radians(18), math.radians(-38)), mat=outfit_mat)
    parts.append(map_obj_to_atlas_col(pl, 0))
    parts.append(create_curve_tube("FingersL", [(-0.365, 0.222, 0.802, 0.017), (-0.400, 0.258, 0.796, 0.008)], mat=outfit_mat, ring_segs=5, curve_res=2, flatness=0.52, atlas_col=0))
    parts.append(create_curve_tube("ThumbL", [(-0.346, 0.216, 0.808, 0.009), (-0.352, 0.246, 0.814, 0.005)], mat=outfit_mat, ring_segs=4, curve_res=2, atlas_col=0))

    parts.append(create_curve_tube("ArmR", [(0.140, 0.005, 1.015, 0.030), (0.216, 0.055, 0.940, 0.024), (0.268, 0.155, 0.930, 0.020), (0.296, 0.258, 0.975, 0.016)], mat=outfit_mat, ring_segs=6, curve_res=3, atlas_col=0))
    hr = create_uv_sphere("HandR", radius=0.026, segments=8, rings=5, scale=(0.90, 1.15, 0.82), location=(0.305, 0.282, 0.988), mat=outfit_mat)
    parts.append(map_obj_to_atlas_col(hr, 0))

    # Graceful longer slender ballerina fairy legs (one softly extended, one delicately bent in flight!)
    parts.append(create_curve_tube("LegL", [(-0.064, -0.005, 0.70, 0.044), (-0.068, 0.010, 0.48, 0.033), (-0.072, -0.018, 0.28, 0.024), (-0.076, -0.052, 0.10, 0.017)], mat=outfit_mat, ring_segs=6, curve_res=3, atlas_col=0))
    parts.append(create_curve_tube("LegR", [(0.064, -0.005, 0.70, 0.044), (0.074, 0.072, 0.49, 0.033), (0.078, 0.018, 0.31, 0.024), (0.080, -0.064, 0.17, 0.017)], mat=outfit_mat, ring_segs=6, curve_res=3, atlas_col=0))

    shoe_col = 7 if is_star else 2
    for tag, ankle, toe_dir in (
        ("L", Vector((-0.076, -0.052, 0.10)), Vector((0.0, 0.085, -0.074))),
        ("R", Vector(( 0.080, -0.064, 0.17)), Vector((0.0, 0.078, -0.088))),
    ):
        parts.append(create_curve_tube(f"Slipper_{tag}", [
            (ankle.x, ankle.y - 0.014, ankle.z + 0.005, 0.023),
            (ankle.x + toe_dir.x * 0.45, ankle.y + toe_dir.y * 0.45, ankle.z + toe_dir.z * 0.45, 0.022),
            (ankle.x + toe_dir.x * 0.88, ankle.y + toe_dir.y * 0.88, ankle.z + toe_dir.z * 0.88, 0.014),
            (ankle.x + toe_dir.x * 1.12, ankle.y + toe_dir.y * 1.12, ankle.z + toe_dir.z * 1.12, 0.004),
        ], mat=outfit_mat, ring_segs=6, curve_res=2, atlas_col=shoe_col))
        rib_pts = []
        for k in range(9):
            t = k / 8.0
            a = t * 3.2 * math.pi
            r_c = 0.020 + 0.008 * t
            cz = ankle.z + 0.015 + t * 0.165
            cy = ankle.y + (0.042 * t if tag == "R" else 0.022 * t)
            rib_pts.append((ankle.x + r_c * math.cos(a), cy + r_c * math.sin(a), cz, 0.0048))
        parts.append(create_curve_tube(f"SlipRib_{tag}", rib_pts, mat=gold_mat, ring_segs=4, curve_res=1))

    # Sleek Delicate Magic Wand!
    wand_base = Vector((0.292, 0.228, 0.888))
    wand_tip = Vector((0.375, 0.468, 1.372))
    parts.append(create_curve_tube("WandShaft", [(wand_base.lerp(wand_tip, i / 4.0).x, wand_base.lerp(wand_tip, i / 4.0).y, wand_base.lerp(wand_tip, i / 4.0).z, 0.008 + 0.005 * (i / 4.0)) for i in range(5)], mat=gold_mat, ring_segs=5, curve_res=1))

    if is_star:
        parts.append(create_star_3d("WandStar", outer_r=0.105, inner_r=0.045, thickness=0.042, location=wand_tip, rotation=(math.radians(-22), 0.0, math.radians(16)), mat=gem_mat))
        parts.append(create_torus("WandHalo", major_radius=0.126, minor_radius=0.010, major_seg=14, minor_seg=5, location=wand_tip, rotation=(math.radians(70), math.radians(18), 0.0), mat=gold_mat))
        for sx in (-1.0, 1.0):
            parts.append(create_curve_tube(f"WandWing_{sx}", [
                (wand_tip.x + 0.018 * sx, wand_tip.y - 0.018, wand_tip.z - 0.062, 0.008),
                (wand_tip.x + 0.080 * sx, wand_tip.y - 0.026, wand_tip.z - 0.018, 0.013),
                (wand_tip.x + 0.115 * sx, wand_tip.y - 0.044, wand_tip.z + 0.036, 0.005),
            ], mat=gold_mat, ring_segs=4, curve_res=2, flatness=0.45))
    else:
        parts.append(create_uv_sphere("WandPrism", radius=0.064, segments=10, rings=7, location=wand_tip, mat=gem_mat))
        for b in range(6):
            r_arc = 0.084 + b * 0.0115
            arc_pts = [(wand_tip.x + r_arc * math.cos(math.pi * k / 6.0) * 0.96, wand_tip.y + r_arc * math.cos(math.pi * k / 6.0) * 0.25, wand_tip.z + r_arc * math.sin(math.pi * k / 6.0) * 0.92 - 0.01, 0.0072) for k in range(7)]
            parts.append(create_curve_tube(f"WandRB_{b}", arc_pts, mat=outfit_mat, ring_segs=4, curve_res=1, atlas_col=2 + b))
        parts.append(create_star_3d("WandTopStar", outer_r=0.042, inner_r=0.018, thickness=0.018, location=(wand_tip.x, wand_tip.y, wand_tip.z + 0.164), mat=gold_mat))

    return parts


# ==================== ROMANTIC SILKY PRINCESS HAIR & DAINTY CROWNS ====================

def create_silky_hair_and_crown(hair_mat, outfit_mat, gold_mat, gem_mat, is_star: bool, head_z: float = 1.38):
    """Romantic feminine princess coiffure (v7):
    - Smooth rounded crown dome cleanly tucked behind bangs (ZERO Z-fighting!)
    - Silky side-parted curtain bangs hugging close to the upper forehead right ABOVE her joyful eyebrows
    - Seamless cheek-framing waves rooted smoothly inside the crown (ZERO blunt floating stumps!)
    - Graceful wavy princess back hair starting tucked inside the crown (ZERO boxy side flaps!)
    """
    parts = []

    # 1. Smooth voluminous feminine crown dome (recessed cleanly at front forehead behind sweeping fringe)
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=22, v_segments=16, radius=0.188)
    uv_cap = bm_cap.loops.layers.uv.new("UVMap")
    for v in bm_cap.verts:
        vx, vy, vz = v.co.x * 1.01, v.co.y * 1.03 - 0.022, v.co.z * 1.06 + 0.022
        # Tuck entire front face/hairline cleanly behind bangs so zero flat cap band peeks out under the part!
        if vy > -0.02 and vz < 0.168:
            pull = max(0.0, min(1.0, (0.168 - vz) / 0.080)) * max(0.0, min(1.0, (vy + 0.02) / 0.080))
            vy -= pull * 0.16
        v.co = Vector((vx, vy, vz + head_z))
    for f in bm_cap.faces:
        for loop in f.loops:
            p = loop.vert.co
            loop[uv_cap].uv = (0.5 + math.atan2(p.x, -p.y) / (2.0 * math.pi), max(0.10, min(0.96, 0.54 + (p.z - head_z) * 1.8)))
    bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
    parts.append(create_mesh_obj("HairCap", bm_cap, mat=hair_mat, smooth=True))

    # 2. Sleek romantic side-parted silky princess bangs (hugging smoothly along forehead curve -> ZERO harsh overhang!)
    bang_specs = [
        # Main sweeping curtain across upper right forehead (clears eyebrows brightly!)
        [(-0.048, 0.052, head_z + 0.212, 0.032), ( 0.015, 0.142, head_z + 0.154, 0.050), ( 0.102, 0.142, head_z + 0.100, 0.044), ( 0.160, 0.095, head_z + 0.025, 0.034), ( 0.178, 0.035, head_z - 0.070, 0.012)],
        # Layered soft inner-right fringe kissing gracefully above brow arch
        [(-0.046, 0.072, head_z + 0.198, 0.028), ( 0.020, 0.155, head_z + 0.125, 0.038), ( 0.092, 0.148, head_z + 0.080, 0.030), ( 0.144, 0.108, head_z + 0.022, 0.012)],
        # Delicate silky feather wisp near the side part
        [(-0.044, 0.088, head_z + 0.188, 0.022), (-0.002, 0.162, head_z + 0.118, 0.024), ( 0.046, 0.162, head_z + 0.088, 0.009)],
        # Main sweeping curtain across upper left forehead & temple
        [(-0.042, 0.055, head_z + 0.210, 0.032), (-0.112, 0.136, head_z + 0.146, 0.048), (-0.164, 0.094, head_z + 0.064, 0.038), (-0.178, 0.038, head_z - 0.045, 0.012)],
        # Layered soft left brow-framing fringe
        [(-0.050, 0.076, head_z + 0.194, 0.026), (-0.106, 0.148, head_z + 0.116, 0.034), (-0.150, 0.110, head_z + 0.042, 0.022), (-0.162, 0.062, head_z - 0.042, 0.010)],
        # Graceful silky cheek-framing princess curls draping gently over collarbone (clears puff sleeves!)
        [( 0.092, 0.012, head_z + 0.178, 0.022), ( 0.160, 0.045, head_z + 0.098, 0.036), ( 0.178, 0.042, head_z - 0.010, 0.032), ( 0.160, 0.068, head_z - 0.130, 0.024), ( 0.128, 0.088, head_z - 0.228, 0.015), ( 0.136, 0.082, head_z - 0.278, 0.005)],
        [(-0.092, 0.012, head_z + 0.178, 0.022), (-0.160, 0.045, head_z + 0.098, 0.036), (-0.178, 0.042, head_z - 0.010, 0.032), (-0.160, 0.068, head_z - 0.130, 0.024), (-0.128, 0.088, head_z - 0.228, 0.015), (-0.136, 0.082, head_z - 0.278, 0.005)],
    ]
    for i, pts in enumerate(bang_specs):
        parts.append(create_curve_tube(f"Bang_{i}", pts, mat=hair_mat, ring_segs=6, curve_res=3, flatness=0.44 if i < 5 else 0.56))

    # 3. Seamless Graceful Flowing Princess Hair Mane cascading down her back!
    # Starts tucked cleanly INSIDE the back-crown of HairCap (ZERO boxy top-side corners!), widens gently below ears,
    # and tapers into lush fairy waves down her back!
    bm_m = bmesh.new()
    uv_m = bm_m.loops.layers.uv.new("UVMap")
    rows, cols = 10, 14
    grid_f, grid_b = [], []
    for r in range(rows + 1):
        t = r / rows
        # Smooth organic silhouette: narrow tucked inside crown (0.085) -> soft full feminine waves (0.245) -> graceful feathered taper (0.11)!
        half_w = 0.085 + 0.165 * (math.sin(t * math.pi * 0.88) ** 0.90) - 0.045 * (t ** 2.4)
        z_r = head_z + 0.145 - 0.72 * (t ** 1.04)
        y_base = -0.065 - 0.30 * (t ** 0.96) - 0.038 * math.sin(t * 5.0)
        thick = 0.054 * math.sin(t * math.pi * 0.84 + 0.20) * (1.0 - 0.64 * (t ** 1.8))
        rf, rb = [], []
        for c in range(cols + 1):
            s = -1.0 + 2.0 * c / cols
            ang = s * math.radians(70)
            flute = math.cos(s * 6.0 * math.pi) * 0.012 * math.sin(t * math.pi)
            scallop_z = 0.055 * (s * s) * (t ** 1.1) + 0.020 * math.cos(s * 5.0 * math.pi) * (t ** 1.4)
            xv = half_w * math.sin(ang) * 1.10
            yv = y_base + (1.0 - math.cos(ang)) * 0.11
            zv = z_r + scallop_z
            rf.append(bm_m.verts.new((xv, yv + thick * 0.45, zv)))
            rb.append(bm_m.verts.new((xv, yv - thick * 0.55 - flute, zv)))
        grid_f.append(rf)
        grid_b.append(rb)

    for r in range(rows):
        for c in range(cols):
            u0, u1 = c / cols, (c + 1) / cols
            v0, v1 = 1.0 - r / rows, 1.0 - (r + 1) / rows
            fb = bm_m.faces.new((grid_b[r][c + 1], grid_b[r][c], grid_b[r + 1][c], grid_b[r + 1][c + 1]))
            for lp, uv in zip(fb.loops, [(u1, v0), (u0, v0), (u0, v1), (u1, v1)]):
                lp[uv_m].uv = uv
            ff = bm_m.faces.new((grid_f[r][c], grid_f[r][c + 1], grid_f[r + 1][c + 1], grid_f[r + 1][c]))
            for lp, uv in zip(ff.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_m].uv = uv
    for r in range(rows):
        bm_m.faces.new((grid_f[r][0], grid_b[r][0], grid_b[r + 1][0], grid_f[r + 1][0]))
        bm_m.faces.new((grid_b[r][cols], grid_f[r][cols], grid_f[r + 1][cols], grid_b[r + 1][cols]))
    for c in range(cols):
        bm_m.faces.new((grid_b[rows][c], grid_f[rows][c], grid_f[rows][c + 1], grid_b[rows][c + 1]))
        bm_m.faces.new((grid_f[0][c], grid_b[0][c], grid_b[0][c + 1], grid_f[0][c + 1]))
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    parts.append(create_mesh_obj("FlowingHairMane", bm_m, mat=hair_mat, smooth=True))

    # 4. Delicate Princess Tiara / Dainty Blossom Wreath seated snugly onto the crown!
    if is_star:
        dpts = [(0.154 * math.sin(t * math.radians(66)), 0.132 * math.cos(t * math.radians(66)) + 0.004, head_z + 0.168 + 0.040 * (math.cos(t * math.pi * 0.5) ** 2), 0.0095 if abs(t) < 0.35 else 0.0064) for t in (-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0)]
        parts.append(create_curve_tube("StarDiadem", dpts, mat=gold_mat, ring_segs=5, curve_res=2))
        parts.append(create_star_3d("DiademStar", outer_r=0.054, inner_r=0.023, thickness=0.020, location=(0.0, 0.144, head_z + 0.242), rotation=(math.radians(-14), 0.0, 0.0), mat=gem_mat))
        for sx in (-1.0, 1.0):
            parts.append(create_star_3d(f"DiademSide_{sx}", outer_r=0.030, inner_r=0.013, thickness=0.015, location=(0.078 * sx, 0.128, head_z + 0.210), rotation=(math.radians(-12), 0.0, math.radians(-22 * sx)), mat=gold_mat))
            parts.append(create_star_3d(f"HairStar_{sx}", outer_r=0.034, inner_r=0.015, thickness=0.015, location=(0.100 * sx, -0.184, head_z + 0.045), rotation=(math.radians(18), 0.0, math.radians(24 * sx)), mat=gem_mat))
    else:
        vpts = [(0.156 * math.sin(t * math.radians(70)), 0.132 * math.cos(t * math.radians(70)) + 0.004, head_z + 0.172 + 0.026 * math.cos(t * math.pi * 0.5), 0.0078) for t in (-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0)]
        parts.append(create_curve_tube("FlowerVine", vpts, mat=gold_mat, ring_segs=4, curve_res=2))
        for fi in range(5):
            t = -0.82 + 0.41 * fi
            ang = t * math.radians(64)
            fx, fy, fz = 0.156 * math.sin(ang), 0.138 * math.cos(ang) + 0.006, head_z + 0.186 + 0.026 * math.cos(t * math.pi * 0.5)
            parts.append(create_uv_sphere(f"FlCore_{fi}", radius=0.013, segments=6, rings=4, location=(fx, fy + 0.008, fz), mat=gold_mat))
            for pi in range(5):
                pa = 2.0 * math.pi * pi / 5.0
                fp = create_uv_sphere(f"FlP_{fi}_{pi}", radius=0.018, segments=6, rings=4, scale=(0.86, 0.45, 1.15), location=(fx + 0.020 * math.cos(pa) * math.cos(ang), fy + 0.006 - 0.020 * math.cos(pa) * math.sin(ang), fz + 0.020 * math.sin(pa)), rotation=(math.radians(-14), 0.0, -ang), mat=outfit_mat)
                parts.append(map_obj_to_atlas_col(fp, 2 + fi))

        parts.append(create_uv_sphere("HairBowKnot", radius=0.026, segments=8, rings=5, location=(0.0, -0.194, head_z + 0.055), mat=gold_mat))
        for sx in (-1.0, 1.0):
            parts.append(create_curve_tube(f"HairBow_{sx}", [
                (0.012 * sx, -0.194, head_z + 0.055, 0.013), (0.078 * sx, -0.208, head_z + 0.092, 0.030),
                (0.116 * sx, -0.214, head_z + 0.055, 0.030), (0.074 * sx, -0.204, head_z + 0.020, 0.022),
                (0.014 * sx, -0.194, head_z + 0.050, 0.012),
            ], mat=outfit_mat, ring_segs=5, curve_res=2, flatness=0.35, atlas_col=2 if sx < 0 else 6))

    return parts


# ==================== SHOWSTOPPER LEAN FILIGREE WINGS ====================

def _wing_camber_y(x_abs: float, z: float) -> float:
    return -0.145 * (x_abs ** 1.65) + 0.035 * math.sin(x_abs * 2.2)


def _create_uv_wing_membrane(name: str, ctrl_2d: list[tuple[float, float]], side: float, thickness: float, mat):
    smooth_raw = _catmull_closed(ctrl_2d, subs=2)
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

    m_up, up_curve = _create_uv_wing_membrane(f"WingUpMem_{tag}", upper_ctrl, side, thickness=0.026, mat=wing_mat)
    m_lo, lo_curve = _create_uv_wing_membrane(f"WingLoMem_{tag}", lower_ctrl, side, thickness=0.022, mat=wing_mat)
    parts.extend([m_up, m_lo])

    for wtag, contour, rad in (("UpRim", up_curve, 0.015), ("LoRim", lo_curve, 0.013)):
        rim_3d = [(x * side, _wing_camber_y(abs(x), z), z, rad) for x, z in contour]
        parts.append(create_curve_tube(f"{wtag}_{tag}", rim_3d, mat=gold_mat, ring_segs=4, curve_res=1, closed=True))

    vein_curves = [
        [(0.04, 0.02, 0.022), (0.42, 0.32, 0.019), (0.86, 0.58, 0.017), (1.32, 0.72, 0.012)],
        [(0.08, 0.01, 0.020), (0.48, 0.22, 0.018), (0.92, 0.36, 0.016), (1.28, 0.40, 0.011)],
        [(0.12, -0.01, 0.019), (0.50, 0.09, 0.016), (0.88, 0.14, 0.014), (1.10, 0.11, 0.010)],
        [(0.42, 0.32, 0.016), (0.58, 0.48, 0.015), (0.76, 0.44, 0.014), (0.72, 0.28, 0.013)],
        [(0.06, -0.04, 0.020), (0.36, -0.22, 0.017), (0.64, -0.46, 0.015), (0.72, -0.72, 0.011)],
        [(0.14, -0.06, 0.017), (0.52, -0.18, 0.015), (0.82, -0.34, 0.014), (0.92, -0.44, 0.011)],
    ]
    for vi, vc in enumerate(vein_curves):
        parts.append(create_curve_tube(f"Vein_{tag}_{vi}", [(x * side, _wing_camber_y(abs(x), z), z, r) for (x, z, r) in vc], mat=gold_mat, ring_segs=4, curve_res=2))

    parts.append(create_uv_sphere(f"Clasp_{tag}", radius=0.048, segments=8, rings=5, scale=(0.8, 0.6, 1.3), location=(0.04 * side, -0.01, 0.0), mat=gold_mat))

    if is_star:
        for si, (sx, sz, sr, sth) in enumerate((
            (1.12, 0.66, 0.148, 0.070), (0.66, 0.42, 0.110, 0.062), (1.16, 0.34, 0.092, 0.056),
            (0.84, 0.14, 0.078, 0.052), (0.66, -0.44, 0.112, 0.062), (0.38, -0.26, 0.074, 0.052),
        )):
            parts.append(create_star_3d(f"WStar_{tag}_{si}", outer_r=sr, inner_r=sr * 0.43, thickness=sth, location=(sx * side, _wing_camber_y(sx, sz), sz), rotation=(0.0, math.radians(14 * side * (si % 2)), math.radians(-14 * side)), mat=gem_mat if si % 2 == 0 else gold_mat))
    else:
        for gi, (gx, gz, gr, col_idx) in enumerate((
            (1.18, 0.68, 0.052, 2), (1.16, 0.38, 0.048, 3), (0.98, 0.14, 0.044, 4),
            (0.64, 0.40, 0.042, 5), (0.76, -0.28, 0.046, 6), (0.66, -0.54, 0.048, 7),
        )):
            wy = _wing_camber_y(gx, gz)
            g = create_uv_sphere(f"WGem_{tag}_{gi}", radius=gr, segments=7, rings=5, scale=(1.0, 0.72, 1.25), location=(gx * side, wy, gz), mat=outfit_mat)
            parts.append(map_obj_to_atlas_col(g, col_idx))
            parts.append(create_torus(f"WBezel_{tag}_{gi}", major_radius=gr * 1.02, minor_radius=0.010, major_seg=8, minor_seg=4, location=(gx * side, wy, gz), rotation=(math.radians(90), 0.0, 0.0), mat=gold_mat))

    join_children_to_mesh(parts, f"WingMesh{tag}", pivot=(0.0, 0.0, 0.0), parent=wing_root)
    return wing_root


def build_fairy(variant: str):
    reset_scene()
    is_star = (variant == "star")
    root = create_empty("FairyStar" if is_star else "FairyRainbow")

    face_img = build_face_texture(variant, size=512)
    eye_img = build_eye_texture(variant, size=256)
    wing_img = build_wing_texture(variant, size=512)
    outfit_img = build_outfit_atlas(variant, size=256)
    hair_img = build_hair_texture(variant, size=256)

    m_face = make_textured_material(
        f"FaceMat_{variant}", face_img, roughness=0.66,
        emission_image=face_img, emission_strength=0.07, specular=0.10,
    )
    m_eye = make_textured_material(
        f"EyeMat_{variant}", eye_img, roughness=0.06, metallic=0.0,
        emission_image=eye_img, emission_strength=0.18, specular=0.88,
    )
    m_lash = make_material(
        f"LashMat_{variant}", "#2B1836" if is_star else "#3E143A",
        roughness=0.45, metallic=0.0, specular=0.18,
    )
    m_outfit = make_textured_material(
        f"OutfitMat_{variant}", outfit_img, roughness=0.58,
        emission_image=outfit_img, emission_strength=0.05, double_sided=True, specular=0.14,
    )
    m_hair = make_textured_material(
        f"HairMat_{variant}", hair_img, roughness=0.32,
        emission_image=hair_img, emission_strength=0.05, specular=0.42,
    )
    m_gold = make_material("FairyGold", "#FFD644", roughness=0.22, metallic=0.62, emission_hex="#FFB81C", emission_strength=0.20)
    m_gem = make_material(
        "GemStar" if is_star else "GemRB",
        "#FFF6AA" if is_star else "#66F4FF",
        roughness=0.14,
        metallic=0.12,
        emission_hex="#FFDE48" if is_star else "#32E8FF",
        emission_strength=0.78,
    )
    m_wing = make_textured_material(
        f"WingMat_{variant}", wing_img, roughness=0.20, metallic=0.06,
        emission_image=wing_img, emission_strength=0.32 if is_star else 0.28,
        double_sided=True, specular=0.48,
    )

    body_parts = []
    head_z = 1.355
    body_parts.extend(create_sculpted_head(m_face, m_eye, m_lash, m_outfit, center_z=head_z))
    body_parts.extend(create_silky_hair_and_crown(m_hair, m_outfit, m_gold, m_gem, is_star, head_z=head_z))
    body_parts.extend(create_body_and_gown(m_outfit, m_gold, m_gem, is_star))
    body_parts.extend(create_limbs_and_wand(m_outfit, m_gold, m_gem, is_star))

    join_children_to_mesh(body_parts, "BodyMesh", pivot=(0.0, 0.0, 0.0), parent=root)

    wing_pivot_r = (0.068, -0.082, 0.99)
    wing_pivot_l = (-0.068, -0.082, 0.99)
    build_ornate_wing( 1.0, wing_pivot_r, root, m_wing, m_gold, m_gem, m_outfit, is_star)
    build_ornate_wing(-1.0, wing_pivot_l, root, m_wing, m_gold, m_gem, m_outfit, is_star)

    tri_total = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    mat_total = sum(len(o.data.materials) for o in bpy.data.objects if o.type == "MESH")
    print(f"[LEAN STATS] {variant}: {tri_total} tris, {mat_total} surface slots total!")

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, f"fairy_{variant}.blend"))
    export_glb(root, os.path.join(MODELS_DIR, f"fairy_{variant}.glb"))

    bg = "#1A2B66" if is_star else "#6EC4FF"
    render_preview(root, f"fairy_{variant}_front.png", cam_dir=(0.45, 2.35, 0.30), distance_mult=1.10, res=(680, 680), bg_hex=bg)
    render_preview(root, f"fairy_{variant}_back.png", cam_dir=(0.42, -2.35, 0.38), distance_mult=1.10, res=(680, 680), bg_hex=bg)

    head_marker = create_empty("FaceTarget", location=(0.0, 0.02, head_z))
    tmp_box = create_uv_sphere("_tmp_box", radius=0.28, segments=8, rings=6, location=(0.0, 0.0, 0.0), parent=head_marker)
    tmp_box.hide_render = True
    render_preview(head_marker, f"fairy_{variant}_closeup.png", cam_dir=(0.24, 2.3, 0.04), distance_mult=1.34, res=(640, 640), bg_hex=bg, lens=68)
    bpy.data.objects.remove(tmp_box, do_unlink=True)
    bpy.data.objects.remove(head_marker, do_unlink=True)


if __name__ == "__main__":
    build_fairy("star")
    build_fairy("rainbow")
