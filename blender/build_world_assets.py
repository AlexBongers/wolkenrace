"""Build ALL 18 world, track, landmark & particle 3D assets for Wolkenrace in Blender 5.3 (v5)!
Upgraded craft & balanced PBR materials (zero whiteout/yellowout!):
  - Sculpted lathe royal golden chalice trophy with crystal gem & filigree butterfly wings
  - Fairytale Wolkenkasteel with warm glowing arched windows, doorway, balconies & pennant flags
  - Lathe-sculpted teardrop pastel hot-air balloon with glowing burner throat & wicker basket
  - Lush 6-band rainbow speed ring & ornate fairy-winged golden ring
  - Grand finish arch with pastel bunting flags & cloud pillars
  - Crisp 1e/2e royal cloud podium & updated 512x512 studio launcher icon!
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    MODELS_DIR,
    PROJECT_ROOT,
    reset_scene,
    make_material,
    create_mesh_obj,
    create_lathe_mesh,
    create_uv_sphere,
    create_cylinder,
    create_torus,
    create_star_3d,
    create_extruded_profile,
    join_children_to_mesh,
    export_glb,
    render_preview,
    setup_studio_render,
)
from fairy_textures import build_world_palette_texture, make_textured_material
from build_fairies import map_obj_to_atlas_col, create_curve_tube


def _world_mats():
    """Shared calibrated PBR materials (compact 128x128 gradient atlas -> 16x less VRAM on mobile!)."""
    pal_img = build_world_palette_texture(128)
    m_pal = make_textured_material("WorldPalMat", pal_img, roughness=0.66, specular=0.16)
    m_pal_glow = make_textured_material("WorldPalGlowMat", pal_img, roughness=0.34, emission_image=pal_img, emission_strength=0.24, specular=0.30)
    m_gold = make_material("WorldGold", "#FFD240", roughness=0.22, metallic=0.60, emission_hex="#FFB418", emission_strength=0.22)
    m_star_glow = make_material("WorldStarGlow", "#FFF08A", roughness=0.18, metallic=0.26, emission_hex="#FFDA44", emission_strength=0.68)
    m_silver = make_material("WorldSilver", "#DDEEFF", roughness=0.20, metallic=0.64, emission_hex="#9CC0F2", emission_strength=0.18)
    return m_pal, m_pal_glow, m_gold, m_star_glow, m_silver


def _export_lean(objs, name: str, filename: str, ground_top_z: float | None = None):
    obj = join_children_to_mesh(objs, name, pivot=(0.0, 0.0, 0.0))
    if ground_top_z is not None:
        max_z = max(v.co.z for v in obj.data.vertices)
        for v in obj.data.vertices:
            v.co.z -= (max_z - ground_top_z)
        obj.data.update()
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"[ASSET] {filename}: {tris} tris, {len(obj.data.materials)} mat(s)")
    export_glb(obj, os.path.join(MODELS_DIR, filename))
    return obj


# ==================== 1. CLOUDS ====================

def build_cloud_platform():
    reset_scene()
    m_pal, _, _, _, _ = _world_mats()
    parts = [
        create_uv_sphere("Top", radius=3.25, segments=12, rings=8, scale=(1.26, 1.06, 0.36), location=(0.0, 0.0, -0.78), mat=m_pal),
        create_uv_sphere("TopCrown", radius=2.15, segments=10, rings=6, scale=(1.15, 0.95, 0.42), location=(-0.35, 0.25, -0.58), mat=m_pal),
    ]
    for i, (x, y, z, r, sc) in enumerate((
        ( 2.85,  1.25, -0.92, 1.72, (1.12, 1.02, 0.68)),
        (-2.75,  1.35, -0.88, 1.82, (1.12, 1.00, 0.70)),
        ( 2.55, -1.65, -0.98, 1.66, (1.10, 1.00, 0.66)),
        (-2.65, -1.55, -0.96, 1.74, (1.10, 1.02, 0.68)),
        ( 0.25,  2.45, -0.90, 1.80, (1.22, 0.95, 0.66)),
        (-0.30, -2.45, -0.95, 1.76, (1.20, 0.96, 0.65)),
        ( 3.60, -0.15, -1.14, 1.42, (1.02, 1.08, 0.64)),
        (-3.55, -0.10, -1.10, 1.46, (1.04, 1.06, 0.64)),
        ( 0.00,  0.00, -1.65, 2.55, (1.28, 1.08, 0.56)),
    )):
        parts.append(create_uv_sphere(f"P_{i}", radius=r, segments=9, rings=6, scale=sc, location=(x, y, z), mat=m_pal))
    obj = join_children_to_mesh(parts, "CloudPlatform", pivot=(0.0, 0.0, 0.0))
    map_obj_to_atlas_col(obj, 0)
    max_z = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= max_z
    obj.data.update()
    print(f"[ASSET] cloud_platform.glb: {sum(len(p.vertices)-2 for p in obj.data.polygons)} tris, 1 mat")
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_platform.glb"))


def build_cloud_boost():
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    cloud_parts = [create_uv_sphere("BT", radius=3.35, segments=12, rings=8, scale=(1.26, 1.16, 0.34), location=(0.0, 0.0, -0.80), mat=m_pal)]
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        r_var = 1.62 + 0.14 * math.sin(i * 1.9)
        cloud_parts.append(create_uv_sphere(f"BP_{i}", radius=r_var, segments=9, rings=6, scale=(1.1, 1.1, 0.64), location=(3.15 * math.cos(ang), 2.85 * math.sin(ang), -0.94), mat=m_pal))
    cloud_parts.append(create_uv_sphere("BB", radius=2.75, segments=9, rings=6, scale=(1.26, 1.16, 0.54), location=(0.0, 0.0, -1.65), mat=m_pal))
    c_mesh = join_children_to_mesh(cloud_parts, "BoostCloudBody", pivot=(0.0, 0.0, 0.0))
    map_obj_to_atlas_col(c_mesh, 1)  # Warm golden-apricot turbo cloud!

    orn_parts = [c_mesh]
    orn_parts.append(create_torus("BHalo", major_radius=3.22, minor_radius=0.18, major_seg=20, minor_seg=6, location=(0.0, 0.0, -0.16), scale=(1.08, 1.0, 1.0), mat=m_gold))
    orn_parts.append(create_torus("BHaloInner", major_radius=2.86, minor_radius=0.08, major_seg=18, minor_seg=5, location=(0.0, 0.0, -0.06), scale=(1.06, 1.0, 1.0), mat=m_star_glow))
    # Crisp forward-pointing launch chevrons (pointing along -Y/+Y track flow)
    for idx, y_off in enumerate((-1.25, 0.0, 1.25)):
        m_c = m_star_glow if idx == 1 else m_gold
        for sx in (-1.0, 1.0):
            orn_parts.append(create_cylinder(f"Chev_{idx}_{sx}", radius1=0.18, radius2=0.14, depth=1.60, segments=6, location=(0.58 * sx, y_off + 0.25, 0.26), rotation=(math.radians(90), 0.0, math.radians(-42 * sx)), mat=m_c))
    for sx in (-1.0, 1.0):
        orn_parts.append(create_star_3d(f"BSt_{sx}", outer_r=0.52, inner_r=0.22, thickness=0.18, location=(3.68 * sx, 0.0, 0.22), rotation=(math.radians(90), 0.0, 0.0), mat=m_star_glow))
    _export_lean(orn_parts, "CloudBoost", "cloud_boost.glb", ground_top_z=0.18)


def build_cloud_wide():
    reset_scene()
    m_pal, _, _, _, _ = _world_mats()
    parts = [create_uv_sphere("WM", radius=6.8, segments=14, rings=9, scale=(1.35, 1.05, 0.28), location=(0.0, 0.0, -1.65), mat=m_pal)]
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        r = 2.6 + 0.45 * math.sin(i * 2.1)
        parts.append(create_uv_sphere(f"WP_{i}", radius=r, segments=9, rings=6, scale=(1.16, 1.06, 0.62), location=(7.8 * math.cos(ang), 6.0 * math.sin(ang), -1.75), mat=m_pal))
    parts.append(create_uv_sphere("WB", radius=6.2, segments=10, rings=6, scale=(1.30, 1.0, 0.48), location=(0.0, 0.0, -3.1), mat=m_pal))
    obj = join_children_to_mesh(parts, "CloudWide", pivot=(0.0, 0.0, 0.0))
    map_obj_to_atlas_col(obj, 0)
    max_z = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= max_z
    obj.data.update()
    print(f"[ASSET] cloud_wide.glb: {sum(len(p.vertices)-2 for p in obj.data.polygons)} tris, 1 mat")
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_wide.glb"))


def build_cloud_puff():
    """Ultra-lean ~200-tri stylized cumulus puff for 120x MultiMesh parallax on Adreno 619!"""
    reset_scene()
    m_pal, _, _, _, _ = _world_mats()
    parts = [
        create_uv_sphere("P0", radius=1.58, segments=8, rings=5, scale=(1.22, 1.0, 0.74), location=(0.0, 0.0, 0.05), mat=m_pal),
        create_uv_sphere("P1", radius=1.18, segments=7, rings=4, scale=(1.12, 1.0, 0.74), location=(1.38, 0.14, -0.18), mat=m_pal),
        create_uv_sphere("P2", radius=1.12, segments=7, rings=4, scale=(1.12, 1.0, 0.74), location=(-1.32, -0.10, -0.22), mat=m_pal),
        create_uv_sphere("P3", radius=1.02, segments=7, rings=4, scale=(1.22, 1.0, 0.60), location=(0.10, 0.46, -0.34), mat=m_pal),
    ]
    obj = join_children_to_mesh(parts, "CloudPuff", pivot=(0.0, 0.0, 0.0))
    map_obj_to_atlas_col(obj, 0)
    print(f"[ASSET] cloud_puff.glb: {sum(len(p.vertices)-2 for p in obj.data.polygons)} tris, 1 mat")
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_puff.glb"))


# ==================== 2. SPEED RINGS & COLLECTIBLE STARS ====================

def build_ring_gold():
    reset_scene()
    _, _, m_gold, m_star_glow, _ = _world_mats()
    parts = [
        create_torus("MainRing", major_radius=3.18, minor_radius=0.26, major_seg=22, minor_seg=7, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold),
        create_torus("OuterBead", major_radius=3.44, minor_radius=0.075, major_seg=20, minor_seg=5, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold),
        create_torus("InnerGlow", major_radius=2.86, minor_radius=0.095, major_seg=20, minor_seg=5, rotation=(math.radians(90), 0.0, 0.0), mat=m_star_glow),
    ]
    # Swept sculpted fairy mini-wings on both flanks
    for sx in (-1.0, 1.0):
        w_up = [(3.32 * sx, -0.10), (4.05 * sx, 0.28), (4.72 * sx, 1.08), (4.30 * sx, 1.38), (3.72 * sx, 0.80), (3.36 * sx, 0.36)]
        w_lo = [(3.30 * sx, -0.22), (3.92 * sx, -0.35), (4.25 * sx, -0.82), (3.85 * sx, -0.96), (3.44 * sx, -0.60)]
        for wtag, wpts, wm in (("U", w_up, m_star_glow), ("L", w_lo, m_gold)):
            pts = list(wpts)
            if sx < 0:
                pts.reverse()
            parts.append(create_extruded_profile(f"RWing_{wtag}_{sx}", pts, thickness=0.14, curve_y=0.0, mat=wm))
    # Crown star at top + 6 jewel stars around ring
    parts.append(create_star_3d("CrownStar", outer_r=0.56, inner_r=0.24, thickness=0.18, location=(0.0, 0.0, 3.74), mat=m_star_glow))
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0 + math.pi / 6.0
        parts.append(create_star_3d(f"RSt_{i}", outer_r=0.34, inner_r=0.15, thickness=0.14, location=(3.58 * math.cos(ang), 0.0, 3.58 * math.sin(ang)), mat=m_star_glow if i % 2 == 0 else m_gold))
    _export_lean(parts, "RingGold", "ring_gold.glb")


def build_ring_rainbow():
    """Showstopper 6-color super-boost rainbow ring with golden filigree collars & glowing stars!"""
    reset_scene()
    _, m_pal_glow, m_gold, m_star_glow, _ = _world_mats()
    parts = []
    # Full 6-color concentric rainbow bands (lean mobile tessellation!)
    for idx, r_maj in enumerate((3.98, 3.82, 3.66, 3.50, 3.34, 3.18)):
        t = create_torus(f"Band_{idx}", major_radius=r_maj, minor_radius=0.10, major_seg=20, minor_seg=5, rotation=(math.radians(90), 0.0, 0.0), mat=m_pal_glow)
        parts.append(map_obj_to_atlas_col(t, 2 + idx))
    # Golden inner & outer framing filigree rims
    parts.append(create_torus("RBGoldOut", major_radius=4.10, minor_radius=0.08, major_seg=20, minor_seg=5, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold))
    parts.append(create_torus("RBGoldIn", major_radius=3.06, minor_radius=0.08, major_seg=20, minor_seg=5, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold))
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0 + math.pi / 6.0
        parts.append(create_star_3d(f"RBSt_{i}", outer_r=0.54, inner_r=0.23, thickness=0.18, location=(4.34 * math.cos(ang), 0.0, 4.34 * math.sin(ang)), mat=m_star_glow))
    _export_lean(parts, "RingRainbow", "ring_rainbow.glb")


def build_star_collectible():
    """Plump gleaming 3D golden sky-star pickup (1 single material -> half the draw calls on mobile!)."""
    reset_scene()
    _, _, _, m_star_glow, _ = _world_mats()
    parts = [
        create_star_3d("PickupStar", outer_r=0.78, inner_r=0.35, thickness=0.38, mat=m_star_glow),
        create_torus("PickupHalo", major_radius=0.92, minor_radius=0.055, major_seg=18, minor_seg=5, rotation=(math.radians(78), math.radians(16), 0.0), mat=m_star_glow),
    ]
    _export_lean(parts, "StarCollectible", "star_collectible.glb")


# ==================== 3. FINISH ARCH, PODIUM & TROPHIES ====================

def build_finish_arch():
    """Grand rainbow & cloud victory arch with fluted pillars & celebratory bunting."""
    reset_scene()
    m_pal, m_pal_glow, m_gold, m_star_glow, _ = _world_mats()
    parts = []
    for sx in (-1.0, 1.0):
        for tag, r, loc, sc in (
            ("A", 2.35, (7.2 * sx, 0.0, 1.2), (1.15, 1.15, 0.80)),
            ("B", 1.75, (8.6 * sx, 0.6, 0.8), (1.0, 1.0, 1.0)),
            ("C", 1.65, (6.0 * sx, -0.7, 0.7), (1.0, 1.0, 1.0)),
        ):
            c = create_uv_sphere(f"Base{tag}_{sx}", radius=r, segments=12, rings=8, scale=sc, location=loc, mat=m_pal)
            parts.append(map_obj_to_atlas_col(c, 0))
        parts.append(create_lathe_mesh(f"Col_{sx}", [
            (0.84, 1.3), (0.72, 1.7), (0.58, 2.0), (0.52, 4.4), (0.48, 6.8), (0.76, 7.2), (0.86, 7.6), (0.62, 7.9)
        ], segments=14, location=(7.2 * sx, 0.0, 0.0), mat=m_gold))
        parts.append(create_star_3d(f"ColSt_{sx}", outer_r=0.96, inner_r=0.43, thickness=0.30, location=(7.2 * sx, 0.0, 9.1), mat=m_star_glow))

    for b_idx in range(6):
        arch_r = 7.2 + (b_idx - 2.5) * 0.44
        pts = [(arch_r * math.cos(math.pi * s / 12.0), 0.0, 5.2 + arch_r * math.sin(math.pi * s / 12.0) * 0.88, 0.25) for s in range(13)]
        parts.append(create_curve_tube(f"ArchBand_{b_idx}", pts, mat=m_pal_glow, ring_segs=5, curve_res=1, atlas_col=2 + b_idx))

    parts.append(create_star_3d("ApexStar", outer_r=1.82, inner_r=0.78, thickness=0.48, location=(0.0, 0.0, 13.1), mat=m_star_glow))
    for i in range(9):
        ang = math.pi * (i + 1) / 10.0
        bx = 5.85 * math.cos(ang)
        bz = 5.2 + 5.85 * math.sin(ang) * 0.88 - 0.82
        if i % 2 == 0:
            parts.append(create_star_3d(f"Hang_{i}", outer_r=0.44, inner_r=0.19, thickness=0.14, location=(bx, 0.0, bz), mat=m_star_glow))
        else:
            pen = create_cylinder(f"Pen_{i}", radius1=0.02, radius2=0.44, depth=0.82, segments=4, location=(bx, 0.0, bz - 0.15), mat=m_pal_glow)
            parts.append(map_obj_to_atlas_col(pen, 2 + (i % 6)))
    _export_lean(parts, "FinishArch", "finish_arch.glb")


def build_podium_stand():
    """Royal golden-rimmed fairytale cloud award podium (elevated 1e dais + trophy plinth + 2e silver dais)."""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, m_silver = _world_mats()
    parts = []
    # 1st-place cloud pedestal (x = -1.1, top z = 1.12)
    c1 = create_cylinder("Step1", radius1=1.48, radius2=1.38, depth=1.10, segments=22, location=(-1.1, 0.0, 0.55), mat=m_pal)
    parts.append(map_obj_to_atlas_col(c1, 0))
    parts.append(create_torus("Rim1Top", major_radius=1.38, minor_radius=0.095, major_seg=26, minor_seg=8, location=(-1.1, 0.0, 1.10), mat=m_gold))
    parts.append(create_torus("Rim1Bot", major_radius=1.48, minor_radius=0.075, major_seg=24, minor_seg=7, location=(-1.1, 0.0, 0.16), mat=m_gold))
    parts.append(create_star_3d("Step1Star", outer_r=0.48, inner_r=0.21, thickness=0.14, location=(-1.1, 1.44, 0.62), mat=m_star_glow))

    # Central royal trophy plinth (x = 0.48, top z = 0.84)
    ct = create_cylinder("TrophyPlinth", radius1=0.82, radius2=0.72, depth=0.82, segments=20, location=(0.48, 0.15, 0.41), mat=m_pal)
    parts.append(map_obj_to_atlas_col(ct, 1))
    parts.append(create_torus("RimTrophy", major_radius=0.74, minor_radius=0.08, major_seg=22, minor_seg=7, location=(0.48, 0.15, 0.82), mat=m_gold))

    # 2nd-place silver cloud step (x = 2.08, top z = 0.64)
    c2 = create_cylinder("Step2", radius1=1.28, radius2=1.18, depth=0.64, segments=20, location=(2.08, -0.35, 0.32), mat=m_pal)
    parts.append(map_obj_to_atlas_col(c2, 0))
    parts.append(create_torus("Rim2Top", major_radius=1.20, minor_radius=0.085, major_seg=24, minor_seg=7, location=(2.08, -0.35, 0.64), mat=m_silver))

    # Lush cloud cushions wrapping the base
    for i, (px, py, pr) in enumerate((
        (-2.25, 0.42, 0.88), (-1.10, 1.15, 0.74), (0.42, 1.05, 0.70),
        (1.95, 0.62, 0.76), (3.05, -0.22, 0.84), (0.30, -1.12, 0.90), (-1.75, -0.95, 0.80),
    )):
        p = create_uv_sphere(f"PodCld_{i}", radius=pr, segments=10, rings=7, scale=(1.22, 1.02, 0.64), location=(px, py, 0.20), mat=m_pal)
        parts.append(map_obj_to_atlas_col(p, 0))

    _export_lean(parts, "PodiumStand", "podium_stand.glb")


def build_trophy_gold():
    """Showpiece lathe-sculpted royal golden fairy chalice on cloud base with sapphire crystal & butterfly wings!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    m_gem = make_material("TrophyGem", "#26D4FF", roughness=0.10, metallic=0.20, emission_hex="#18B8FF", emission_strength=0.65)
    parts = []
    # Fluffy cloud pillow base
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        tc = create_uv_sphere(f"TC_{i}", radius=0.28, segments=10, rings=7, scale=(1.22, 1.22, 0.70), location=(0.33 * math.cos(ang), 0.33 * math.sin(ang), 0.14), mat=m_pal)
        parts.append(map_obj_to_atlas_col(tc, 0))
    tcm = create_uv_sphere("TCM", radius=0.39, segments=12, rings=8, scale=(1.2, 1.2, 0.68), location=(0.0, 0.0, 0.18), mat=m_pal)
    parts.append(map_obj_to_atlas_col(tcm, 0))

    # Smooth continuous lathe-turned golden chalice!
    chalice_profile = [
        (0.45, 0.26), (0.46, 0.34), (0.36, 0.44), (0.20, 0.50),
        (0.13, 0.58), (0.20, 0.68), (0.12, 0.78), (0.16, 0.86),
        (0.32, 0.96), (0.44, 1.14), (0.50, 1.36), (0.56, 1.48),
        (0.52, 1.54), (0.44, 1.46), (0.36, 1.16), (0.14, 0.96),
    ]
    parts.append(create_lathe_mesh("RoyalChalice", chalice_profile, segments=26, mat=m_gold, cap_bottom=True, cap_top=True))
    parts.append(create_torus("CupRim", major_radius=0.54, minor_radius=0.055, major_seg=26, minor_seg=9, location=(0.0, 0.0, 1.50), mat=m_gold))
    parts.append(create_torus("WaistBand", major_radius=0.20, minor_radius=0.036, major_seg=20, minor_seg=8, location=(0.0, 0.0, 0.68), mat=m_star_glow))

    # Faceted glowing crystal emblem in gold bezel on both front & back so spinning looks gorgeous!
    for sy in (-1.0, 1.0):
        parts.append(create_uv_sphere(f"Gem_{sy}", radius=0.135, segments=12, rings=8, scale=(1.0, 0.46, 1.28), location=(0.0, 0.47 * sy, 1.20), mat=m_gem))
        parts.append(create_torus(f"GemBez_{sy}", major_radius=0.145, minor_radius=0.024, major_seg=16, minor_seg=7, location=(0.0, 0.46 * sy, 1.20), rotation=(math.radians(90), 0.0, 0.0), scale=(1.0, 1.25, 1.0), mat=m_gold))

    # Graceful sculpted butterfly-wing chalice handles with gold framing!
    up_w = [(0.42, 1.08), (0.64, 1.24), (0.94, 1.52), (1.14, 1.74), (1.10, 1.84), (0.92, 1.78), (0.66, 1.56), (0.48, 1.28)]
    lo_w = [(0.36, 1.04), (0.62, 1.08), (0.86, 1.00), (0.90, 0.84), (0.72, 0.76), (0.46, 0.84), (0.32, 0.94)]
    for sx in (-1.0, 1.0):
        for wtag, wraw, wm in (("Up", up_w, m_gold), ("Lo", lo_w, m_gold)):
            pts = [(x * sx, z) for x, z in wraw]
            if sx < 0:
                pts.reverse()
            parts.append(create_extruded_profile(f"TW_{wtag}_{sx}", pts, thickness=0.072, curve_y=0.04, mat=wm))
        parts.append(create_star_3d(f"WingCrest_{sx}", outer_r=0.14, inner_r=0.06, thickness=0.06, location=(0.86 * sx, 0.0, 1.52), mat=m_star_glow))

    parts.append(create_star_3d("TrophyStar", outer_r=0.40, inner_r=0.18, thickness=0.16, location=(0.0, 0.0, 1.86), mat=m_star_glow))
    obj = _export_lean(parts, "TrophyGold", "trophy_gold.glb")
    render_preview(obj, "trophy_preview.png", cam_dir=(0.55, 2.25, 0.42), distance_mult=1.22, res=(600, 600), bg_hex="#1E2C66")


