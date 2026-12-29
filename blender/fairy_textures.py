"""High-resolution procedural painterly textures (1024x1024) for Wolkenrace v3 fairies.
Uses Blender's built-in NumPy + bpy.data.images (packed cleanly inside exported GLBs!).
"""
import math
import os
import numpy as np
import bpy

TEX_CACHE_DIR = "/home/exl999/.gemini/antigravity/scratch/wolkenrace/blender/textures"
os.makedirs(TEX_CACHE_DIR, exist_ok=True)


def _to_blender_image(name: str, rgba: np.ndarray, colorspace: str = "sRGB") -> bpy.types.Image:
    """Create, save to PNG, reload and pack a Blender image from (H, W, 4) float32 array in [0, 1].
    Saving before pack guarantees Blender 5.3 EEVEE & glTF exporter read crisp non-black pixels!
    """
    h, w, _ = rgba.shape
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=True, float_buffer=False)
    img.pixels.foreach_set(np.clip(rgba, 0.0, 1.0).astype(np.float32).ravel())
    img.update()
    png_path = os.path.join(TEX_CACHE_DIR, f"{name}.png")
    img.filepath_raw = png_path
    img.file_format = "PNG"
    img.save()
    img.reload()
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_textured_material(
    name: str,
    image: bpy.types.Image,
    roughness: float = 0.42,
    metallic: float = 0.0,
    emission_image: bpy.types.Image | None = None,
    emission_strength: float = 0.0,
    double_sided: bool = False,
    specular: float = 0.35,
):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = image
    tex_node.extension = "EXTEND"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    if emission_strength > 0.0:
        em_src = tex_node
        if emission_image is not None:
            em_node = nt.nodes.new("ShaderNodeTexImage")
            em_node.image = emission_image
            em_node.extension = "EXTEND"
            em_src = em_node
        if "Emission Color" in bsdf.inputs:
            nt.links.new(em_src.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    if double_sided:
        mat.use_backface_culling = False
    return mat


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _blend_layer(canvas: np.ndarray, color_rgb: tuple | np.ndarray, mask: np.ndarray):
    m = np.clip(mask, 0.0, 1.0)[..., None]
    if isinstance(color_rgb, tuple):
        col = np.array(color_rgb, dtype=np.float32)[None, None, :]
    else:
        col = color_rgb
    canvas[..., :3] = canvas[..., :3] * (1.0 - m) + col * m


def _paint_star_mask(u: np.ndarray, v: np.ndarray, cx: float, cy: float, r_out: float, r_in: float, points: int = 5, rot: float = 0.0) -> np.ndarray:
    dx = u - cx
    dy = v - cy
    dist = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx) + rot
    sector = (2.0 * math.pi) / points
    a = np.abs(np.mod(ang + sector * 0.5, sector) - sector * 0.5)
    # Star radius function
    k = a / (sector * 0.5)
    r_bound = r_out * (1.0 - k) + r_in * k
    # Crisp star tips via slight convex pinch
    r_bound = r_in + (r_out - r_in) * np.power(1.0 - k, 1.35)
    return 1.0 - _smoothstep(r_bound * 0.88, r_bound * 1.05, dist)


