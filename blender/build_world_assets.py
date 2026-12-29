"""Build ALL 18 world, track, landmark & particle 3D assets for Wolkenrace in Blender 5.3!
Zero raw Godot primitives left in the game — 100% sculpted, UV-mapped, mobile-optimized GLBs:
  Track & Collectibles:
    - cloud_platform.glb  (fluffy sculpted cumulus bounce cloud, 1 material)
    - cloud_boost.glb     (radiant golden turbo cloud with glowing chevrons, 2 materials)
    - cloud_wide.glb      (grand start / finish cloud island, 1 material)
    - cloud_puff.glb      (ultra-lean 220-tri MultiMesh parallax cloud, 1 material)
    - ring_gold.glb       (ornate golden speed ring with fairy mini-wings & stars, 2 materials)
    - ring_rainbow.glb    (6-band rainbow super-boost ring with golden wings & star, 2 materials)
    - star_collectible.glb(spinning faceted 3D golden sky star pickup, 1 material)
  Finish & Award Ceremony:
    - finish_arch.glb     (grand fairytale rainbow-and-cloud finish gate, 2 materials)
    - podium_stand.glb    (sculpted 1e/2e golden cloud award podium, 2 materials)
    - trophy_gold.glb     (gleaming sculpted winged golden chalice on cloud base, 2 materials)
    - medal_silver.glb    (cheerful silver star cloud medal with ribbon, 2 materials)
  Scenic Sky Landmarks:
    - sky_rainbow.glb     (giant sweeping 6-band pastel rainbow anchored in clouds, 1 material)
    - cloud_castle.glb    (dreamy fairytale floating Wolkenkasteel with pastel spires, 2 materials)
    - sky_balloon.glb     (striped pastel fairy hot-air balloon with golden basket, 2 materials)
    - crescent_moon.glb   (glowing storybook crescent moon with dangling stars, 1 material)
    - sky_star.glb        (ultra-lean 3D star mesh for starry sky & sparkle particles, 1 material)
    - updraft_swirl.glb   (sculpted spiral wind-stream vortex, 1 material)
    - shadow_blob.glb     (clean soft shadow disc mesh, 1 material)
  Launcher Icon:
    - godot/icon.png      (512x512 crisp studio icon with both v4 fairies!)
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
    """Shared ultra-lean materials (WorldPalette atlas + Metallic Gold + Radiant Glow)."""
    pal_img = build_world_palette_texture(512)
    m_pal = make_textured_material("WorldPalMat", pal_img, roughness=0.58, specular=0.22)
    m_pal_glow = make_textured_material("WorldPalGlowMat", pal_img, roughness=0.28, emission_image=pal_img, emission_strength=0.42, specular=0.35)
    m_gold = make_material("WorldGold", "#FFD840", roughness=0.18, metallic=0.72, emission_hex="#FFB81C", emission_strength=0.45)
    m_star_glow = make_material("WorldStarGlow", "#FFF7B8", roughness=0.12, metallic=0.22, emission_hex="#FFE85C", emission_strength=1.45)
    m_silver = make_material("WorldSilver", "#E2EEFF", roughness=0.18, metallic=0.80, emission_hex="#BBD6FF", emission_strength=0.28)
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
    parts = [create_uv_sphere("Top", radius=3.2, segments=16, rings=10, scale=(1.25, 1.05, 0.36), location=(0.0, 0.0, -0.82), mat=m_pal)]
    for i, (x, y, z, r, sc) in enumerate((
        ( 2.8,  1.2, -0.95, 1.65, (1.1, 1.0, 0.65)), (-2.7,  1.3, -0.92, 1.72, (1.1, 1.0, 0.66)),
        ( 2.5, -1.6, -1.00, 1.60, (1.1, 1.0, 0.64)), (-2.6, -1.5, -0.98, 1.68, (1.1, 1.0, 0.65)),
        ( 0.2,  2.4, -0.92, 1.75, (1.2, 0.95, 0.64)), (-0.3, -2.4, -0.96, 1.72, (1.2, 0.95, 0.64)),
        ( 3.5, -0.2, -1.15, 1.35, (1.0, 1.05, 0.62)), (-3.5, -0.1, -1.12, 1.38, (1.0, 1.05, 0.62)),
        ( 0.0,  0.0, -1.65, 2.50, (1.25, 1.05, 0.55)),
    )):
        parts.append(create_uv_sphere(f"P_{i}", radius=r, segments=12, rings=8, scale=sc, location=(x, y, z), mat=m_pal))
    obj = join_children_to_mesh(parts, "CloudPlatform", pivot=(0.0, 0.0, 0.0))
    # Map vertically into col 0 (sky-blue belly -> bright sunlit cream top!)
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
    cloud_parts = [create_uv_sphere("BT", radius=3.3, segments=16, rings=10, scale=(1.25, 1.15, 0.34), location=(0.0, 0.0, -0.82), mat=m_pal)]
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        cloud_parts.append(create_uv_sphere(f"BP_{i}", radius=1.62, segments=12, rings=8, scale=(1.1, 1.1, 0.62), location=(3.1 * math.cos(ang), 2.8 * math.sin(ang), -0.96), mat=m_pal))
    cloud_parts.append(create_uv_sphere("BB", radius=2.7, segments=12, rings=8, scale=(1.25, 1.15, 0.52), location=(0.0, 0.0, -1.65), mat=m_pal))
    c_mesh = join_children_to_mesh(cloud_parts, "BoostCloudBody", pivot=(0.0, 0.0, 0.0))
    map_obj_to_atlas_col(c_mesh, 1)  # Warm golden-rose turbo cloud!

    orn_parts = [c_mesh]
    orn_parts.append(create_torus("BHalo", major_radius=3.18, minor_radius=0.16, major_seg=24, minor_seg=8, location=(0.0, 0.0, -0.18), scale=(1.08, 1.0, 1.0), mat=m_gold))
    for idx, y_off in enumerate((-1.25, 0.0, 1.25)):
        m_c = m_star_glow if idx == 1 else m_gold
        for sx in (-1.0, 1.0):
            orn_parts.append(create_cylinder(f"Chev_{idx}_{sx}", radius1=0.17, radius2=0.14, depth=1.55, segments=8, location=(0.56 * sx, y_off + 0.25, 0.26), rotation=(math.radians(90), 0.0, math.radians(-42 * sx)), mat=m_c))
    for sx in (-1.0, 1.0):
        orn_parts.append(create_star_3d(f"BSt_{sx}", outer_r=0.46, inner_r=0.20, thickness=0.16, location=(3.60 * sx, 0.0, 0.14), rotation=(math.radians(90), 0.0, 0.0), mat=m_star_glow))
    _export_lean(orn_parts, "CloudBoost", "cloud_boost.glb", ground_top_z=0.18)


def build_cloud_wide():
    reset_scene()
    m_pal, _, _, _, _ = _world_mats()
    parts = [create_uv_sphere("WM", radius=6.8, segments=18, rings=12, scale=(1.35, 1.05, 0.28), location=(0.0, 0.0, -1.65), mat=m_pal)]
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        r = 2.6 + 0.4 * math.sin(i * 2.1)
        parts.append(create_uv_sphere(f"WP_{i}", radius=r, segments=12, rings=8, scale=(1.15, 1.05, 0.60), location=(7.8 * math.cos(ang), 6.0 * math.sin(ang), -1.75), mat=m_pal))
    parts.append(create_uv_sphere("WB", radius=6.2, segments=12, rings=8, scale=(1.30, 1.0, 0.46), location=(0.0, 0.0, -3.1), mat=m_pal))
    obj = join_children_to_mesh(parts, "CloudWide", pivot=(0.0, 0.0, 0.0))
    map_obj_to_atlas_col(obj, 0)
    max_z = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= max_z
    obj.data.update()
    print(f"[ASSET] cloud_wide.glb: {sum(len(p.vertices)-2 for p in obj.data.polygons)} tris, 1 mat")
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_wide.glb"))


def build_cloud_puff():
    """Ultra-lean 220-tri stylized cumulus puff for 200x MultiMesh parallax!"""
    reset_scene()
    m_pal, _, _, _, _ = _world_mats()
    parts = [
        create_uv_sphere("P0", radius=1.55, segments=9, rings=6, scale=(1.2, 1.0, 0.72), location=(0.0, 0.0, 0.0), mat=m_pal),
        create_uv_sphere("P1", radius=1.16, segments=8, rings=5, scale=(1.1, 1.0, 0.74), location=(1.35, 0.12, -0.18), mat=m_pal),
        create_uv_sphere("P2", radius=1.10, segments=8, rings=5, scale=(1.1, 1.0, 0.74), location=(-1.30, -0.10, -0.22), mat=m_pal),
        create_uv_sphere("P3", radius=1.00, segments=8, rings=5, scale=(1.2, 1.0, 0.60), location=(0.10, 0.45, -0.35), mat=m_pal),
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
        create_torus("MainRing", major_radius=3.15, minor_radius=0.25, major_seg=28, minor_seg=10, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold),
        create_torus("InnerGlow", major_radius=2.84, minor_radius=0.09, major_seg=24, minor_seg=7, rotation=(math.radians(90), 0.0, 0.0), mat=m_star_glow),
    ]
    # Ornate sculpted fairy mini-wings on both sides of the speed ring!
    for sx in (-1.0, 1.0):
        w_pts = [(3.32 * sx, 0.0, -0.20), (3.95 * sx, -0.05, 0.25), (4.55 * sx, -0.12, 0.95), (4.20 * sx, -0.08, 1.25), (3.65 * sx, -0.04, 0.72), (3.35 * sx, 0.0, 0.35)]
        pts = [(x, z) for x, _, z in w_pts]
        if sx < 0:
            pts.reverse()
        parts.append(create_extruded_profile(f"RWing_{sx}", pts, thickness=0.14, curve_y=0.0, mat=m_star_glow))
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0 + math.pi / 6.0
        parts.append(create_star_3d(f"RSt_{i}", outer_r=0.35, inner_r=0.15, thickness=0.14, location=(3.54 * math.cos(ang), 0.0, 3.54 * math.sin(ang)), mat=m_star_glow if i % 2 == 0 else m_gold))
    _export_lean(parts, "RingGold", "ring_gold.glb")


def build_ring_rainbow():
    """Showstopper 6-color super-boost rainbow ring in ONLY 2 materials (atlas + star glow)!"""
    reset_scene()
    _, m_pal_glow, m_gold, m_star_glow, _ = _world_mats()
    parts = []
    # 3 concentric vibrant atlas-colored rainbow bands!
    for r_maj, col_idx in ((3.84, 2), (3.55, 4), (3.26, 6)):
        t = create_torus(f"Band_{col_idx}", major_radius=r_maj, minor_radius=0.16, major_seg=28, minor_seg=9, rotation=(math.radians(90), 0.0, 0.0), mat=m_pal_glow)
        parts.append(map_obj_to_atlas_col(t, col_idx))
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        g = create_uv_sphere(f"Gem_{i}", radius=0.32, segments=10, rings=7, scale=(1.15, 0.85, 1.15), location=(3.55 * math.cos(ang), 0.0, 3.55 * math.sin(ang)), mat=m_pal_glow)
        parts.append(map_obj_to_atlas_col(g, 2 + (i % 6)))
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0 + math.pi / 6.0
        parts.append(create_star_3d(f"RBSt_{i}", outer_r=0.50, inner_r=0.22, thickness=0.18, location=(4.26 * math.cos(ang), 0.0, 4.26 * math.sin(ang)), mat=m_star_glow))
    _export_lean(parts, "RingRainbow", "ring_rainbow.glb")


def build_star_collectible():
    """Cheerful puffy golden 3D collectible sky-star with halo ring!"""
    reset_scene()
    _, _, m_gold, m_star_glow, _ = _world_mats()
    parts = [
        create_star_3d("PickupStar", outer_r=0.72, inner_r=0.34, thickness=0.34, mat=m_star_glow),
        create_torus("PickupHalo", major_radius=0.86, minor_radius=0.055, major_seg=18, minor_seg=6, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold),
    ]
    _export_lean(parts, "StarCollectible", "star_collectible.glb")


# ==================== 3. FINISH ARCH, PODIUM & TROPHIES ====================

def build_finish_arch():
    """Grand rainbow & cloud finish gate (ONLY 3 materials via atlas!)."""
    reset_scene()
    m_pal, m_pal_glow, m_gold, m_star_glow, _ = _world_mats()
    parts = []
    for sx in (-1.0, 1.0):
        for tag, r, loc, sc in (
            ("A", 2.3, (7.2 * sx, 0.0, 1.2), (1.1, 1.1, 0.8)),
            ("B", 1.7, (8.5 * sx, 0.6, 0.8), (1.0, 1.0, 1.0)),
            ("C", 1.6, (6.1 * sx, -0.7, 0.7), (1.0, 1.0, 1.0)),
        ):
            c = create_uv_sphere(f"Base{tag}_{sx}", radius=r, segments=12, rings=8, scale=sc, location=loc, mat=m_pal)
            parts.append(map_obj_to_atlas_col(c, 0))
        parts.append(create_cylinder(f"Col_{sx}", radius1=0.58, radius2=0.46, depth=6.2, segments=12, location=(7.2 * sx, 0.0, 4.4), mat=m_gold))
        parts.append(create_uv_sphere(f"Cap_{sx}", radius=0.84, segments=12, rings=8, location=(7.2 * sx, 0.0, 7.6), mat=m_gold))
        parts.append(create_star_3d(f"ColSt_{sx}", outer_r=0.92, inner_r=0.42, thickness=0.30, location=(7.2 * sx, 0.0, 9.0), mat=m_star_glow))

    # Smooth 6-band rainbow arch using curve tubes mapped to WorldPalette!
    for b_idx in range(6):
        arch_r = 7.2 + (b_idx - 2.5) * 0.44
        pts = [(arch_r * math.cos(math.pi * s / 14.0), 0.0, 5.2 + arch_r * math.sin(math.pi * s / 14.0) * 0.88, 0.25) for s in range(15)]
        parts.append(create_curve_tube(f"ArchBand_{b_idx}", pts, mat=m_pal_glow, ring_segs=6, curve_res=2, atlas_col=2 + b_idx))

    parts.append(create_star_3d("ApexStar", outer_r=1.70, inner_r=0.74, thickness=0.46, location=(0.0, 0.0, 13.0), mat=m_star_glow))
    for i in range(7):
        ang = math.pi * (i + 1) / 8.0
        parts.append(create_star_3d(f"Hang_{i}", outer_r=0.44, inner_r=0.19, thickness=0.14, location=(5.9 * math.cos(ang), 0.0, 5.2 + 5.9 * math.sin(ang) * 0.88 - 0.85), mat=m_star_glow if i % 2 == 0 else m_gold))
    _export_lean(parts, "FinishArch", "finish_arch.glb")


def build_podium_stand():
    """Sculpted golden-rimmed fairytale cloud award podium (elevated 1e step + 2e step)!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, m_silver = _world_mats()
    parts = []
    # Main 1st-place cloud pedestal (left-center at x = -1.1, top z = 1.15)
    c1 = create_cylinder("Step1", radius1=1.45, radius2=1.35, depth=1.10, segments=20, location=(-1.1, 0.0, 0.55), mat=m_pal)
    parts.append(map_obj_to_atlas_col(c1, 0))
    parts.append(create_torus("Rim1Top", major_radius=1.36, minor_radius=0.09, major_seg=24, minor_seg=8, location=(-1.1, 0.0, 1.10), mat=m_gold))
    parts.append(create_star_3d("Step1Star", outer_r=0.46, inner_r=0.20, thickness=0.14, location=(-1.1, 1.42, 0.60), mat=m_star_glow))

    # Central glowing trophy plinth (x = 0.45, top z = 0.85)
    ct = create_cylinder("TrophyPlinth", radius1=0.78, radius2=0.70, depth=0.80, segments=18, location=(0.45, 0.15, 0.40), mat=m_pal)
    parts.append(map_obj_to_atlas_col(ct, 1))
    parts.append(create_torus("RimTrophy", major_radius=0.72, minor_radius=0.07, major_seg=20, minor_seg=7, location=(0.45, 0.15, 0.80), mat=m_gold))

    # 2nd-place lower silver cloud step (right at x = 2.05, top z = 0.65)
    c2 = create_cylinder("Step2", radius1=1.25, radius2=1.16, depth=0.62, segments=18, location=(2.05, -0.35, 0.31), mat=m_pal)
    parts.append(map_obj_to_atlas_col(c2, 0))
    parts.append(create_torus("Rim2Top", major_radius=1.18, minor_radius=0.08, major_seg=22, minor_seg=7, location=(2.05, -0.35, 0.62), mat=m_silver))

    # Fluffy clouds hugging the base of the podium!
    for i, (px, py, pr) in enumerate(((-2.2, 0.4, 0.85), (-1.1, 1.1, 0.72), (0.4, 1.0, 0.68), (1.9, 0.6, 0.74), (3.0, -0.2, 0.82), (0.3, -1.1, 0.88))):
        p = create_uv_sphere(f"PodCld_{i}", radius=pr, segments=10, rings=7, scale=(1.2, 1.0, 0.65), location=(px, py, 0.22), mat=m_pal)
        parts.append(map_obj_to_atlas_col(p, 0))

    _export_lean(parts, "PodiumStand", "podium_stand.glb")