def build_medal_silver():
    reset_scene()
    m_pal, _, m_gold, m_star_glow, m_silver = _world_mats()
    parts = [
        create_cylinder("Disk", radius1=0.60, radius2=0.60, depth=0.13, segments=24, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_silver),
        create_torus("Rim", major_radius=0.60, minor_radius=0.075, major_seg=24, minor_seg=8, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_silver),
        create_torus("InnerRim", major_radius=0.48, minor_radius=0.032, major_seg=20, minor_seg=6, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_gold),
        create_star_3d("MStar", outer_r=0.34, inner_r=0.15, thickness=0.19, location=(0.0, 0.0, 0.65), mat=m_star_glow),
    ]
    for sx in (-1.0, 1.0):
        rb = create_cylinder(f"Rib_{sx}", radius1=0.13, radius2=0.13, depth=0.68, segments=8, location=(0.18 * sx, 0.0, 1.38), rotation=(0.0, math.radians(18 * sx), 0.0), scale=(1.0, 0.25, 1.0), mat=m_pal)
        parts.append(map_obj_to_atlas_col(rb, 6 if sx < 0 else 2))
    _export_lean(parts, "MedalSilver", "medal_silver.glb")


# ==================== 4. SCENIC BLENDER SKY LANDMARKS & PARTICLES ====================

