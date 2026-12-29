"""Build all 3D world & reward assets for Wolkenrace in Blender 5.3:
- cloud_platform.glb  (fluffy bouncy race cloud with soft shaded belly)
- cloud_boost.glb     (radiant golden-trimmed turbo bounce cloud with chevrons)
- cloud_wide.glb      (grand start / finish cloud island)
- cloud_puff.glb      (lightweight decorative parallax cloud)
- ring_gold.glb       (ornate golden speed ring with star accents)
- ring_rainbow.glb    (6-color super-boost rainbow ring with pearl stars)
- finish_arch.glb     (magical rainbow & gold cloud finish gate with pennants)
- trophy_gold.glb     (glittering winged golden trophy on cloud pedestal with star)
- medal_silver.glb    (cheerful silver cloud medal for 2nd place)
- godot/icon.png      (512x512 crisp launcher icon for Samsung tablets!)
"""
import math
import os
import random
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (
    BLENDER_DIR,
    MODELS_DIR,
    PROJECT_ROOT,
    reset_scene,
    make_material,
    create_empty,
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


def _cloud_materials():
    m_top = make_material("CloudTop", "#FFFDF9", roughness=0.65)
    m_mid = make_material("CloudMid", "#F1F7FF", roughness=0.68)
    m_belly = make_material("CloudBelly", "#CBE2FF", roughness=0.72)
    return m_top, m_mid, m_belly


def build_cloud_platform():
    """Fluffy bouncy cloud platform (~8.5m wide, ~7.5m deep, top surface neatly at z = 0)."""
    reset_scene()
    m_top, m_mid, m_belly = _cloud_materials()
    parts = []

    # Broad cushioned flat-ish top dome so fairies bounce cleanly at z ~ 0
    parts.append(create_uv_sphere("TopMain", radius=3.2, segments=22, rings=14, scale=(1.25, 1.05, 0.36), location=(0.0, 0.0, -0.82), mat=m_top))

    # Ring of 8 plump fluffy cloud puffs around the perimeter
    puff_specs = [
        ( 2.8,  1.2, -0.95, 1.65, (1.1, 1.0, 0.65)),
        (-2.7,  1.3, -0.92, 1.72, (1.1, 1.0, 0.66)),
        ( 2.5, -1.6, -1.00, 1.60, (1.1, 1.0, 0.64)),
        (-2.6, -1.5, -0.98, 1.68, (1.1, 1.0, 0.65)),
        ( 0.2,  2.4, -0.92, 1.75, (1.2, 0.95, 0.64)),
        (-0.3, -2.4, -0.96, 1.72, (1.2, 0.95, 0.64)),
        ( 3.5, -0.2, -1.15, 1.35, (1.0, 1.05, 0.62)),
        (-3.5, -0.1, -1.12, 1.38, (1.0, 1.05, 0.62)),
    ]
    for i, (x, y, z, r, sc) in enumerate(puff_specs):
        parts.append(create_uv_sphere(f"Puff_{i}", radius=r, segments=16, rings=10, scale=sc, location=(x, y, z), mat=m_top if i % 2 == 0 else m_mid))

    # Soft blue-tinted underside puffs (gives gorgeous sunny cartoon cloud shading!)
    belly_specs = [
        ( 0.0,  0.0, -1.65, 2.5, (1.25, 1.05, 0.55)),
        ( 1.9,  0.7, -1.75, 1.45, (1.05, 1.0, 0.60)),
        (-1.8, -0.6, -1.72, 1.50, (1.05, 1.0, 0.60)),
        ( 0.4, -1.5, -1.78, 1.35, (1.1, 1.0, 0.58)),
    ]
    for i, (x, y, z, r, sc) in enumerate(belly_specs):
        parts.append(create_uv_sphere(f"Belly_{i}", radius=r, segments=14, rings=10, scale=sc, location=(x, y, z), mat=m_belly))

    obj = join_children_to_mesh(parts, "CloudPlatform", pivot=(0.0, 0.0, 0.0))
    # Ensure top is neatly at z = 0.0
    max_z = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= max_z
    obj.data.update()
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_platform.glb"))
    return obj


def build_cloud_boost():
    """Golden-pink radiant Turbo Bounce Cloud with glowing forward chevron arrows on top!"""
    reset_scene()
    m_top = make_material("BoostCloudTop", "#FFF7E0", roughness=0.52, emission_hex="#FFE8A3", emission_strength=0.18)
    m_belly = make_material("BoostCloudBelly", "#FFC4DC", roughness=0.60)
    m_gold = make_material("BoostGold", "#FFD633", roughness=0.18, metallic=0.55, emission_hex="#FFC400", emission_strength=0.95)
    m_cyan = make_material("BoostCyan", "#5CF2FF", roughness=0.15, emission_hex="#26E7FF", emission_strength=1.15)
    parts = []

    parts.append(create_uv_sphere("BTopMain", radius=3.3, segments=22, rings=14, scale=(1.25, 1.15, 0.34), location=(0.0, 0.0, -0.82), mat=m_top))
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        parts.append(create_uv_sphere(
            f"BPuff_{i}", radius=1.62, segments=16, rings=10,
            scale=(1.1, 1.1, 0.62),
            location=(3.1 * math.cos(ang), 2.8 * math.sin(ang), -0.96),
            mat=m_top if i % 2 == 0 else m_belly,
        ))
    parts.append(create_uv_sphere("BBelly", radius=2.7, segments=14, rings=10, scale=(1.25, 1.15, 0.52), location=(0.0, 0.0, -1.65), mat=m_belly))

    # Glowing turbo halo ring hugging the cloud top edge
    parts.append(create_torus("BoostHalo", major_radius=3.15, minor_radius=0.16, major_seg=32, minor_seg=10, location=(0.0, 0.0, -0.20), scale=(1.08, 1.0, 1.0), mat=m_gold))

    # Three bright glowing forward (+Y -> Godot -Z) chevron arrows on top!
    for idx, y_off in enumerate((-1.3, 0.0, 1.3)):
        mat_chev = m_cyan if idx == 1 else m_gold
        for sx in (-1.0, 1.0):
            parts.append(create_cylinder(
                f"Chev_{idx}_{sx}", radius1=0.16, radius2=0.14, depth=1.55, segments=10,
                location=(0.56 * sx, y_off + 0.25, 0.26),
                rotation=(math.radians(90), 0.0, math.radians(-42 * sx)),
                mat=mat_chev,
            ))

    # Corner stars
    for sx in (-1.0, 1.0):
        parts.append(create_star_3d(
            f"BStar_{sx}", outer_r=0.45, inner_r=0.20, thickness=0.16,
            location=(3.55 * sx, 0.0, 0.12),
            rotation=(math.radians(90), 0.0, 0.0),
            mat=m_gold,
        ))

    obj = join_children_to_mesh(parts, "CloudBoost", pivot=(0.0, 0.0, 0.0))
    max_z = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= (max_z - 0.18)
    obj.data.update()
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_boost.glb"))
    return obj


def build_cloud_wide():
    """Grand wide start/finish cloud island (~18m wide, ~14m deep)."""
    reset_scene()
    m_top, m_mid, m_belly = _cloud_materials()
    parts = []
    parts.append(create_uv_sphere("WMain", radius=6.8, segments=26, rings=16, scale=(1.35, 1.05, 0.28), location=(0.0, 0.0, -1.65), mat=m_top))
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        r = 2.5 + 0.45 * math.sin(i * 2.1)
        parts.append(create_uv_sphere(
            f"WPuff_{i}", radius=r, segments=16, rings=10,
            scale=(1.15, 1.05, 0.60),
            location=(7.8 * math.cos(ang), 6.0 * math.sin(ang), -1.75),
            mat=m_top if i % 2 == 0 else m_mid,
        ))
    parts.append(create_uv_sphere("WBelly", radius=6.2, segments=16, rings=10, scale=(1.30, 1.0, 0.46), location=(0.0, 0.0, -3.1), mat=m_belly))
    obj = join_children_to_mesh(parts, "CloudWide", pivot=(0.0, 0.0, 0.0))
    max_z = max(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= max_z
    obj.data.update()
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_wide.glb"))
    return obj


def build_cloud_puff():
    """Ultra-lightweight stylized fluffy decorative cloud for MultiMeshInstancing (parallax speed!)."""
    reset_scene()
    m_top, m_mid, m_belly = _cloud_materials()
    parts = [
        create_uv_sphere("P0", radius=1.55, segments=12, rings=8, scale=(1.2, 1.0, 0.72), location=(0.0, 0.0, 0.0), mat=m_top),
        create_uv_sphere("P1", radius=1.18, segments=10, rings=7, scale=(1.1, 1.0, 0.76), location=(1.35, 0.15, -0.18), mat=m_mid),
        create_uv_sphere("P2", radius=1.12, segments=10, rings=7, scale=(1.1, 1.0, 0.76), location=(-1.30, -0.10, -0.22), mat=m_mid),
        create_uv_sphere("P3", radius=0.95, segments=10, rings=7, scale=(1.15, 1.0, 0.65), location=(0.25, 0.75, -0.30), mat=m_belly),
        create_uv_sphere("P4", radius=1.05, segments=10, rings=7, scale=(1.2, 1.0, 0.58), location=(-0.15, -0.55, -0.42), mat=m_belly),
    ]
    obj = join_children_to_mesh(parts, "CloudPuff", pivot=(0.0, 0.0, 0.0))
    export_glb(obj, os.path.join(MODELS_DIR, "cloud_puff.glb"))
    return obj


def build_ring_gold():
    """Ornate radiant golden speed ring (radius ~3.1m, hole faces along Y -> Godot Z)."""
    reset_scene()
    m_gold = make_material("RingGold", "#FFD840", roughness=0.16, metallic=0.68, emission_hex="#FFB81C", emission_strength=0.72)
    m_hi = make_material("RingGoldHi", "#FFF6B8", roughness=0.12, metallic=0.25, emission_hex="#FFE866", emission_strength=1.35)
    parts = []

    # Main vertical ring facing +Y/-Y (rotated 90 deg around X)
    parts.append(create_torus("MainRing", major_radius=3.15, minor_radius=0.26, major_seg=36, minor_seg=14, rotation=(math.radians(90), 0.0, 0.0), mat=m_gold))
    # Inner glowing highlight bead ring
    parts.append(create_torus("InnerGlow", major_radius=2.84, minor_radius=0.09, major_seg=32, minor_seg=10, rotation=(math.radians(90), 0.0, 0.0), mat=m_hi))

    # 8 sparkling 3D stars perched around the outer rim!
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0
        r = 3.55 if (i % 2 == 0) else 3.45
        sr = 0.34 if (i % 2 == 0) else 0.22
        parts.append(create_star_3d(
            f"RStar_{i}", outer_r=sr, inner_r=sr * 0.44, thickness=0.14,
            location=(r * math.cos(ang), 0.0, r * math.sin(ang)),
            rotation=(0.0, 0.0, 0.0),
            mat=m_hi if (i % 2 == 0) else m_gold,
        ))

    obj = join_children_to_mesh(parts, "RingGold", pivot=(0.0, 0.0, 0.0))
    export_glb(obj, os.path.join(MODELS_DIR, "ring_gold.glb"))
    return obj


def build_ring_rainbow():
    """Large 6-color super-boost rainbow ring (radius ~3.6m) with sparkling stars!"""
    reset_scene()
    colors = [
        ("RR_Red",    "#FF4268", "#FF2954"),
        ("RR_Orange", "#FF9126", "#FF7B00"),
        ("RR_Yellow", "#FFE135", "#FFD000"),
        ("RR_Green",  "#34E584", "#1AD970"),
        ("RR_Blue",   "#2AC4FF", "#0EB5FF"),
        ("RR_Violet", "#AA55FF", "#9436FF"),
    ]
    mats = [make_material(nm, c, roughness=0.18, metallic=0.15, emission_hex=em, emission_strength=0.95) for nm, c, em in colors]
    m_star = make_material("RR_Star", "#FFF7C2", roughness=0.12, metallic=0.35, emission_hex="#FFE866", emission_strength=1.55)
    parts = []

    # 3 concentric vibrant torus rings + 12 colored gem capsules around the circumference!
    parts.append(create_torus("OuterBand", major_radius=3.85, minor_radius=0.17, major_seg=36, minor_seg=12, rotation=(math.radians(90), 0.0, 0.0), mat=mats[0]))
    parts.append(create_torus("MidBand",   major_radius=3.55, minor_radius=0.17, major_seg=36, minor_seg=12, rotation=(math.radians(90), 0.0, 0.0), mat=mats[2]))
    parts.append(create_torus("InnerBand", major_radius=3.25, minor_radius=0.17, major_seg=36, minor_seg=12, rotation=(math.radians(90), 0.0, 0.0), mat=mats[4]))

    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        parts.append(create_uv_sphere(
            f"Gem_{i}", radius=0.34, segments=12, rings=8,
            scale=(1.2, 0.9, 1.2),
            location=(3.55 * math.cos(ang), 0.0, 3.55 * math.sin(ang)),
            mat=mats[i % 6],
        ))
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0 + math.pi / 6.0
        parts.append(create_star_3d(
            f"RBStar_{i}", outer_r=0.48, inner_r=0.22, thickness=0.18,
            location=(4.25 * math.cos(ang), 0.0, 4.25 * math.sin(ang)),
            mat=m_star,
        ))

    obj = join_children_to_mesh(parts, "RingRainbow", pivot=(0.0, 0.0, 0.0))
    export_glb(obj, os.path.join(MODELS_DIR, "ring_rainbow.glb"))
    return obj


def build_finish_arch():
    """Grand fairytale cloud & rainbow finish arch (16m wide, 12m tall)!"""
    reset_scene()
    m_top, m_mid, m_belly = _cloud_materials()
    m_gold = make_material("ArchGold", "#FFD84D", roughness=0.18, metallic=0.65, emission_hex="#FFC426", emission_strength=0.65)
    m_star = make_material("ArchStar", "#FFF6B8", roughness=0.12, emission_hex="#FFE866", emission_strength=1.5)
    rb_cols = ["#FF456B", "#FF9429", "#FFE033", "#36E080", "#2DC4FF", "#A855FF"]
    rb_mats = [make_material(f"ArchRB_{i}", c, roughness=0.25, emission_hex=c, emission_strength=0.45) for i, c in enumerate(rb_cols)]

    parts = []
    # Two fluffy cloud pillar bases at x = +/- 7.2
    for sx in (-1.0, 1.0):
        parts.append(create_uv_sphere(f"BaseA_{sx}", radius=2.3, segments=16, rings=12, scale=(1.1, 1.1, 0.8), location=(7.2 * sx, 0.0, 1.2), mat=m_top))
        parts.append(create_uv_sphere(f"BaseB_{sx}", radius=1.7, segments=14, rings=10, location=(8.5 * sx, 0.6, 0.8), mat=m_mid))
        parts.append(create_uv_sphere(f"BaseC_{sx}", radius=1.6, segments=14, rings=10, location=(6.1 * sx, -0.7, 0.7), mat=m_belly))
        # Golden fluted columns rising from the clouds
        parts.append(create_cylinder(f"Col_{sx}", radius1=0.58, radius2=0.48, depth=6.2, segments=16, location=(7.2 * sx, 0.0, 4.4), mat=m_gold))
        parts.append(create_uv_sphere(f"Cap_{sx}", radius=0.85, segments=14, rings=10, location=(7.2 * sx, 0.0, 7.6), mat=m_gold))
        parts.append(create_star_3d(f"ColStar_{sx}", outer_r=0.92, inner_r=0.42, thickness=0.30, location=(7.2 * sx, 0.0, 9.0), mat=m_star))

    # Sweeping 6-band rainbow arch spanning from -7.2 to +7.2!
    n_segs = 20
    for b_idx, b_mat in enumerate(rb_mats):
        arch_r = 7.2 + (b_idx - 2.5) * 0.44
        for s in range(n_segs):
            a0 = math.pi * s / n_segs
            a1 = math.pi * (s + 1) / n_segs
            p0 = Vector((arch_r * math.cos(a0), 0.0, 5.2 + arch_r * math.sin(a0) * 0.88))
            p1 = Vector((arch_r * math.cos(a1), 0.0, 5.2 + arch_r * math.sin(a1) * 0.88))
            mid = (p0 + p1) * 0.5
            diff = p1 - p0
            quat = diff.normalized().to_track_quat("Z", "Y")
            parts.append(create_cylinder(
                f"Arch_{b_idx}_{s}", radius1=0.25, radius2=0.25, depth=diff.length * 1.12, segments=10,
                location=mid, rotation=quat.to_euler(), mat=b_mat,
            ))

    # Big crowning golden star at the apex of the rainbow arch!
    parts.append(create_star_3d("ApexStar", outer_r=1.65, inner_r=0.72, thickness=0.46, location=(0.0, 0.0, 12.9), mat=m_star))

    # Festive hanging mini stars under the arch
    for i in range(7):
        t = (i + 1) / 8.0
        ang = math.pi * t
        x = 5.9 * math.cos(ang)
        z = 5.2 + 5.9 * math.sin(ang) * 0.88 - 0.85
        parts.append(create_star_3d(f"HangStar_{i}", outer_r=0.42, inner_r=0.18, thickness=0.14, location=(x, 0.0, z), mat=m_gold if i % 2 == 0 else m_star))

    obj = join_children_to_mesh(parts, "FinishArch", pivot=(0.0, 0.0, 0.0))
    export_glb(obj, os.path.join(MODELS_DIR, "finish_arch.glb"))
    return obj


def build_trophy_gold():
    """Radiant winged golden cloud-race trophy (~1.8m tall for grand podium reveal!)."""
    reset_scene()
    m_gold = make_material("TrophyGold", "#FFD93D", roughness=0.15, metallic=0.82, emission_hex="#FFB81A", emission_strength=0.35)
    m_gold_hi = make_material("TrophyGoldHi", "#FFF29C", roughness=0.12, metallic=0.65, emission_hex="#FFE65C", emission_strength=0.85)
    m_cloud = make_material("TrophyCloud", "#FFFFFF", roughness=0.55)
    m_gem = make_material("TrophyGem", "#45E3FF", roughness=0.10, metallic=0.15, emission_hex="#1FD6FF", emission_strength=1.25)

    parts = []
    # Fluffy little cloud cushion base
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        parts.append(create_uv_sphere(f"TCloud_{i}", radius=0.28, segments=14, rings=10, scale=(1.2, 1.2, 0.72), location=(0.32 * math.cos(ang), 0.32 * math.sin(ang), 0.14), mat=m_cloud))
    parts.append(create_uv_sphere("TCloudMid", radius=0.38, segments=16, rings=10, scale=(1.2, 1.2, 0.70), location=(0.0, 0.0, 0.18), mat=m_cloud))

    # Pedestal & stem
    parts.append(create_cylinder("BasePlate", radius1=0.42, radius2=0.34, depth=0.18, segments=24, location=(0.0, 0.0, 0.36), mat=m_gold))
    parts.append(create_cylinder("Stem", radius1=0.14, radius2=0.10, depth=0.38, segments=20, location=(0.0, 0.0, 0.62), mat=m_gold))
    parts.append(create_uv_sphere("StemRing", radius=0.18, segments=18, rings=10, scale=(1.0, 1.0, 0.55), location=(0.0, 0.0, 0.66), mat=m_gold_hi))

    # Classic generous chalice cup
    parts.append(create_cylinder("CupLow", radius1=0.16, radius2=0.44, depth=0.42, segments=26, location=(0.0, 0.0, 0.98), mat=m_gold))
    parts.append(create_cylinder("CupTop", radius1=0.44, radius2=0.52, depth=0.32, segments=26, location=(0.0, 0.0, 1.32), mat=m_gold))
    parts.append(create_torus("CupRim", major_radius=0.52, minor_radius=0.055, major_seg=28, minor_seg=12, location=(0.0, 0.0, 1.48), mat=m_gold_hi))

    # Front gem medallion on cup
    parts.append(create_uv_sphere("FrontGem", radius=0.14, segments=16, rings=12, scale=(1.0, 0.45, 1.25), location=(0.0, 0.46, 1.18), mat=m_gem))

    # Graceful sculpted two-blade fairy wings cleanly attached as trophy handles on BOTH sides!
    upper_wing_raw = [
        (0.36, 1.06),
        (0.56, 1.18),
        (0.84, 1.44),
        (1.04, 1.66),
        (1.06, 1.76),
        (0.92, 1.76),
        (0.68, 1.56),
        (0.48, 1.32),
        (0.40, 1.18),
    ]
    lower_wing_raw = [
        (0.32, 1.04),
        (0.58, 1.08),
        (0.80, 1.02),
        (0.86, 0.86),
        (0.72, 0.78),
        (0.46, 0.84),
        (0.28, 0.94),
    ]
    for sx in (-1.0, 1.0):
        for wtag, wraw in (("Up", upper_wing_raw), ("Lo", lower_wing_raw)):
            pts = [(x * sx, z) for x, z in wraw]
            if sx < 0:
                pts.reverse()
            parts.append(create_extruded_profile(f"TrophyWing_{wtag}_{sx}", pts, thickness=0.075, curve_y=0.04, mat=m_gold_hi))

    # Crowning gleaming 3D star perched right on top of the chalice!
    parts.append(create_star_3d("TrophyStar", outer_r=0.38, inner_r=0.17, thickness=0.15, location=(0.0, 0.0, 1.78), mat=m_gold_hi))

    obj = join_children_to_mesh(parts, "TrophyGold", pivot=(0.0, 0.0, 0.0))
    export_glb(obj, os.path.join(MODELS_DIR, "trophy_gold.glb"))
    render_preview(obj, "trophy_preview.png", cam_dir=(0.6, 2.2, 0.45), distance_mult=1.25, res=(640, 640), bg_hex="#1E2C66")
    return obj


def build_medal_silver():
    """Cheerful silver cloud medal for 2nd place!"""
    reset_scene()
    m_silver = make_material("MedalSilver", "#E2ECFA", roughness=0.18, metallic=0.78, emission_hex="#C4DAFF", emission_strength=0.25)
    m_ribbon = make_material("MedalRibbon", "#FF6BA6", roughness=0.38)
    m_star = make_material("MedalStar", "#FFF5B0", roughness=0.15, emission_hex="#FFE866", emission_strength=0.95)
    parts = [
        create_cylinder("Disk", radius1=0.58, radius2=0.58, depth=0.12, segments=28, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_silver),
        create_torus("Rim", major_radius=0.58, minor_radius=0.07, major_seg=28, minor_seg=10, location=(0.0, 0.0, 0.65), rotation=(math.radians(90), 0.0, 0.0), mat=m_silver),
        create_star_3d("MStar", outer_r=0.32, inner_r=0.14, thickness=0.18, location=(0.0, 0.0, 0.65), mat=m_star),
        create_cylinder("RibL", radius1=0.12, radius2=0.12, depth=0.65, segments=10, location=(-0.18, 0.0, 1.38), rotation=(0.0, math.radians(-18), 0.0), scale=(1.0, 0.25, 1.0), mat=m_ribbon),
        create_cylinder("RibR", radius1=0.12, radius2=0.12, depth=0.65, segments=10, location=( 0.18, 0.0, 1.38), rotation=(0.0, math.radians( 18), 0.0), scale=(1.0, 0.25, 1.0), mat=m_ribbon),
    ]
    obj = join_children_to_mesh(parts, "MedalSilver", pivot=(0.0, 0.0, 0.0))
    export_glb(obj, os.path.join(MODELS_DIR, "medal_silver.glb"))
    return obj


def render_showcase_and_icon():
    """Import exported GLBs to render a world-props preview AND a crisp 512x512 app icon!"""
    # 1. Props showcase
    reset_scene()
    imports = []
    specs = [
        ("cloud_platform.glb", (-5.5, 0.0, 0.0), 0.55),
        ("cloud_boost.glb",    ( 0.0, 0.0, 0.0), 0.55),
        ("ring_gold.glb",      ( 5.0, 0.0, 2.2), 0.62),
        ("ring_rainbow.glb",   ( 0.0, 3.8, 3.0), 0.65),
        ("finish_arch.glb",    (-4.5, 7.0, 0.0), 0.42),
    ]
    for fname, loc, sc in specs:
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, fname))
        roots = [o for o in bpy.context.selected_objects if o.parent is None]
        for r in roots:
            r.location = loc
            r.scale = (sc, sc, sc)
            imports.append(r)
    render_preview(imports, "world_props_preview.png", cam_dir=(0.35, -2.2, 0.85), distance_mult=1.08, res=(800, 540), bg_hex="#8AD4FF")

    # 2. App Icon (512x512): Both fairies soaring together inside a golden ring above a sunny cloud!
    reset_scene()
    icon_objs = []

    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, "ring_rainbow.glb"))
    ring_roots = [o for o in bpy.context.selected_objects if o.parent is None]
    for r in ring_roots:
        r.location = (0.0, 0.45, 0.92)
        r.scale = (0.50, 0.50, 0.50)
        icon_objs.append(r)

    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, "cloud_platform.glb"))
    cld_roots = [o for o in bpy.context.selected_objects if o.parent is None]
    for r in cld_roots:
        r.location = (0.0, 0.0, -0.05)
        r.scale = (0.48, 0.48, 0.48)
        icon_objs.append(r)

    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, "fairy_star.glb"))
    fs_roots = [o for o in bpy.context.selected_objects if o.parent is None]
    for r in fs_roots:
        r.location = (-0.96, -0.20, 0.36)
        r.rotation_euler = (math.radians(-8), math.radians(10), math.radians(-26))
        r.scale = (0.72, 0.72, 0.72)
        icon_objs.append(r)

    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS_DIR, "fairy_rainbow.glb"))
    fr_roots = [o for o in bpy.context.selected_objects if o.parent is None]
    for r in fr_roots:
        r.location = (0.96, -0.20, 0.40)
        r.rotation_euler = (math.radians(-8), math.radians(-10), math.radians(26))
        r.scale = (0.72, 0.72, 0.72)
        icon_objs.append(r)

    cam, lights = setup_studio_render(
        icon_objs,
        cam_dir=(0.0, 2.5, 0.20),
        distance_mult=0.94,
        res=(512, 512),
        bg_hex="#42B0FF",
        lens=48,
    )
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
    build_finish_arch()
    build_trophy_gold()
    build_medal_silver()
    render_showcase_and_icon()