def build_face_texture(variant: str, size: int = 1024) -> bpy.types.Image:
    """Paint a warm, expressive Disney/Pixar storybook fairy face texture!
    UV convention on sculpted head front:
      u = 0.5 at nose midline (0.0 left ear, 1.0 right ear)
      v = 0.5 at eye/bridge center (0.0 chin/neck, 1.0 top of head)
    """
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)

    # Warm porcelain-peach storybook skin with gentle tonal richness
    canvas = np.ones((size, size, 4), dtype=np.float32)
    base_skin = np.array([1.00, 0.87, 0.78], dtype=np.float32)
    shadow_skin = np.array([0.96, 0.76, 0.67], dtype=np.float32)
    forehead_hi = np.array([1.00, 0.93, 0.86], dtype=np.float32)

    # Soft shading from chin & sides + sunlit forehead glow
    edge_shade = _smoothstep(0.24, 0.52, np.abs(u - 0.5)) * 0.35 + (1.0 - _smoothstep(0.18, 0.42, v)) * 0.32
    canvas[..., :3] = base_skin * (1.0 - edge_shade[..., None]) + shadow_skin * edge_shade[..., None]
    f_glow = np.exp(-(((u - 0.5) / 0.22) ** 2 + ((v - 0.64) / 0.14) ** 2)) * 0.38
    _blend_layer(canvas, forehead_hi, f_glow)

    # Subtle cute peachy nose tip blush
    nose_blush = np.exp(-(((u - 0.5) / 0.042) ** 2 + ((v - 0.455) / 0.028) ** 2)) * 0.30
    _blend_layer(canvas, (0.98, 0.68, 0.64), nose_blush)

    # Soft airbrushed rosy cheek blushes + tiny sparkling fairy glow dots!
    for sx in (-1.0, 1.0):
        cx = 0.5 + sx * 0.155
        cy = 0.415
        blush = np.exp(-(((u - cx) / 0.072) ** 2 + ((v - cy) / 0.040) ** 2)) * 0.52
        _blend_layer(canvas, (1.00, 0.56, 0.66), blush)
        # Cute subtle translucent cheek shine dots
        for dx, dy, rad in ((-0.014 * sx, 0.008, 0.007), (0.006 * sx, 0.003, 0.0045)):
            dot = 1.0 - _smoothstep(rad * 0.4, rad, np.hypot(u - (cx + dx), v - (cy + dy)))
            _blend_layer(canvas, (1.0, 0.94, 0.96), dot * 0.42)

    # ==================== EXPRESSIVE BIG STORYBOOK EYES ====================
    iris_dark = np.array([0.08, 0.24, 0.68], dtype=np.float32) if is_star else np.array([0.46, 0.16, 0.72], dtype=np.float32)
    iris_mid = np.array([0.20, 0.56, 0.98], dtype=np.float32) if is_star else np.array([0.86, 0.30, 0.80], dtype=np.float32)
    iris_glow = np.array([0.62, 0.92, 1.00], dtype=np.float32) if is_star else np.array([0.45, 0.92, 1.00], dtype=np.float32)
    lash_col = (0.14, 0.11, 0.24) if is_star else (0.28, 0.11, 0.26)
    brow_col = (0.64, 0.47, 0.18) if is_star else (0.76, 0.24, 0.48)

    for sx in (-1.0, 1.0):
        ex = 0.5 + sx * 0.106
        ey = 0.492
        # Local coordinates around eye center (slightly tilted upward at outer corner for cheerful charm!)
        du = (u - ex) * sx
        dv = v - ey
        tilt = 0.07
        lu = du * math.cos(tilt) + dv * math.sin(tilt)
        lv = -du * math.sin(tilt) + dv * math.cos(tilt)

        # Big expressive Disney/Pixar fairy eye aperture!
        rx_eye = 0.068
        ry_eye = 0.064
        r_eye = np.sqrt((lu / rx_eye) ** 2 + ((lv - 0.002) / (ry_eye * np.where(lv >= 0, 1.05, 0.88))) ** 2)
        eye_mask = 1.0 - _smoothstep(0.92, 1.01, r_eye)

        # Soft subtle eyeshadow / eyelid crease warmth around eye
        lid_shade = np.exp(-(((lu) / 0.082) ** 2 + ((lv - 0.020) / 0.062) ** 2)) * 0.28
        _blend_layer(canvas, (0.72, 0.78, 0.98) if is_star else (0.98, 0.72, 0.88), lid_shade * (1.0 - eye_mask))

        # Sclera white with subtle cool shadow at very top of eye
        sclera_col = np.ones((size, size, 3), dtype=np.float32)
        top_sh = _smoothstep(0.015, 0.058, lv) * 0.16
        sclera_col[..., 0] -= top_sh * 0.9
        sclera_col[..., 1] -= top_sh * 0.6
        sclera_col[..., 2] -= top_sh * 0.15
        _blend_layer(canvas, sclera_col, eye_mask)

        # Large luminous jewel iris!
        ix_off = -0.004
        iy_off = -0.003
        ir_dist = np.sqrt(((lu - ix_off) / 0.047) ** 2 + ((lv - iy_off) / 0.051) ** 2)
        iris_mask = (1.0 - _smoothstep(0.92, 1.02, ir_dist)) * eye_mask

        # Rich gradient across iris: dark limbal ring -> vibrant mid -> glowing bottom crescent!
        grad_t = np.clip((iy_off - lv) / 0.090 + 0.52, 0.0, 1.0)
        iris_rgb = iris_dark[None, None, :] * (1.0 - grad_t[..., None]) + iris_mid[None, None, :] * grad_t[..., None]
        cresc = np.exp(-(((lu - ix_off) / 0.032) ** 2 + ((lv - (iy_off - 0.024)) / 0.018) ** 2))
        iris_rgb = iris_rgb * (1.0 - cresc[..., None] * 0.80) + iris_glow[None, None, :] * (cresc[..., None] * 0.80)
        limbal = _smoothstep(0.74, 0.96, ir_dist) * 0.58
        iris_rgb = iris_rgb * (1.0 - limbal[..., None]) + (iris_dark * 0.45)[None, None, :] * limbal[..., None]
        _blend_layer(canvas, iris_rgb, iris_mask)

        # Crisp dark pupil
        pup_dist = np.sqrt(((lu - ix_off) / 0.0225) ** 2 + ((lv - iy_off) / 0.0255) ** 2)
        pup_mask = (1.0 - _smoothstep(0.86, 1.02, pup_dist)) * eye_mask
        _blend_layer(canvas, (0.08, 0.06, 0.16), pup_mask)

        # Tiny magical star glint in the lower iris!
        if is_star:
            st_glint = _paint_star_mask(lu, lv, ix_off + 0.010, iy_off - 0.021, 0.014, 0.005, 4, rot=0.0) * eye_mask
            _blend_layer(canvas, (1.0, 0.96, 0.62), st_glint * 0.94)
        else:
            st_glint = _paint_star_mask(lu, lv, ix_off + 0.010, iy_off - 0.021, 0.013, 0.005, 4, rot=0.4) * eye_mask
            _blend_layer(canvas, (1.0, 0.95, 1.0), st_glint * 0.90)

        # Two glossy Disney/anime white specular highlights!
        hl1 = 1.0 - _smoothstep(0.78, 1.02, np.hypot((du - (-0.018 * sx)) / 0.016, (dv - 0.020) / 0.0135))
        hl2 = 1.0 - _smoothstep(0.72, 1.02, np.hypot((du - (0.017 * sx)) / 0.0075, (dv - (-0.015)) / 0.0075))
        _blend_layer(canvas, (1.0, 1.0, 1.0), np.clip((hl1 * 0.97 + hl2 * 0.88) * eye_mask, 0.0, 1.0))

        # Sweeping curved dark upper eyelash line + delicate winged outer lash flicks!
        arc_u = np.clip(lu / (rx_eye * 1.12), -1.0, 1.0)
        arc_v = ry_eye * 1.02 * np.sqrt(np.maximum(0.0, 1.0 - arc_u * arc_u)) + 0.002
        thick_u = 0.0115 * (0.65 + 0.55 * _smoothstep(-0.6, 0.85, arc_u))
        lash_arc = (1.0 - _smoothstep(thick_u * 0.65, thick_u * 1.15, np.abs(lv - arc_v))) * (1.0 - _smoothstep(0.88, 1.05, np.abs(lu) / (rx_eye * 1.14))) * _smoothstep(-0.01, 0.01, lv)
        w1 = np.exp(-(((lu - rx_eye * 1.08) / 0.017) ** 2 + ((lv - (0.022 + (lu - rx_eye * 0.95) * 0.65)) / 0.0068) ** 2))
        w2 = np.exp(-(((lu - rx_eye * 1.02) / 0.014) ** 2 + ((lv - (0.038 + (lu - rx_eye * 0.90) * 0.55)) / 0.0060) ** 2))
        low_v = -ry_eye * 0.86 * np.sqrt(np.maximum(0.0, 1.0 - np.clip(lu / (rx_eye * 0.95), -1.0, 1.0) ** 2)) + 0.002
        low_lash = (1.0 - _smoothstep(0.003, 0.0065, np.abs(lv - low_v))) * (1.0 - _smoothstep(0.65, 0.95, np.abs(lu) / rx_eye)) * 0.44
        _blend_layer(canvas, lash_col, np.clip(lash_arc + w1 * 0.88 + w2 * 0.74 + low_lash, 0.0, 1.0))

        # Delicate upper eyelid crease line
        crease_v = arc_v + 0.020
        crease = (1.0 - _smoothstep(0.0025, 0.0055, np.abs(lv - crease_v))) * (1.0 - _smoothstep(0.55, 0.95, np.abs(lu) / rx_eye)) * 0.30
        _blend_layer(canvas, (0.72, 0.48, 0.44), crease)

        # Sweet, happy gently arched eyebrows!
        bu = (u - ex) * sx
        brow_arch = ey + 0.102 + 0.015 * np.cos(np.clip(bu / 0.070, -1.0, 1.0) * math.pi * 0.5) - 0.004 * np.clip(bu / 0.070, -1.0, 1.0)
        brow_w = 0.0095 * (1.0 - 0.45 * np.abs(np.clip(bu / 0.070, -1.0, 1.0)))
        brow_mask = (1.0 - _smoothstep(brow_w * 0.65, brow_w * 1.15, np.abs(v - brow_arch))) * (1.0 - _smoothstep(0.054, 0.070, np.abs(bu)))
        _blend_layer(canvas, brow_col, brow_mask * 0.88)

    # ==================== SWEET JOYFUL SMILING MOUTH ====================
    mu = u - 0.5
    # Warm gentle upward smile curve!
    smile_y = 0.352 + 0.020 * ((mu / 0.060) ** 2)
    mouth_span = 1.0 - _smoothstep(0.046, 0.060, np.abs(mu))
    # Rosy open cheerful fairy smile interior + soft pink lower lip sheen!
    upper_lip = (1.0 - _smoothstep(0.0045, 0.0085, np.abs(v - (smile_y + 0.006)))) * mouth_span
    smile_inner = (1.0 - _smoothstep(0.002, 0.012, np.abs(v - (smile_y - 0.002)))) * (1.0 - _smoothstep(0.036, 0.052, np.abs(mu)))
    lower_lip = np.exp(-(((mu) / 0.034) ** 2 + ((v - (smile_y - 0.013)) / 0.009) ** 2)) * 0.68
    lip_hi = np.exp(-(((mu) / 0.018) ** 2 + ((v - (smile_y - 0.012)) / 0.004) ** 2)) * 0.45

    _blend_layer(canvas, (0.95, 0.48, 0.58), lower_lip)
    _blend_layer(canvas, (0.86, 0.32, 0.44), smile_inner * 0.92)
    _blend_layer(canvas, (0.96, 0.44, 0.56), upper_lip * 0.92)
    _blend_layer(canvas, (1.00, 0.86, 0.90), lip_hi)

    return _to_blender_image(f"FaceTex_{variant}", canvas)


