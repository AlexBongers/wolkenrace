"""High-craft painterly procedural textures for Wolkenrace v6 (Delicate Feminine Fairy Edition).
Features:
- Soft peachy-rose feminine face texture with diagonal cheekbone blush, pastel eyelid shimmer,
  delicate arched eyebrows, subtle nose warmth & glossy rose-petal lips with cupid's bow
- Dedicated high-gloss jewel Eye texture (sapphire-starlight & amethyst-prism irises with catchlights)
- Spun-gold & berry-lavender silky hair fibers, stained-glass iridescent wings & mobile-lean atlases!
"""
import math
import os
import numpy as np
import bpy

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_CACHE_DIR = os.path.join(BLENDER_DIR, "textures")
os.makedirs(TEX_CACHE_DIR, exist_ok=True)


def _to_blender_image(name: str, rgba: np.ndarray, colorspace: str = "sRGB") -> bpy.types.Image:
    """Save PNG cleanly to cache dir, reload, and pack into Blender for reliable EEVEE & glTF export."""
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
    roughness: float = 0.40,
    metallic: float = 0.0,
    emission_image: bpy.types.Image | None = None,
    emission_strength: float = 0.0,
    double_sided: bool = False,
    specular: float = 0.30,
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
    k = a / (sector * 0.5)
    k = np.clip(a / (sector * 0.5), 0.0, 1.0)
    r_bound = r_in + (r_out - r_in) * np.power(np.maximum(0.0, 1.0 - k), 1.35)
    return 1.0 - _smoothstep(r_bound * 0.88, r_bound * 1.05, dist)