def build_sky_rainbow():
    """Giant sweeping fairytale rainbow arch anchored in two fluffy clouds."""
    reset_scene()
    m_pal, m_pal_glow, _, _, _ = _world_mats()
    parts = []
    for b in range(6):
        r = 68.0 + b * 2.8
        pts = [(r * math.cos(math.pi * s / 14.0), 0.0, r * math.sin(math.pi * s / 14.0) * 0.85, 1.55) for s in range(15)]
        parts.append(create_curve_tube(f"SkyRB_{b}", pts, mat=m_pal_glow, ring_segs=5, curve_res=1, atlas_col=2 + b))
    for sx in (-1.0, 1.0):
        for i, (dx, dy, dz, rr) in enumerate(((0, 0, 0, 13.5), (9 * sx, 2, -2, 10.0), (-8 * sx, -2, -2, 10.5))):
            c = create_uv_sphere(f"RBCld_{sx}_{i}", radius=rr, segments=10, rings=7, scale=(1.2, 1.0, 0.72), location=(75.0 * sx + dx, dy, dz), mat=m_pal)
            parts.append(map_obj_to_atlas_col(c, 0))
    _export_lean(parts, "SkyRainbow", "sky_rainbow.glb")


def build_cloud_castle():
    """Dreamy fairytale floating Wolkenkasteel with glowing warm windows, balconies, pennants & spires!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    m_win = make_material("CastleWindowGlow", "#FFE68A", roughness=0.2, emission_hex="#FFC94A", emission_strength=1.25)
    parts = []

    # Layered fluffy floating cloud island base
    for i, (x, y, z, r) in enumerate((
        (0, 0, -2.5, 11.5), (9.5, 3, -3.5, 7.6), (-9.5, 2, -3.2, 7.8),
        (4.5, -7.2, -3.8, 7.0), (-5.2, -6.5, -3.6, 6.8), (0.0, 7.8, -3.6, 6.6),
    )):
        c = create_uv_sphere(f"CCld_{i}", radius=r, segments=10, rings=7, scale=(1.25, 1.1, 0.54), location=(x, y, z), mat=m_pal)
        parts.append(map_obj_to_atlas_col(c, 0))

    # Central fairytale keep with balcony collar, glowing arched windows & grand golden gate!
    keep = create_cylinder("Keep", radius1=5.6, radius2=5.1, depth=10.0, segments=14, location=(0, 0, 4.8), mat=m_pal)
    parts.append(map_obj_to_atlas_col(keep, 0))
    parts.append(create_torus("KeepBalcony", major_radius=5.45, minor_radius=0.38, major_seg=16, minor_seg=6, location=(0, 0, 9.6), mat=m_gold))
    k_roof = create_cylinder("KeepRoof", radius1=6.2, radius2=0.12, depth=9.2, segments=14, location=(0, 0, 14.2), mat=m_pal)
    parts.append(map_obj_to_atlas_col(k_roof, 2))
    parts.append(create_star_3d("CastleStar", outer_r=1.75, inner_r=0.76, thickness=0.48, location=(0, 0, 20.0), mat=m_star_glow))

    # Warm glowing keep windows around the palace
    for wi in range(6):
        ang = 2.0 * math.pi * wi / 6.0
        parts.append(create_uv_sphere(f"KWin_{wi}", radius=0.85, segments=8, rings=6, scale=(0.65, 0.40, 1.45), location=(5.25 * math.cos(ang), 5.25 * math.sin(ang), 6.2), rotation=(0.0, 0.0, ang + math.pi * 0.5), mat=m_win))
    # Grand arched glowing entrance portal
    parts.append(create_uv_sphere("GateGlow", radius=1.55, segments=10, rings=7, scale=(0.90, 0.45, 1.55), location=(0.0, -5.35, 2.2), mat=m_win))
    parts.append(create_torus("GateArch", major_radius=1.62, minor_radius=0.22, major_seg=14, minor_seg=6, location=(0.0, -5.45, 2.2), rotation=(math.radians(90), 0.0, 0.0), scale=(0.95, 1.45, 1.0), mat=m_gold))

    turrets = [
        ( 7.0,  2.2, 12.2, 2.15, 6),
        (-7.0,  2.2, 12.2, 2.15, 7),
        ( 5.4, -5.6,  9.8, 1.85, 4),
        (-5.4, -5.6,  9.8, 1.85, 5),
        ( 0.0,  6.5, 11.2, 2.05, 2),
    ]
    for idx, (tx, ty, th, tr, rcol) in enumerate(turrets):
        tw = create_cylinder(f"Tw_{idx}", radius1=tr, radius2=tr * 0.90, depth=th, segments=12, location=(tx, ty, th * 0.5), mat=m_pal)
        parts.append(map_obj_to_atlas_col(tw, 0))
        parts.append(create_torus(f"TwRing_{idx}", major_radius=tr * 1.05, minor_radius=0.22, major_seg=14, minor_seg=6, location=(tx, ty, th - 0.15), mat=m_gold))
        rf = create_cylinder(f"Rf_{idx}", radius1=tr * 1.32, radius2=0.06, depth=th * 0.56, segments=12, location=(tx, ty, th + th * 0.28), mat=m_pal)
        parts.append(map_obj_to_atlas_col(rf, rcol))
        spire_top = th + th * 0.58
        parts.append(create_uv_sphere(f"Finial_{idx}", radius=0.52, segments=8, rings=6, location=(tx, ty, spire_top), mat=m_gold))
        # Cute fluttering triangular pennant flag on each spire!
        flag = create_cylinder(f"Flag_{idx}", radius1=0.02, radius2=0.62, depth=2.1, segments=3, location=(tx + 1.05, ty, spire_top + 0.35), rotation=(0.0, math.radians(90), 0.0), scale=(0.25, 1.0, 1.0), mat=m_pal)
        parts.append(map_obj_to_atlas_col(flag, 2 + ((idx + 2) % 6)))
        # Glowing turret windows
        for w_ang in (-0.8, 0.8, 2.4):
            parts.append(create_uv_sphere(f"TWin_{idx}_{w_ang:.1f}", radius=0.48, segments=7, rings=5, scale=(0.62, 0.40, 1.45), location=(tx + tr * 0.94 * math.cos(w_ang), ty + tr * 0.94 * math.sin(w_ang), th * 0.68), rotation=(0.0, 0.0, w_ang + math.pi * 0.5), mat=m_win))

    _export_lean(parts, "CloudCastle", "cloud_castle.glb")


def build_sky_balloon():
    """Sculpted teardrop storybook fairy hot-air balloon with glowing burner & woven golden basket!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    parts = []
    # Smooth sculpted 6-gore teardrop balloon envelope!
    gore_profile = [
        (0.95, 2.50), (1.35, 3.05), (2.25, 3.85), (2.98, 4.90),
        (3.18, 5.95), (2.92, 6.95), (2.15, 7.75), (1.05, 8.22), (0.12, 8.38),
    ]
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        # Build each ribbed gore wedge subtly offset outward for classic puffy balloon panels
        lobe = create_lathe_mesh(
            f"Gore_{i}", gore_profile, segments=12,
            location=(0.36 * math.cos(ang), 0.36 * math.sin(ang), 0.0),
            scale=(0.88, 0.88, 1.0),
            mat=m_pal, atlas_col=2 + i, cap_bottom=False, cap_top=True,
        )
        parts.append(lobe)

    parts.append(create_torus("BellyRing", major_radius=3.26, minor_radius=0.14, major_seg=22, minor_seg=7, location=(0, 0, 5.65), mat=m_gold))
    parts.append(create_torus("ThroatRing", major_radius=1.18, minor_radius=0.12, major_seg=18, minor_seg=6, location=(0, 0, 2.52), mat=m_gold))
    # Warm glowing burner lantern inside the throat!
    parts.append(create_uv_sphere("BurnerGlow", radius=0.72, segments=10, rings=7, location=(0, 0, 2.72), mat=m_star_glow))
    parts.append(create_star_3d("BalTopStar", outer_r=0.80, inner_r=0.35, thickness=0.26, location=(0, 0, 8.85), mat=m_star_glow))

    # Lathe-turned cute basket + 4 suspension ropes
    parts.append(create_lathe_mesh("Basket", [
        (0.86, 0.0), (0.98, 0.25), (1.14, 1.25), (1.22, 1.38), (1.06, 1.40), (0.94, 0.35)
    ], segments=14, mat=m_gold))
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        parts.append(create_cylinder(f"Rope_{i}", radius1=0.055, radius2=0.055, depth=1.35, segments=5, location=(0.98 * math.cos(a), 0.98 * math.sin(a), 1.92), mat=m_gold))
    _export_lean(parts, "SkyBalloon", "sky_balloon.glb")