def build_wing_texture(variant: str, size: int = 1024) -> bpy.types.Image:
    """Paint a breathtaking 1024x1024 luminous fairy wing texture!
    UV maps cleanly across the wing span: u in [0..1] root->tip, v in [0..1] bottom->top.
    """
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)

    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        # Celestial sapphire -> glowing sky-azure -> moonbeam core with starry nebula swirls & twinkling stars!
        c_deep = np.array([0.11, 0.24, 0.82], dtype=np.float32)
        c_mid = np.array([0.24, 0.62, 1.00], dtype=np.float32)
        c_core = np.array([0.78, 0.95, 1.00], dtype=np.float32)
        c_violet = np.array([0.46, 0.34, 0.96], dtype=np.float32)

        # Radial glow strongest near wing inner heart, deep starry blue near scalloped outer edge!
        r_heart = np.hypot((u - 0.36) * 0.95, (v - 0.56) * 1.15)
        t_mid = 1.0 - _smoothstep(0.15, 0.62, r_heart)
        t_core = 1.0 - _smoothstep(0.05, 0.34, r_heart)
        nebula = 0.5 + 0.5 * np.sin(u * 9.5 + np.cos(v * 7.2) * 1.4) * np.cos(v * 8.5 - u * 4.0)

        rgb = c_deep[None, None, :] * (1.0 - t_mid[..., None]) + c_mid[None, None, :] * t_mid[..., None]
        rgb = rgb * (1.0 - nebula[..., None] * 0.22) + c_violet[None, None, :] * (nebula[..., None] * 0.22)
        rgb = rgb * (1.0 - t_core[..., None] * 0.72) + c_core[None, None, :] * (t_core[..., None] * 0.72)
        canvas[..., :3] = rgb

        # Delicate painted stained-glass silver-gold lace swirls inside membrane
        swirl_lines = np.abs(np.sin((u * 3.8 + np.sin(v * 5.0) * 0.28) * math.pi))
        lace = (1.0 - _smoothstep(0.0, 0.055, swirl_lines)) * 0.26
        _blend_layer(canvas, (1.0, 0.95, 0.76), lace)

        # Painted shimmering star constellations & sparkles across the wing!
        rng = np.random.default_rng(77)
        # Hero crisp 4-point & 5-point stars
        hero_stars = [
            (0.76, 0.76, 0.068, 0.025, 5),
            (0.50, 0.70, 0.052, 0.018, 4),
            (0.84, 0.58, 0.048, 0.018, 5),
            (0.64, 0.54, 0.042, 0.015, 4),
            (0.32, 0.62, 0.038, 0.014, 5),
            (0.54, 0.26, 0.058, 0.022, 5),
            (0.36, 0.34, 0.040, 0.015, 4),
            (0.68, 0.18, 0.036, 0.013, 5),
        ]
        for sx, sy, ro, ri, pts in hero_stars:
            halo = np.exp(-(((u - sx) / (ro * 1.5)) ** 2 + ((v - sy) / (ro * 1.5)) ** 2)) * 0.55
            _blend_layer(canvas, (1.0, 0.94, 0.58), halo)
            st = _paint_star_mask(u, v, sx, sy, ro, ri, pts, rot=0.3)
            _blend_layer(canvas, (1.0, 0.98, 0.80), st * 0.95)

        # 65 fine twinkling stardust specks!
        for _ in range(65):
            sx = float(rng.uniform(0.08, 0.92))
            sy = float(rng.uniform(0.10, 0.90))
            sr = float(rng.uniform(0.006, 0.018))
            dot = 1.0 - _smoothstep(sr * 0.25, sr, np.hypot(u - sx, v - sy))
            _blend_layer(canvas, (1.0, 0.97, 0.82), dot * 0.85)
    else:
        # Radiant silky iridescent 6-band butterfly rainbow gradient!
        # Sweeps gracefully in a curving fan from top (magenta-red) to bottom (violet)!
        # Subtle curved wave so the bands follow the natural sweep of fairy wings!
        band_pos = np.clip(1.0 - v + 0.14 * np.sin(u * math.pi * 1.1) - 0.08 * u, 0.0, 1.0)
        stops = np.array([0.00, 0.18, 0.35, 0.52, 0.68, 0.84, 1.00], dtype=np.float32)
        palette = np.array([
            [1.00, 0.22, 0.50],  # Vibrant rose-magenta
            [1.00, 0.48, 0.18],  # Warm coral-orange
            [1.00, 0.88, 0.18],  # Radiant sun-gold
            [0.24, 0.92, 0.54],  # Shimmering mint-emerald
            [0.18, 0.78, 1.00],  # Crystal sky-aqua
            [0.54, 0.42, 1.00],  # Dreamy periwinkle
            [0.82, 0.34, 1.00],  # Royal orchid-violet
        ], dtype=np.float32)

        rgb = np.zeros((size, size, 3), dtype=np.float32)
        for ch in range(3):
            rgb[..., ch] = np.interp(band_pos, stops, palette[:, ch])

        # Pearlescent luminous inner fairy-wing glow (makes the wing look gossamer & radiant!)
        pearl_glow = np.exp(-(((u - 0.30) / 0.34) ** 2 + ((v - 0.54) / 0.34) ** 2)) * 0.48
        rgb = rgb * (1.0 - pearl_glow[..., None]) + np.array([1.0, 0.98, 0.95])[None, None, :] * pearl_glow[..., None]

        # Iridescent butterfly wing-cell highlights & scalloped pearl lace arcs!
        cell_wave = 0.5 + 0.5 * np.sin(u * 14.0 - v * 6.0) * np.cos(v * 12.0 + u * 5.0)
        rgb = rgb + (cell_wave[..., None] * 0.09)
        canvas[..., :3] = np.clip(rgb, 0.0, 1.0)

        # Delicate white-gold stained-glass shimmer arcs along outer wing edge
        arc_edge = 1.0 - _smoothstep(0.0, 0.045, np.abs(u - (0.82 + 0.04 * np.sin(v * 18.0))))
        _blend_layer(canvas, (1.0, 0.98, 0.88), arc_edge * 0.48)

        # Sparkling fairy dewdrop pearls & micro-sparkles
        rng = np.random.default_rng(108)
        for _ in range(52):
            sx = float(rng.uniform(0.12, 0.90))
            sy = float(rng.uniform(0.10, 0.90))
            sr = float(rng.uniform(0.008, 0.022))
            spark = _paint_star_mask(u, v, sx, sy, sr, sr * 0.35, 4, rot=0.0)
            _blend_layer(canvas, (1.0, 0.99, 0.94), spark * 0.85)

    return _to_blender_image(f"WingTex_{variant}", canvas)