def build_face_texture(variant: str, size: int = 512) -> bpy.types.Image:
    """Breathtakingly sweet, delicate Disney/Pixar feminine fairy face texture (v8):
    - Velvety warm porcelain-peach complexion (dimensional, never clipped pure white!)
    - Joyful, soft, gracefully arched feminine eyebrows
    - Pastel pearlescent eyeshadow & delicate upper eyelid crease
    - Swept rosy-peach cheekbone blush & pearlescent shimmer
    - Cute petite nose warmth + subtle delicate shadow under button tip
    - Radiant smiling Cupid's-bow glossy rose-petal lips!
    """
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)

    canvas = np.ones((size, size, 4), dtype=np.float32)
    # Velvety warm porcelain-peach complexion (rich enough to NEVER clip to flat white!)
    base_skin = np.array([0.99, 0.84, 0.74], dtype=np.float32)
    shadow_skin = np.array([0.93, 0.72, 0.62], dtype=np.float32)
    highlight_skin = np.array([1.00, 0.91, 0.83], dtype=np.float32)

    # Subtle sleek feminine cheekbone/jawline contour shading (accentuates narrow oval-heart face!)
    edge_shade = _smoothstep(0.18, 0.44, np.abs(u - 0.5)) * 0.34 + (1.0 - _smoothstep(0.08, 0.22, v)) * 0.18
    canvas[..., :3] = base_skin * (1.0 - edge_shade[..., None]) + shadow_skin * edge_shade[..., None]

    # Soft dimensional T-zone (slender forehead glow, delicate nose bridge, petite chin highlight)
    f_glow = np.exp(-(((u - 0.5) / 0.13) ** 2 + ((v - 0.68) / 0.11) ** 2)) * 0.30
    nose_bridge_hi = np.exp(-(((u - 0.5) / 0.014) ** 2 + ((v - 0.44) / 0.075) ** 2)) * 0.26
    chin_glow = np.exp(-(((u - 0.5) / 0.038) ** 2 + ((v - 0.145) / 0.034) ** 2)) * 0.24
    _blend_layer(canvas, highlight_skin, np.clip(f_glow + nose_bridge_hi + chin_glow, 0.0, 1.0))

    # Refined dainty fairy button nose: slender bridge shadow, coral-peach warmth & tiny pearl highlight (v=0.354)
    nose_warm = np.exp(-(((u - 0.5) / 0.028) ** 2 + ((v - 0.356) / 0.020) ** 2)) * 0.36
    _blend_layer(canvas, (0.98, 0.62, 0.58), nose_warm)
    nose_under = np.exp(-(((u - 0.5) / 0.018) ** 2 + ((v - 0.338) / 0.008) ** 2)) * 0.30
    _blend_layer(canvas, (0.86, 0.58, 0.54), nose_under)
    nose_hi = np.exp(-(((u - 0.5) / 0.010) ** 2 + ((v - 0.366) / 0.009) ** 2)) * 0.46
    _blend_layer(canvas, (1.00, 0.96, 0.92), nose_hi)

    # Feminine high-cheekbone diagonal blush + subtle sculpted cheek-hollow warmth (narrower, refined!)
    for sx in (-1.0, 1.0):
        du = (u - (0.5 + sx * 0.138)) * sx
        dv = v - 0.372
        ang = 0.40
        bu = du * math.cos(ang) + dv * math.sin(ang)
        bv = -du * math.sin(ang) + dv * math.cos(ang)
        blush = np.exp(-((bu / 0.070) ** 2 + (bv / 0.034) ** 2)) * 0.50
        _blend_layer(canvas, (0.99, 0.50, 0.60) if is_star else (0.99, 0.46, 0.66), blush)
        # Delicate pearlescent high-cheekbone highlight shimmer
        chk_hi = np.exp(-(((du - 0.010) / 0.028) ** 2 + ((dv - 0.024) / 0.014) ** 2)) * 0.26
        _blend_layer(canvas, (1.00, 0.95, 0.97), chk_hi)

    # Soft shimmer eyeshadow, delicate upper eyelid crease & SWEET joyfully arched feminine eyebrows!
    shadow_col = (0.68, 0.80, 0.99) if is_star else (0.99, 0.68, 0.88)
    crease_col = (0.76, 0.56, 0.56)
    brow_col = (0.64, 0.42, 0.14) if is_star else (0.68, 0.18, 0.48)

    for sx in (-1.0, 1.0):
        ex = 0.5 + sx * 0.110
        ey = 0.476
        du = (u - ex) * sx
        dv = v - ey

        # Very gentle warm peach-rose eyelid contour behind the 3D eye lens
        sock = np.exp(-((du / 0.074) ** 2 + (dv / 0.064) ** 2)) * 0.16
        _blend_layer(canvas, (0.86, 0.64, 0.62), sock)

        # Delicate pastel shimmer eyeshadow sweeping softly over upper eyelid!
        esh = np.exp(-(((du - 0.008) / 0.070) ** 2 + ((dv - 0.064) / 0.034) ** 2)) * 0.36
        _blend_layer(canvas, shadow_col, esh)

        # Delicate thin upper eyelid crease line hugging gently above the 3D eye rim!
        c_t = np.clip(du / 0.068, -1.0, 1.0)
        crease_y = 0.076 + 0.018 * np.cos(c_t * math.pi * 0.5)
        crease_m = (1.0 - _smoothstep(0.0018, 0.0046, np.abs(dv - crease_y))) * (1.0 - _smoothstep(0.048, 0.070, np.abs(du)))
        _blend_layer(canvas, crease_col, crease_m * 0.42)

        # Soft rosy-brown micro-shading along outer lower lash rim
        lo_t = np.clip(du / 0.064, -1.0, 1.0)
        lo_y = -0.056 - 0.010 * np.cos(lo_t * math.pi * 0.5)
        lo_sh = (1.0 - _smoothstep(0.0022, 0.008, np.abs(dv - lo_y))) * _smoothstep(-0.018, 0.024, du) * (1.0 - _smoothstep(0.046, 0.066, du))
        _blend_layer(canvas, (0.78, 0.54, 0.58), lo_sh * 0.28)

        # SWEET, JOYFUL, SLENDER FEMININE HIGH-ARCHED EYEBROWS!
        bt = np.clip(du / 0.064, -1.0, 1.0)
        brow_y = ey + 0.136 + 0.020 * np.cos(np.clip((bt - 0.14) * 1.15, -1.0, 1.0) * math.pi * 0.5) - 0.010 * _smoothstep(0.25, 1.0, bt)
        brow_w = 0.0056 * (1.0 - 0.58 * _smoothstep(0.15, 0.98, bt)) * (0.82 + 0.18 * _smoothstep(-1.0, -0.55, bt))
        brow_span = (1.0 - _smoothstep(0.048, 0.064, np.abs(du - 0.002)))
        brow_mask = (1.0 - _smoothstep(brow_w * 0.55, brow_w * 1.15, np.abs(v - brow_y))) * brow_span
        _blend_layer(canvas, brow_col, brow_mask * 0.84)

    # Radiant, dainty, smiling glossy feminine rose-petal lips with Cupid's bow (aligned to dz=-0.094 -> v=0.246!)
    mu = u - 0.5
    lip_w = 0.064
    mt = np.clip(mu / lip_w, -1.0, 1.0)
    smile_curve = 0.246 + 0.026 * (mt ** 2)
    lip_span = 1.0 - _smoothstep(0.048, lip_w, np.abs(mu))

    cupid_arch = 0.0140 * np.exp(-(((np.abs(mu) - 0.016) / 0.019) ** 2)) - 0.0040 * np.exp(-((mu / 0.009) ** 2))
    up_top = smile_curve + 0.005 + cupid_arch * lip_span
    up_mask = _smoothstep(smile_curve - 0.003, smile_curve + 0.001, v) * (1.0 - _smoothstep(up_top - 0.002, up_top + 0.004, v)) * lip_span

    lo_bot = smile_curve - 0.025 * np.exp(-((mu / 0.039) ** 2)) - 0.003
    lo_mask = _smoothstep(lo_bot - 0.003, lo_bot + 0.004, v) * (1.0 - _smoothstep(smile_curve - 0.001, smile_curve + 0.003, v)) * (1.0 - _smoothstep(0.042, 0.058, np.abs(mu)))

    part_line = (1.0 - _smoothstep(0.0016, 0.0040, np.abs(v - smile_curve))) * (1.0 - _smoothstep(0.050, 0.066, np.abs(mu)))
    dimple = np.exp(-(((np.abs(mu) - 0.065) / 0.010) ** 2 + ((v - (0.246 + 0.028)) / 0.009) ** 2)) * 0.26

    lip_gloss = np.exp(-(((mu) / 0.019) ** 2 + ((v - (smile_curve - 0.011)) / 0.0062) ** 2)) * 0.74
    bow_hi = np.exp(-(((np.abs(mu) - 0.016) / 0.012) ** 2 + ((v - (smile_curve + 0.016)) / 0.0048) ** 2)) * 0.36

    lip_upper_col = (0.94, 0.36, 0.50) if is_star else (0.96, 0.32, 0.56)
    lip_lower_col = (1.00, 0.48, 0.60) if is_star else (1.00, 0.44, 0.64)
    lip_part_col = (0.76, 0.22, 0.36)

    _blend_layer(canvas, (0.92, 0.58, 0.60), dimple)
    _blend_layer(canvas, lip_lower_col, lo_mask * 0.90)
    _blend_layer(canvas, lip_upper_col, up_mask * 0.92)
    _blend_layer(canvas, lip_part_col, part_line * 0.80)
    _blend_layer(canvas, (1.00, 0.92, 0.96), lip_gloss)
    _blend_layer(canvas, (1.00, 0.95, 0.93), bow_hi)

    return _to_blender_image(f"FaceTex_{variant}", canvas)