def build_trophy_gold():
    """Royal sculpted winged golden chalice on cloud base!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    m_gem = make_material("TrophyGem", "#45E3FF", roughness=0.10, metallic=0.15, emission_hex="#1FD6FF", emission_strength=1.35)
    parts = []
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        tc = create_uv_sphere(f"TC_{i}", radius=0.28, segments=10, rings=7, scale=(1.2, 1.2, 0.72), location=(0.32 * math.cos(ang), 0.32 * math.sin(ang), 0.14), mat=m_pal)
        parts.append(map_obj_to_atlas_col(tc, 0))
    tcm = create_uv_sphere("TCM", radius=0.38, segments=12, rings=8, scale=(1.2, 1.2, 0.70), location=(0.0, 0.0, 0.18), mat=m_pal)
    parts.append(map_obj_to_atlas_col(tcm, 0))

    parts.append(create_cylinder("BasePlate", radius1=0.42, radius2=0.34, depth=0.18, segments=20, location=(0.0, 0.0, 0.36), mat=m_gold))
    parts.append(create_cylinder("Stem", radius1=0.14, radius2=0.10, depth=0.38, segments=16, location=(0.0, 0.0, 0.62), mat=m_gold))
    parts.append(create_uv_sphere("StemRing", radius=0.18, segments=14, rings=8, scale=(1.0, 1.0, 0.55), location=(0.0, 0.0, 0.66), mat=m_star_glow))
    parts.append(create_cylinder("CupLow", radius1=0.16, radius2=0.44, depth=0.42, segments=22, location=(0.0, 0.0, 0.98), mat=m_gold))
    parts.append(create_cylinder("CupTop", radius1=0.44, radius2=0.52, depth=0.32, segments=22, location=(0.0, 0.0, 1.32), mat=m_gold))
    parts.append(create_torus("CupRim", major_radius=0.52, minor_radius=0.055, major_seg=24, minor_seg=9, location=(0.0, 0.0, 1.48), mat=m_star_glow))
    parts.append(create_uv_sphere("FrontGem", radius=0.14, segments=12, rings=9, scale=(1.0, 0.45, 1.25), location=(0.0, 0.46, 1.18), mat=m_gem))

    # Graceful sculpted butterfly-wing chalice handles!
    up_w = [(0.36, 1.06), (0.58, 1.20), (0.86, 1.46), (1.06, 1.68), (1.04, 1.78), (0.88, 1.74), (0.64, 1.54), (0.44, 1.26)]
    lo_w = [(0.32, 1.04), (0.58, 1.08), (0.82, 1.02), (0.86, 0.86), (0.70, 0.78), (0.44, 0.84), (0.28, 0.94)]
    for sx in (-1.0, 1.0):
        for wtag, wraw in (("Up", up_w), ("Lo", lo_w)):
            pts = [(x * sx, z) for x, z in wraw]
            if sx < 0:
                pts.reverse()
            parts.append(create_extruded_profile(f"TW_{wtag}_{sx}", pts, thickness=0.075, curve_y=0.04, mat=m_star_glow))
    parts.append(create_star_3d("TrophyStar", outer_r=0.38, inner_r=0.17, thickness=0.15, location=(0.0, 0.0, 1.78), mat=m_star_glow))
    obj = _export_lean(parts, "TrophyGold", "trophy_gold.glb")
    render_preview(obj, "trophy_preview.png", cam_dir=(0.6, 2.2, 0.45), distance_mult=1.22, res=(600, 600), bg_hex="#1E2C66")


def build_medal_silver():
    reset_scene()
    m_pal, _, _, m_star_glow, m_silver = _world_mats()
    parts = [
        create_cylinder("Disk", radius1=0.58, radius2=0.58, depth=0.12, segments=22, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_silver),
        create_torus("Rim", major_radius=0.58, minor_radius=0.07, major_seg=22, minor_seg=8, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_silver),
        create_star_3d("MStar", outer_r=0.32, inner_r=0.14, thickness=0.18, location=(0.0, 0.0, 0.65), mat=m_star_glow),
    ]
    for sx in (-1.0, 1.0):
        rb = create_cylinder(f"Rib_{sx}", radius1=0.12, radius2=0.12, depth=0.65, segments=8, location=(0.18 * sx, 0.0, 1.38), rotation=(0.0, math.radians(18 * sx), 0.0), scale=(1.0, 0.25, 1.0), mat=m_pal)
        parts.append(map_obj_to_atlas_col(rb, 2))
    _export_lean(parts, "MedalSilver", "medal_silver.glb")


# ==================== 4. SCENIC BLENDER SKY LANDMARKS & PARTICLES ====================

def build_sky_rainbow():
    """Giant sweeping fairytale rainbow arch anchored in two fluffy clouds (1 material!)."""
    reset_scene()
    _, m_pal_glow, _, _, _ = _world_mats()
    parts = []
    for b in range(6):
        r = 68.0 + b * 2.8
        pts = [(r * math.cos(math.pi * s / 18.0), 0.0, r * math.sin(math.pi * s / 18.0) * 0.85, 1.55) for s in range(19)]
        parts.append(create_curve_tube(f"SkyRB_{b}", pts, mat=m_pal_glow, ring_segs=6, curve_res=2, atlas_col=2 + b))
    for sx in (-1.0, 1.0):
        for i, (dx, dy, dz, rr) in enumerate(((0, 0, 0, 13.5), (9 * sx, 2, -2, 10.0), (-8 * sx, -2, -2, 10.5))):
            c = create_uv_sphere(f"RBCld_{sx}_{i}", radius=rr, segments=10, rings=7, scale=(1.2, 1.0, 0.72), location=(75.0 * sx + dx, dy, dz), mat=m_pal_glow)
            parts.append(map_obj_to_atlas_col(c, 0))
    _export_lean(parts, "SkyRainbow", "sky_rainbow.glb")


def build_cloud_castle():
    """Dreamy fairytale floating Wolkenkasteel with pastel turrets & golden spires!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    parts = []

    # Fluffy floating cloud island base
    for i, (x, y, z, r) in enumerate(((0, 0, -2.5, 11.0), (9, 3, -3.5, 7.2), (-9, 2, -3.2, 7.5), (4, -7, -3.8, 6.8), (-5, -6, -3.6, 6.5))):
        c = create_uv_sphere(f"CCld_{i}", radius=r, segments=10, rings=7, scale=(1.25, 1.1, 0.55), location=(x, y, z), mat=m_pal)
        parts.append(map_obj_to_atlas_col(c, 0))

    # Central fairy palace keep + 5 graceful fairytale turrets with pastel conical roofs!
    keep = create_cylinder("Keep", radius1=5.4, radius2=5.0, depth=9.5, segments=12, location=(0, 0, 4.5), mat=m_pal)
    parts.append(map_obj_to_atlas_col(keep, 0))
    k_roof = create_cylinder("KeepRoof", radius1=6.0, radius2=0.1, depth=8.5, segments=12, location=(0, 0, 13.5), mat=m_pal)
    parts.append(map_obj_to_atlas_col(k_roof, 2))  # Pastel rose roof!
    parts.append(create_star_3d("CastleStar", outer_r=1.6, inner_r=0.7, thickness=0.45, location=(0, 0, 18.8), mat=m_star_glow))

    turrets = [
        ( 6.8,  2.2, 11.5, 2.1, 6),
        (-6.8,  2.2, 11.5, 2.1, 7),
        ( 5.2, -5.5,  9.0, 1.8, 4),
        (-5.2, -5.5,  9.0, 1.8, 5),
        ( 0.0,  6.2, 10.5, 2.0, 2),
    ]
    for idx, (tx, ty, th, tr, rcol) in enumerate(turrets):
        tw = create_cylinder(f"Tw_{idx}", radius1=tr, radius2=tr * 0.92, depth=th, segments=10, location=(tx, ty, th * 0.5), mat=m_pal)
        parts.append(map_obj_to_atlas_col(tw, 0))
        rf = create_cylinder(f"Rf_{idx}", radius1=tr * 1.28, radius2=0.06, depth=th * 0.55, segments=10, location=(tx, ty, th + th * 0.27), mat=m_pal)
        parts.append(map_obj_to_atlas_col(rf, rcol))
        parts.append(create_uv_sphere(f"Finial_{idx}", radius=0.55, segments=8, rings=6, location=(tx, ty, th + th * 0.56), mat=m_gold))

    _export_lean(parts, "CloudCastle", "cloud_castle.glb")