def build_silk_gradient_texture(name: str, top_rgb: tuple, mid_rgb: tuple, bot_rgb: tuple, sparkle: bool = True, size: int = 512) -> bpy.types.Image:
    """Silky ombré fabric/hair gradient texture with delicate vertical sheen & optional micro-stars."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)  # 0 = hem/tip, 1 = waist/root

    canvas = np.ones((size, size, 4), dtype=np.float32)
    c_bot = np.array(bot_rgb, dtype=np.float32)
    c_mid = np.array(mid_rgb, dtype=np.float32)
    c_top = np.array(top_rgb, dtype=np.float32)

    low_t = np.clip(v * 2.0, 0.0, 1.0)[..., None]
    hi_t = np.clip((v - 0.5) * 2.0, 0.0, 1.0)[..., None]
    rgb = np.where(v[..., None] < 0.5, c_bot * (1.0 - low_t) + c_mid * low_t, c_mid * (1.0 - hi_t) + c_top * hi_t)

    # Subtle silky vertical strand sheen!
    sheen = (0.5 + 0.5 * np.sin(u * 48.0 + np.sin(v * 6.0) * 1.2)) * 0.06
    rgb = np.clip(rgb + sheen[..., None], 0.0, 1.0)
    canvas[..., :3] = rgb

    if sparkle:
        rng = np.random.default_rng(abs(hash(name)) % 10000)
        for _ in range(42):
            sx = float(rng.uniform(0.05, 0.95))
            sy = float(rng.uniform(0.05, 0.65))
            sr = float(rng.uniform(0.010, 0.026))
            st = _paint_star_mask(u, v, sx, sy, sr, sr * 0.40, 4, rot=0.0)
            _blend_layer(canvas, (1.0, 0.96, 0.72), st * 0.85)

    return _to_blender_image(name, canvas)