def build_eye_texture(variant: str, size: int = 256) -> bpy.types.Image:
    """Dedicated radiant Disney/Pixar glossy fairy doe-eye texture (v8):
    Large soulful jewel iris nestled softly RIGHT under the upper lash line (ZERO startled upper sclera!),
    with gentle upper lash shadow, luminous aqua crescent, twinkling starlight & bright catchlights!
    """
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    du = (u - 0.5) * 2.0
    dv = (v - 0.5) * 2.0

    canvas = np.ones((size, size, 4), dtype=np.float32)

    # Luminous clean pearl-white sclera with delicate lavender-rose upper lash shadow!
    sclera = np.ones((size, size, 3), dtype=np.float32)
    top_sh = _smoothstep(0.16, 0.82, dv) * 0.22
    sclera[..., 0] -= top_sh * 0.50
    sclera[..., 1] -= top_sh * 0.44
    sclera[..., 2] -= top_sh * 0.14
    canvas[..., :3] = sclera

    # Big warm Disney fairy-girl jewel iris positioned slightly higher (dv - 0.14) so top nestles
    # gently right underneath the lush upper lashes — warm, sweet, dreamy gaze (NEVER startled O_O)!
    icy = 0.13
    ir_dist = np.sqrt((du / 0.72) ** 2 + ((dv - icy) / 0.84) ** 2)
    iris_mask = 1.0 - _smoothstep(0.92, 1.02, ir_dist)
    ir_ang = np.arctan2(dv - icy, du)

    if is_star:
        iris_top = np.array([0.05, 0.18, 0.68], dtype=np.float32)   # Deep celestial sapphire
        iris_mid = np.array([0.15, 0.56, 1.00], dtype=np.float32)   # Radiant sky blue
        iris_bot = np.array([0.62, 0.97, 1.00], dtype=np.float32)   # Luminous aqua crescent
        star_col = (1.00, 0.97, 0.70)
    else:
        iris_top = np.array([0.40, 0.08, 0.72], dtype=np.float32)   # Royal amethyst
        iris_mid = np.array([0.94, 0.24, 0.80], dtype=np.float32)   # Radiant fairy rose-violet
        iris_bot = np.array([0.46, 0.96, 1.00], dtype=np.float32)   # Iridescent prism aqua
        star_col = (1.00, 0.98, 0.92)

    grad_t = np.clip((0.70 - dv) / 1.25, 0.0, 1.0)
    iris_rgb = iris_top[None, None, :] * (1.0 - grad_t[..., None]) + iris_mid[None, None, :] * grad_t[..., None]
    fibers = (0.5 + 0.5 * np.sin(ir_ang * 26.0)) * 0.14 * (1.0 - _smoothstep(0.28, 0.90, ir_dist))
    iris_rgb = np.clip(iris_rgb + fibers[..., None], 0.0, 1.0)

    # Radiant luminous lower crescent glow inside bottom of iris
    cresc = np.exp(-(((du) / 0.48) ** 2 + ((dv - (icy - 0.42)) / 0.30) ** 2))
    iris_rgb = iris_rgb * (1.0 - cresc[..., None] * 0.88) + iris_bot[None, None, :] * (cresc[..., None] * 0.88)

    # Soft upper-lid lash cast shadow across the very top of the iris (huge warmth & depth cue!)
    lid_cast = _smoothstep(0.46, 0.95, dv) * 0.42
    iris_rgb = iris_rgb * (1.0 - lid_cast[..., None]) + (iris_top * 0.32)[None, None, :] * lid_cast[..., None]

    # Soft dark limbal ring framing the jewel iris
    limbal = _smoothstep(0.78, 0.98, ir_dist) * 0.62
    iris_rgb = iris_rgb * (1.0 - limbal[..., None]) + (iris_top * 0.35)[None, None, :] * limbal[..., None]
    _blend_layer(canvas, iris_rgb, iris_mask)

    # Deep velvety pupil
    pup_dist = np.sqrt((du / 0.33) ** 2 + ((dv - icy) / 0.39) ** 2)
    pup_mask = 1.0 - _smoothstep(0.86, 1.02, pup_dist)
    _blend_layer(canvas, (0.07, 0.05, 0.16), pup_mask)

    # Magical twinkling 4-point star glint inside the lower iris
    st_glint = _paint_star_mask(du, dv, 0.18, icy - 0.38, 0.22, 0.07, 4, rot=0.15 if is_star else 0.4) * iris_mask
    _blend_layer(canvas, star_col, st_glint * 0.96)

    # Crisp primary & secondary glossy Disney catchlights (bright & sparkling!)
    hl1 = 1.0 - _smoothstep(0.70, 1.02, np.hypot((du + 0.28) / 0.27, (dv - (icy + 0.28)) / 0.24))
    hl2 = 1.0 - _smoothstep(0.68, 1.02, np.hypot((du - 0.24) / 0.12, (dv - (icy - 0.26)) / 0.12))
    _blend_layer(canvas, (1.0, 1.0, 1.0), np.clip(hl1 * 0.99 + hl2 * 0.88, 0.0, 1.0))

    return _to_blender_image(f"EyeTex_{variant}", canvas)