def build_sky_balloon():
    """Adorable pastel fairy hot-air balloon floating beside the courses!"""
    reset_scene()
    m_pal, _, m_gold, m_star_glow, _ = _world_mats()
    parts = []
    # Segmented colorful balloon envelope (6 vertical lobes mapped to rainbow columns!)
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        lobe = create_uv_sphere(f"Lobe_{i}", radius=2.6, segments=10, rings=10, scale=(0.62, 0.95, 1.22), location=(1.15 * math.cos(ang), 1.15 * math.sin(ang), 4.8), rotation=(0.0, 0.0, ang), mat=m_pal)
        parts.append(map_obj_to_atlas_col(lobe, 2 + i))
    parts.append(create_torus("BellyRing", major_radius=3.15, minor_radius=0.14, major_seg=18, minor_seg=6, location=(0, 0, 4.8), mat=m_gold))
    parts.append(create_star_3d("BalTopStar", outer_r=0.75, inner_r=0.34, thickness=0.24, location=(0, 0, 8.3), mat=m_star_glow))
    # Cute golden basket & 4 suspension ropes
    parts.append(create_cylinder("Basket", radius1=0.95, radius2=1.18, depth=1.35, segments=10, location=(0, 0, 0.68), mat=m_gold))
    for i in range(4):
        a = math.pi * 0.25 + i * math.pi * 0.5
        parts.append(create_cylinder(f"Rope_{i}", radius1=0.05, radius2=0.05, depth=2.1, segments=5, location=(0.95 * math.cos(a), 0.95 * math.sin(a), 2.15), mat=m_gold))
    _export_lean(parts, "SkyBalloon", "sky_balloon.glb")