def build_crescent_moon():
    """Sculpted glowing storybook Crescent Moon cradling a tiny cloud & dangling stars!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    pts = []
    for i in range(15):
        t = i / 14.0
        ang = math.radians(-132.0 + t * 264.0)
        rad = 18.0
        thick = 6.2 * (math.sin(t * math.pi) ** 0.72)
        pts.append((rad * math.cos(ang), 0.0, rad * math.sin(ang), max(0.35, thick)))
    parts = [
        create_curve_tube("MoonArc", pts, mat=m_star_glow, ring_segs=12, curve_res=3, flatness=0.62),
        create_cylinder("String1", radius1=0.14, radius2=0.14, depth=8.5, segments=6, location=(9.5, 0.0, 9.2), mat=m_gold),
        create_star_3d("MoonStar1", outer_r=3.3, inner_r=1.45, thickness=1.1, location=(9.5, 0.0, 4.2), mat=m_star_glow),
        create_cylinder("String2", radius1=0.10, radius2=0.10, depth=6.2, segments=6, location=(14.0, 0.0, 0.2), mat=m_gold),
        create_star_3d("MoonStar2", outer_r=2.2, inner_r=0.95, thickness=0.8, location=(14.0, 0.0, -3.5), mat=m_gold),
    ]
    # Soft little cloud nest under the moon
    for i, (cx, cz, cr) in enumerate(((-9.5, -16.5, 5.2), (-3.0, -18.2, 6.2), (4.2, -16.8, 4.8))):
        mc = create_uv_sphere(f"MoonCld_{i}", radius=cr, segments=9, rings=6, scale=(1.25, 0.85, 0.70), location=(cx, 1.5, cz), mat=m_pal)
        parts.append(map_obj_to_atlas_col(mc, 0))
    _export_lean(parts, "CrescentMoon", "crescent_moon.glb")


def build_sky_star_and_vfx():
    """Ultra-lean Blender 3D star mesh, updraft wind swirl & soft shadow blob!"""
    reset_scene()
    _, _, _, m_star_glow, _ = _world_mats()
    st = create_star_3d("SkyStar", outer_r=0.65, inner_r=0.28, thickness=0.28, mat=m_star_glow)
    _export_lean([st], "SkyStar", "sky_star.glb")

    reset_scene()
    m_wind = make_material("UpdraftWind", "#A8F4FF", roughness=0.2, emission_hex="#68E8FF", emission_strength=0.95)
    parts = []
    for k in range(2):
        pts = []
        for i in range(13):
            t = i / 12.0
            a = t * 3.5 * math.pi + k * math.pi
            r = 1.6 + 1.8 * t
            pts.append((r * math.cos(a), r * math.sin(a), t * 6.5, 0.14 * math.sin(t * math.pi) + 0.03))
        parts.append(create_curve_tube(f"WindRib_{k}", pts, mat=m_wind, ring_segs=5, curve_res=3, flatness=0.35))
    _export_lean(parts, "UpdraftSwirl", "updraft_swirl.glb")

    reset_scene()
    m_sh = make_material("ShadowMat", "#1D326E", roughness=1.0, alpha=0.42)
    disc = create_cylinder("ShadowDisc", radius1=1.22, radius2=1.22, depth=0.04, segments=18, mat=m_sh)
    _export_lean([disc], "ShadowBlob", "shadow_blob.glb")


def render_showcase_and_icon():
    """Render showcase of v5 Blender landmarks + crisp 512x512 studio launcher icon!"""
    reset_scene()
    objs = []
    for fname, loc, sc in (
        ("cloud_castle.glb",     (-7.5,  4.0, 0.0), 0.25),
        ("sky_balloon.glb",      ( 0.0,  3.0, 0.5), 0.45),
        ("crescent_moon.glb",    ( 6.5,  4.0, 3.0), 0.12),
        ("podium_stand.glb",     (-1.0, -2.5, 0.0), 0.72),
        ("star_collectible.glb", ( 4.5, -2.0, 1.5), 1.15),
    ):
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, fname))
        for r in [o for o in bpy.context.selected_objects if o.parent is None]:
            r.location = loc
            r.scale = (sc, sc, sc)
            objs.append(r)
    render_preview(objs, "world_props_preview.png", cam_dir=(0.25, -2.2, 0.72), distance_mult=1.05, res=(840, 560), bg_hex="#6CC0FA")

    # Crisp 512x512 Launcher Icon with v5 High-Detail Fairies!
    reset_scene()
    icon_objs = []
    for fname, loc, rot_deg, sc in (
        ("ring_rainbow.glb",   ( 0.00,  0.48,  0.96), (0, 0, 0),    0.50),
        ("cloud_platform.glb", ( 0.00,  0.00, -0.05), (0, 0, 0),    0.48),
        ("fairy_star.glb",     (-1.02, -0.22,  0.34), (-6, 8, -24), 0.72),
        ("fairy_rainbow.glb",  ( 1.02, -0.22,  0.38), (-6, -8, 24), 0.72),
    ):
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, fname))
        for r in [o for o in bpy.context.selected_objects if o.parent is None]:
            r.location = loc
            r.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            r.scale = (sc, sc, sc)
            icon_objs.append(r)

    cam, lights = setup_studio_render(
        icon_objs, cam_dir=(0.0, 2.55, 0.16), distance_mult=0.94, res=(512, 512), bg_hex="#4EB2F8", lens=48
    )
    lights[1].data.color = (1.0, 0.94, 0.88)
    lights[1].data.energy = 1.55
    icon_out = os.path.join(PROJECT_ROOT, "godot", "icon.png")
    bpy.context.scene.render.filepath = icon_out
    bpy.ops.render.render(write_still=True)
    print(f"[ICON] Rendered {icon_out}")


if __name__ == "__main__":
    build_cloud_platform()
    build_cloud_boost()
    build_cloud_wide()
    build_cloud_puff()
    build_ring_gold()
    build_ring_rainbow()
    build_star_collectible()
    build_finish_arch()
    build_podium_stand()
    build_trophy_gold()
    build_medal_silver()
    build_sky_rainbow()
    build_cloud_castle()
    build_sky_balloon()
    build_crescent_moon()
    build_sky_star_and_vfx()
    render_showcase_and_icon()