def build_wing_texture(variant: str, size: int = 512) -> bpy.types.Image:
    """Jewel-toned 512x512 iridescent stained-glass fairy wing texture (4x less VRAM on mobile!)."""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        c_deep = np.array([0.05, 0.14, 0.68], dtype=np.float32)
        c_mid = np.array([0.14, 0.52, 0.98], dtype=np.float32)
        c_core = np.array([0.74, 0.94, 1.00], dtype=np.float32)
        c_violet = np.array([0.46, 0.24, 0.94], dtype=np.float32)

        r_heart = np.hypot((u - 0.35) * 0.95, (v - 0.56) * 1.15)
        t_mid = 1.0 - _smoothstep(0.14, 0.66, r_heart)
        t_core = 1.0 - _smoothstep(0.04, 0.34, r_heart)
        nebula = 0.5 + 0.5 * np.sin(u * 9.5 + np.cos(v * 7.2) * 1.4) * np.cos(v * 8.5 - u * 4.0)

        rgb = c_deep[None, None, :] * (1.0 - t_mid[..., None]) + c_mid[None, None, :] * t_mid[..., None]
        rgb = rgb * (1.0 - nebula[..., None] * 0.28) + c_violet[None, None, :] * (nebula[..., None] * 0.28)
        rgb = rgb * (1.0 - t_core[..., None] * 0.68) + c_core[None, None, :] * (t_core[..., None] * 0.68)
        canvas[..., :3] = rgb

        swirl_lines = np.abs(np.sin((u * 4.0 + np.sin(v * 5.2) * 0.28) * math.pi))
        _blend_layer(canvas, (1.0, 0.93, 0.68), (1.0 - _smoothstep(0.0, 0.045, swirl_lines)) * 0.32)

        rng = np.random.default_rng(77)
        for sx, sy, ro, ri, pts in (
            (0.76, 0.76, 0.068, 0.025, 5), (0.50, 0.70, 0.052, 0.018, 4),
            (0.84, 0.58, 0.048, 0.018, 5), (0.64, 0.54, 0.042, 0.015, 4),
            (0.32, 0.62, 0.038, 0.014, 5), (0.54, 0.26, 0.058, 0.022, 5),
            (0.36, 0.34, 0.040, 0.015, 4), (0.68, 0.18, 0.036, 0.013, 5),
        ):
            halo = np.exp(-(((u - sx) / (ro * 1.55)) ** 2 + ((v - sy) / (ro * 1.55)) ** 2)) * 0.52
            _blend_layer(canvas, (1.0, 0.90, 0.44), halo)
            _blend_layer(canvas, (1.0, 0.98, 0.78), _paint_star_mask(u, v, sx, sy, ro, ri, pts, rot=0.3) * 0.96)

        for _ in range(84):
            sx, sy, sr = float(rng.uniform(0.08, 0.92)), float(rng.uniform(0.10, 0.90)), float(rng.uniform(0.005, 0.016))
            _blend_layer(canvas, (1.0, 0.96, 0.80), (1.0 - _smoothstep(sr * 0.25, sr, np.hypot(u - sx, v - sy))) * 0.88)
    else:
        band_pos = np.clip(1.0 - v + 0.14 * np.sin(u * math.pi * 1.1) - 0.08 * u, 0.0, 1.0)
        stops = np.array([0.00, 0.17, 0.34, 0.51, 0.68, 0.84, 1.00], dtype=np.float32)
        palette = np.array([
            [0.98, 0.16, 0.46],
            [1.00, 0.44, 0.12],
            [1.00, 0.84, 0.12],
            [0.14, 0.88, 0.48],
            [0.10, 0.72, 0.98],
            [0.46, 0.32, 0.98],
            [0.78, 0.24, 0.98],
        ], dtype=np.float32)
        rgb = np.zeros((size, size, 3), dtype=np.float32)
        for ch in range(3):
            rgb[..., ch] = np.interp(band_pos, stops, palette[:, ch])
        pearl_glow = np.exp(-(((u - 0.30) / 0.32) ** 2 + ((v - 0.54) / 0.32) ** 2)) * 0.38
        rgb = rgb * (1.0 - pearl_glow[..., None]) + np.array([1.0, 0.97, 0.94])[None, None, :] * pearl_glow[..., None]
        cell_wave = 0.5 + 0.5 * np.sin(u * 14.0 - v * 6.0) * np.cos(v * 12.0 + u * 5.0)
        canvas[..., :3] = np.clip(rgb + cell_wave[..., None] * 0.07, 0.0, 1.0)
        arc_edge = 1.0 - _smoothstep(0.0, 0.040, np.abs(u - (0.82 + 0.04 * np.sin(v * 18.0))))
        _blend_layer(canvas, (1.0, 0.98, 0.88), arc_edge * 0.52)

        rng = np.random.default_rng(108)
        for _ in range(68):
            sx, sy, sr = float(rng.uniform(0.12, 0.90)), float(rng.uniform(0.10, 0.90)), float(rng.uniform(0.008, 0.022))
            _blend_layer(canvas, (1.0, 0.99, 0.92), _paint_star_mask(u, v, sx, sy, sr, sr * 0.34, 4, rot=0.0) * 0.88)

    return _to_blender_image(f"WingTex_{variant}", canvas)