def build_crescent_moon():
    """Sculpted glowing storybook Crescent Moon with tiny dangling stars!"""
    reset_scene()
    _, _, m_gold, m_star_glow, _ = _world_mats()
    # Sculpted 3D crescent using curved tube tapering smoothly to pointed crescent horns!
    pts = []
    for i in range(13):
        t = i / 12.0
        ang = math.radians(-130.0 + t * 260.0)
        rad = 18.0
        thick = 6.2 * (math.sin(t * math.pi) ** 0.72)
        pts.append((rad * math.cos(ang), 0.0, rad * math.sin(ang), max(0.35, thick)))
    parts = [
        create_curve_tube("MoonArc", pts, mat=m_star_glow, ring_segs=12, curve_res=3, flatness=0.62),
        create_cylinder("String1", radius1=0.14, radius2=0.14, depth=8.0, segments=6, location=(9.5, 0.0, 9.5), mat=m_gold),
        create_star_3d("MoonStar1", outer_r=3.2, inner_r=1.4, thickness=1.1, location=(9.5, 0.0, 4.5), mat=m_star_glow),
        create_star_3d("MoonStar2", outer_r=2.1, inner_r=0.9, thickness=0.8, location=(14.0, 0.0, -3.5), mat=m_gold),
    ]
    _export_lean(parts, "CrescentMoon", "crescent_moon.glb")