def build_outfit_atlas(variant: str, size: int = 256) -> bpy.types.Image:
    """Lean 8-column silk gradient outfit atlas matching warm porcelain-peach skin seamlessly!"""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        cols = [
            ((0.94, 0.75, 0.65), (0.99, 0.84, 0.74), (0.98, 0.82, 0.72), False),  # 0: Velvety Porcelain-Peach Skin
            ((0.08, 0.16, 0.58), (0.12, 0.26, 0.74), (0.18, 0.36, 0.86), False),  # 1: Royal Bodice
            ((0.48, 0.80, 1.00), (0.18, 0.42, 0.92), (0.11, 0.22, 0.68), True),   # 2: Deep Star Petal
            ((0.76, 0.94, 1.00), (0.36, 0.70, 1.00), (0.18, 0.40, 0.88), True),   # 3: Ice Star Petal
            ((0.98, 0.80, 0.24), (1.00, 0.88, 0.40), (1.00, 0.95, 0.66), True),   # 4: Star Gold Accent
            ((0.68, 0.88, 1.00), (0.42, 0.72, 0.98), (0.28, 0.56, 0.94), True),   # 5: Underskirt
            ((0.44, 0.76, 1.00), (0.32, 0.64, 0.98), (0.58, 0.86, 1.00), False),  # 6: Sleeves & Back Bow
            ((0.10, 0.20, 0.62), (0.15, 0.30, 0.78), (0.24, 0.40, 0.88), False),  # 7: Fairy Slippers
        ]
    else:
        cols = [
            ((0.94, 0.75, 0.65), (0.99, 0.84, 0.74), (0.98, 0.82, 0.72), False),  # 0: Velvety Porcelain-Peach Skin
            ((0.96, 0.88, 0.95), (1.00, 0.95, 0.98), (1.00, 0.98, 1.00), False),  # 1: Pearl Bodice
            ((0.96, 0.20, 0.46), (1.00, 0.36, 0.60), (1.00, 0.68, 0.82), True),   # 2: Rose Petal
            ((0.98, 0.46, 0.12), (1.00, 0.62, 0.26), (1.00, 0.84, 0.54), True),   # 3: Orange Petal
            ((0.98, 0.78, 0.10), (1.00, 0.88, 0.28), (1.00, 0.96, 0.64), True),   # 4: Gold-Yellow Petal
            ((0.12, 0.82, 0.46), (0.30, 0.92, 0.62), (0.68, 0.98, 0.82), True),   # 5: Mint Petal
            ((0.10, 0.68, 0.98), (0.32, 0.82, 1.00), (0.68, 0.94, 1.00), True),   # 6: Sky Petal
            ((0.58, 0.24, 0.96), (0.72, 0.44, 1.00), (0.86, 0.72, 1.00), True),   # 7: Violet Petal / Slippers
        ]

    col_w = size // 8
    rng = np.random.default_rng(555 if is_star else 888)
    for ci, (cb, cm, ct, spk) in enumerate(cols):
        x0 = ci * col_w
        x1 = size if ci == 7 else (ci + 1) * col_w
        sub_v = v[:, x0:x1]
        sub_u = (u[:, x0:x1] - ci / 8.0) * 8.0
        low_t = np.clip(sub_v * 2.0, 0.0, 1.0)[..., None]
        hi_t = np.clip((sub_v - 0.5) * 2.0, 0.0, 1.0)[..., None]
        c_b = np.array(cb, dtype=np.float32)
        c_m = np.array(cm, dtype=np.float32)
        c_t = np.array(ct, dtype=np.float32)
        rgb = np.where(sub_v[..., None] < 0.5, c_b * (1.0 - low_t) + c_m * low_t, c_m * (1.0 - hi_t) + c_t * hi_t)
        if ci > 0:
            sheen = (0.5 + 0.5 * np.sin(sub_u * 26.0)) * 0.045
            hem_glow = (1.0 - _smoothstep(0.02, 0.11, sub_v)) * (0.28 if spk else 0.0)
            rgb = np.clip(rgb + sheen[..., None] + hem_glow[..., None] * np.array([0.4, 0.32, 0.05]), 0.0, 1.0)
        canvas[:, x0:x1, :3] = rgb

        if spk:
            sub_canvas = canvas[:, x0:x1, :]
            for _ in range(12):
                sx = float(rng.uniform(0.14, 0.86))
                sy = float(rng.uniform(0.08, 0.76))
                sr = float(rng.uniform(0.038, 0.088))
                st = _paint_star_mask(sub_u, sub_v, sx, sy, sr, sr * 0.38, 4, rot=0.0)
                _blend_layer(sub_canvas, (1.0, 0.96, 0.72), st * 0.85)

    return _to_blender_image(f"OutfitAtlas_{variant}", canvas)


def build_hair_texture(variant: str, size: int = 256) -> bpy.types.Image:
    """Rich spun-gold (Sterrenvleugels) & rose-berry-to-lavender (Regenboogvleugels) silky hair."""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        c_root = np.array([0.84, 0.54, 0.14], dtype=np.float32)
        c_mid = np.array([0.99, 0.79, 0.30], dtype=np.float32)
        c_tip = np.array([1.00, 0.93, 0.62], dtype=np.float32)
    else:
        c_root = np.array([0.74, 0.14, 0.52], dtype=np.float32)
        c_mid = np.array([0.98, 0.36, 0.70], dtype=np.float32)
        c_tip = np.array([0.96, 0.68, 0.96], dtype=np.float32)

    low_t = np.clip(v * 2.0, 0.0, 1.0)[..., None]
    hi_t = np.clip((v - 0.5) * 2.0, 0.0, 1.0)[..., None]
    rgb = np.where(v[..., None] < 0.5, c_tip * (1.0 - low_t) + c_mid * low_t, c_mid * (1.0 - hi_t) + c_root * hi_t)

    strands = (0.5 + 0.5 * np.sin(u * 96.0 + np.sin(v * 9.0) * 1.3)) * 0.065
    halo = np.exp(-(((v - 0.68) / 0.085) ** 2)) * 0.16
    canvas[..., :3] = np.clip(rgb + strands[..., None] + halo[..., None], 0.0, 1.0)
    return _to_blender_image(f"HairTex_{variant}", canvas)