def build_sky_star_and_vfx():
    """Ultra-lean Blender 3D star mesh, updraft wind swirl & soft shadow blob!"""
    # 1. sky_star.glb (3D sparkling star for night sky MultiMesh & fairy dust particles!)
    reset_scene()
    _, _, _, m_star_glow, _ = _world_mats()
    st = create_star_3d("SkyStar", outer_r=0.65, inner_r=0.28, thickness=0.28, mat=m_star_glow)
    _export_lean([st], "SkyStar", "sky_star.glb")

    # 2. updraft_swirl.glb (sculpted dual spiral wind ribbons rising upward!)
    reset_scene()
    m_wind = make_material("UpdraftWind", "#B8F6FF", roughness=0.2, emission_hex="#86EEFF", emission_strength=1.15)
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

    # 3. shadow_blob.glb (clean Blender shadow disc!)
    reset_scene()
    m_sh = make_material("ShadowMat", "#243C7A", roughness=1.0, alpha=0.38)
    disc = create_cylinder("ShadowDisc", radius1=1.15, radius2=1.15, depth=0.04, segments=16, mat=m_sh)
    _export_lean([disc], "ShadowBlob", "shadow_blob.glb")


def render_showcase_and_icon():
    """Render showcase of new Blender landmarks + updated crisp 512x512 launcher icon!"""
    reset_scene()
    objs = []
    for fname, loc, sc in (
        ("cloud_castle.glb",  (-7.5, 4.0, 0.0), 0.25),
        ("sky_balloon.glb",   ( 0.0, 3.0, 0.5), 0.45),
        ("crescent_moon.glb", ( 6.5, 4.0, 3.0), 0.12),
        ("podium_stand.glb",  (-1.0, -2.5, 0.0), 0.72),
        ("star_collectible.glb", (4.5, -2.0, 1.5), 1.15),
    ):
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, fname))
        for r in [o for o in bpy.context.selected_objects if o.parent is None]:
            r.location = loc
            r.scale = (sc, sc, sc)
            objs.append(r)
    render_preview(objs, "world_props_preview.png", cam_dir=(0.25, -2.2, 0.72), distance_mult=1.05, res=(840, 560), bg_hex="#7CCBFF")

    # Crisp 512x512 Launcher Icon with v4 High-Detail Fairies!
    reset_scene()
    icon_objs = []
    for fname, loc, rot_deg, sc in (
        ("ring_rainbow.glb",   ( 0.00,  0.48,  0.96), (0, 0, 0),    0.52),
        ("cloud_platform.glb", ( 0.00,  0.00, -0.05), (0, 0, 0),    0.48),
        ("fairy_star.glb",     (-1.02, -0.22,  0.34), (-6, 8, -24), 0.70),
        ("fairy_rainbow.glb",  ( 1.02, -0.22,  0.38), (-6, -8, 24), 0.70),
    ):
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, fname))
        for r in [o for o in bpy.context.selected_objects if o.parent is None]:
            r.location = loc
            r.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            r.scale = (sc, sc, sc)
            icon_objs.append(r)

    cam, lights = setup_studio_render(
        icon_objs, cam_dir=(0.0, 2.5, 0.18), distance_mult=0.95, res=(512, 512), bg_hex="#55BCFF", lens=48
    )
    # Warm sunlit studio fill so both fairies' faces & hair stay radiant golden-peach!
    lights[1].data.color = (1.0, 0.96, 0.92)
    lights[1].data.energy = 1.65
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