def build_world_palette_texture(size: int = 128) -> bpy.types.Image:
    """Balanced 8-column storybook world atlas (128x128 -> 16x smaller VRAM on mobile!)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    cols = [
        ((0.60, 0.76, 0.96), (0.86, 0.91, 0.96), (0.95, 0.95, 0.93)),
        ((0.96, 0.54, 0.42), (0.98, 0.78, 0.36), (0.99, 0.92, 0.58)),
        ((0.88, 0.14, 0.36), (0.98, 0.26, 0.48), (1.00, 0.48, 0.66)),
        ((0.92, 0.40, 0.08), (1.00, 0.56, 0.18), (1.00, 0.76, 0.42)),
        ((0.92, 0.70, 0.06), (0.99, 0.84, 0.18), (1.00, 0.94, 0.50)),
        ((0.10, 0.70, 0.40), (0.20, 0.86, 0.54), (0.54, 0.96, 0.74)),
        ((0.08, 0.54, 0.92), (0.20, 0.74, 0.99), (0.60, 0.90, 1.00)),
        ((0.46, 0.20, 0.88), (0.64, 0.36, 0.98), (0.84, 0.64, 1.00)),
    ]

    col_w = size // 8
    for ci, (cb, cm, ct) in enumerate(cols):
        x0 = ci * col_w
        x1 = size if ci == 7 else (ci + 1) * col_w
        sv = v[:, x0:x1]
        low_t = np.clip(sv * 2.0, 0.0, 1.0)[..., None]
        hi_t = np.clip((sv - 0.5) * 2.0, 0.0, 1.0)[..., None]
        c_b = np.array(cb, dtype=np.float32)
        c_m = np.array(cm, dtype=np.float32)
        c_t = np.array(ct, dtype=np.float32)
        canvas[:, x0:x1, :3] = np.where(sv[..., None] < 0.5, c_b * (1.0 - low_t) + c_m * low_t, c_m * (1.0 - hi_t) + c_t * hi_t)

    return _to_blender_image("WorldPaletteTex", canvas)
