"""High-craft painterly procedural textures for Wolkenrace v4 (Lean & Mean Atlas Pipeline).
Packs crisp, vibrant textures inside Blender so every fairy & prop uses minimal draw calls
for locked 60 FPS on Samsung Galaxy Tab A9+!
"""
import math
import os
import numpy as np
import bpy

TEX_CACHE_DIR = "/home/exl999/.gemini/antigravity/scratch/wolkenrace/blender/textures"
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
    specular: float = 0.32,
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
    r_bound = r_in + (r_out - r_in) * np.power(1.0 - k, 1.35)
    return 1.0 - _smoothstep(r_bound * 0.88, r_bound * 1.05, dist)


def build_face_texture(variant: str, size: int = 1024) -> bpy.types.Image:
    """Warm, luminous Disney/Pixar storybook fairy face (1024x1024)!"""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)

    canvas = np.ones((size, size, 4), dtype=np.float32)
    # Warmer sunlit peach skin so face NEVER looks cool/grey in blue sky light!
    base_skin = np.array([1.00, 0.89, 0.79], dtype=np.float32)
    shadow_skin = np.array([0.98, 0.78, 0.67], dtype=np.float32)
    forehead_hi = np.array([1.00, 0.94, 0.86], dtype=np.float32)

    edge_shade = _smoothstep(0.26, 0.52, np.abs(u - 0.5)) * 0.30 + (1.0 - _smoothstep(0.18, 0.40, v)) * 0.28
    canvas[..., :3] = base_skin * (1.0 - edge_shade[..., None]) + shadow_skin * edge_shade[..., None]
    f_glow = np.exp(-(((u - 0.5) / 0.24) ** 2 + ((v - 0.64) / 0.14) ** 2)) * 0.40
    _blend_layer(canvas, forehead_hi, f_glow)

    # Soft peachy nose-tip warmth
    nose_blush = np.exp(-(((u - 0.5) / 0.044) ** 2 + ((v - 0.445) / 0.028) ** 2)) * 0.32
    _blend_layer(canvas, (1.00, 0.69, 0.62), nose_blush)

    # Rosy airbrushed cheek blushes + sparkling highlight dots
    for sx in (-1.0, 1.0):
        cx = 0.5 + sx * 0.158
        cy = 0.408
        blush = np.exp(-(((u - cx) / 0.078) ** 2 + ((v - cy) / 0.044) ** 2)) * 0.56
        _blend_layer(canvas, (1.00, 0.54, 0.64), blush)
        for dx, dy, rad in ((-0.015 * sx, 0.008, 0.008), (0.006 * sx, 0.003, 0.005)):
            dot = 1.0 - _smoothstep(rad * 0.35, rad, np.hypot(u - (cx + dx), v - (cy + dy)))
            _blend_layer(canvas, (1.0, 0.96, 0.98), dot * 0.48)

    # Expressive big sparkling storybook eyes!
    iris_dark = np.array([0.07, 0.24, 0.72], dtype=np.float32) if is_star else np.array([0.46, 0.14, 0.76], dtype=np.float32)
    iris_mid = np.array([0.18, 0.58, 1.00], dtype=np.float32) if is_star else np.array([0.88, 0.28, 0.84], dtype=np.float32)
    iris_glow = np.array([0.66, 0.95, 1.00], dtype=np.float32) if is_star else np.array([0.44, 0.95, 1.00], dtype=np.float32)
    lash_col = (0.14, 0.10, 0.24) if is_star else (0.28, 0.10, 0.26)
    brow_col = (0.68, 0.48, 0.16) if is_star else (0.78, 0.22, 0.48)

    for sx in (-1.0, 1.0):
        ex = 0.5 + sx * 0.108
        ey = 0.490
        du = (u - ex) * sx
        dv = v - ey
        tilt = 0.07
        lu = du * math.cos(tilt) + dv * math.sin(tilt)
        lv = -du * math.sin(tilt) + dv * math.cos(tilt)

        rx_eye = 0.070
        ry_eye = 0.066
        r_eye = np.sqrt((lu / rx_eye) ** 2 + ((lv - 0.002) / (ry_eye * np.where(lv >= 0, 1.05, 0.88))) ** 2)
        eye_mask = 1.0 - _smoothstep(0.92, 1.01, r_eye)

        lid_shade = np.exp(-(((lu) / 0.084) ** 2 + ((lv - 0.020) / 0.062) ** 2)) * 0.28
        _blend_layer(canvas, (0.74, 0.80, 1.00) if is_star else (1.00, 0.72, 0.88), lid_shade * (1.0 - eye_mask))

        sclera_col = np.ones((size, size, 3), dtype=np.float32)
        top_sh = _smoothstep(0.015, 0.060, lv) * 0.15
        sclera_col[..., 0] -= top_sh * 0.9
        sclera_col[..., 1] -= top_sh * 0.6
        sclera_col[..., 2] -= top_sh * 0.15
        _blend_layer(canvas, sclera_col, eye_mask)

        ix_off = -0.004
        iy_off = -0.003
        ir_dist = np.sqrt(((lu - ix_off) / 0.049) ** 2 + ((lv - iy_off) / 0.053) ** 2)
        iris_mask = (1.0 - _smoothstep(0.92, 1.02, ir_dist)) * eye_mask

        grad_t = np.clip((iy_off - lv) / 0.092 + 0.52, 0.0, 1.0)
        iris_rgb = iris_dark[None, None, :] * (1.0 - grad_t[..., None]) + iris_mid[None, None, :] * grad_t[..., None]
        cresc = np.exp(-(((lu - ix_off) / 0.034) ** 2 + ((lv - (iy_off - 0.025)) / 0.019) ** 2))
        iris_rgb = iris_rgb * (1.0 - cresc[..., None] * 0.82) + iris_glow[None, None, :] * (cresc[..., None] * 0.82)
        limbal = _smoothstep(0.74, 0.96, ir_dist) * 0.58
        iris_rgb = iris_rgb * (1.0 - limbal[..., None]) + (iris_dark * 0.45)[None, None, :] * limbal[..., None]
        _blend_layer(canvas, iris_rgb, iris_mask)

        pup_dist = np.sqrt(((lu - ix_off) / 0.023) ** 2 + ((lv - iy_off) / 0.026) ** 2)
        pup_mask = (1.0 - _smoothstep(0.86, 1.02, pup_dist)) * eye_mask
        _blend_layer(canvas, (0.08, 0.06, 0.16), pup_mask)

        # Twinkling magical star glint inside iris!
        st_glint = _paint_star_mask(lu, lv, ix_off + 0.010, iy_off - 0.022, 0.015, 0.0055, 4, rot=0.0 if is_star else 0.4) * eye_mask
        _blend_layer(canvas, (1.0, 0.96, 0.62) if is_star else (1.0, 0.96, 1.0), st_glint * 0.95)

        # Double glossy specular catchlights!
        hl1 = 1.0 - _smoothstep(0.78, 1.02, np.hypot((du - (-0.019 * sx)) / 0.017, (dv - 0.021) / 0.014))
        hl2 = 1.0 - _smoothstep(0.72, 1.02, np.hypot((du - (0.018 * sx)) / 0.008, (dv - (-0.016)) / 0.008))
        _blend_layer(canvas, (1.0, 1.0, 1.0), np.clip((hl1 * 0.98 + hl2 * 0.88) * eye_mask, 0.0, 1.0))

        # Sweeping curled upper eyelashes + dainty winged outer lashes
        arc_u = np.clip(lu / (rx_eye * 1.12), -1.0, 1.0)
        arc_v = ry_eye * 1.02 * np.sqrt(np.maximum(0.0, 1.0 - arc_u * arc_u)) + 0.002
        thick_u = 0.012 * (0.65 + 0.55 * _smoothstep(-0.6, 0.85, arc_u))
        lash_arc = (1.0 - _smoothstep(thick_u * 0.65, thick_u * 1.15, np.abs(lv - arc_v))) * (1.0 - _smoothstep(0.88, 1.05, np.abs(lu) / (rx_eye * 1.14))) * _smoothstep(-0.01, 0.01, lv)
        w1 = np.exp(-(((lu - rx_eye * 1.08) / 0.018) ** 2 + ((lv - (0.022 + (lu - rx_eye * 0.95) * 0.65)) / 0.007) ** 2))
        w2 = np.exp(-(((lu - rx_eye * 1.02) / 0.015) ** 2 + ((lv - (0.040 + (lu - rx_eye * 0.90) * 0.55)) / 0.0062) ** 2))
        low_v = -ry_eye * 0.86 * np.sqrt(np.maximum(0.0, 1.0 - np.clip(lu / (rx_eye * 0.95), -1.0, 1.0) ** 2)) + 0.002
        low_lash = (1.0 - _smoothstep(0.003, 0.0068, np.abs(lv - low_v))) * (1.0 - _smoothstep(0.65, 0.95, np.abs(lu) / rx_eye)) * 0.44
        _blend_layer(canvas, lash_col, np.clip(lash_arc + w1 * 0.90 + w2 * 0.76 + low_lash, 0.0, 1.0))

        # Sweet happy gently arched eyebrows!
        bu = (u - ex) * sx
        brow_arch = ey + 0.104 + 0.016 * np.cos(np.clip(bu / 0.072, -1.0, 1.0) * math.pi * 0.5) - 0.003 * np.clip(bu / 0.072, -1.0, 1.0)
        brow_w = 0.010 * (1.0 - 0.45 * np.abs(np.clip(bu / 0.072, -1.0, 1.0)))
        brow_mask = (1.0 - _smoothstep(brow_w * 0.65, brow_w * 1.15, np.abs(v - brow_arch))) * (1.0 - _smoothstep(0.056, 0.072, np.abs(bu)))
        _blend_layer(canvas, brow_col, brow_mask * 0.90)

    # Joyful warm beaming fairy smile!
    mu = u - 0.5
    smile_y = 0.348 + 0.025 * ((mu / 0.064) ** 2)
    mouth_span = 1.0 - _smoothstep(0.048, 0.064, np.abs(mu))
    upper_lip = (1.0 - _smoothstep(0.0045, 0.009, np.abs(v - (smile_y + 0.006)))) * mouth_span
    smile_inner = (1.0 - _smoothstep(0.002, 0.014, np.abs(v - (smile_y - 0.002)))) * (1.0 - _smoothstep(0.038, 0.054, np.abs(mu)))
    lower_lip = np.exp(-(((mu) / 0.038) ** 2 + ((v - (smile_y - 0.014)) / 0.010) ** 2)) * 0.72
    lip_hi = np.exp(-(((mu) / 0.020) ** 2 + ((v - (smile_y - 0.013)) / 0.0045) ** 2)) * 0.52

    _blend_layer(canvas, (0.98, 0.48, 0.58), lower_lip)
    _blend_layer(canvas, (0.88, 0.30, 0.44), smile_inner * 0.94)
    _blend_layer(canvas, (0.98, 0.42, 0.56), upper_lip * 0.94)
    _blend_layer(canvas, (1.00, 0.90, 0.92), lip_hi)

    return _to_blender_image(f"FaceTex_{variant}", canvas)


def build_wing_texture(variant: str, size: int = 1024) -> bpy.types.Image:
    """Luminous 1024x1024 stained-glass butterfly wing texture (Sterrenvleugels / Regenboogvleugels)!"""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        c_deep = np.array([0.09, 0.22, 0.80], dtype=np.float32)
        c_mid = np.array([0.22, 0.62, 1.00], dtype=np.float32)
        c_core = np.array([0.82, 0.96, 1.00], dtype=np.float32)
        c_violet = np.array([0.48, 0.32, 0.98], dtype=np.float32)

        r_heart = np.hypot((u - 0.36) * 0.95, (v - 0.56) * 1.15)
        t_mid = 1.0 - _smoothstep(0.14, 0.62, r_heart)
        t_core = 1.0 - _smoothstep(0.04, 0.34, r_heart)
        nebula = 0.5 + 0.5 * np.sin(u * 9.5 + np.cos(v * 7.2) * 1.4) * np.cos(v * 8.5 - u * 4.0)

        rgb = c_deep[None, None, :] * (1.0 - t_mid[..., None]) + c_mid[None, None, :] * t_mid[..., None]
        rgb = rgb * (1.0 - nebula[..., None] * 0.24) + c_violet[None, None, :] * (nebula[..., None] * 0.24)
        rgb = rgb * (1.0 - t_core[..., None] * 0.72) + c_core[None, None, :] * (t_core[..., None] * 0.72)
        canvas[..., :3] = rgb

        swirl_lines = np.abs(np.sin((u * 3.8 + np.sin(v * 5.0) * 0.28) * math.pi))
        _blend_layer(canvas, (1.0, 0.95, 0.76), (1.0 - _smoothstep(0.0, 0.055, swirl_lines)) * 0.28)

        rng = np.random.default_rng(77)
        for sx, sy, ro, ri, pts in (
            (0.76, 0.76, 0.068, 0.025, 5), (0.50, 0.70, 0.052, 0.018, 4),
            (0.84, 0.58, 0.048, 0.018, 5), (0.64, 0.54, 0.042, 0.015, 4),
            (0.32, 0.62, 0.038, 0.014, 5), (0.54, 0.26, 0.058, 0.022, 5),
            (0.36, 0.34, 0.040, 0.015, 4), (0.68, 0.18, 0.036, 0.013, 5),
        ):
            halo = np.exp(-(((u - sx) / (ro * 1.55)) ** 2 + ((v - sy) / (ro * 1.55)) ** 2)) * 0.58
            _blend_layer(canvas, (1.0, 0.94, 0.56), halo)
            _blend_layer(canvas, (1.0, 0.99, 0.82), _paint_star_mask(u, v, sx, sy, ro, ri, pts, rot=0.3) * 0.96)

        for _ in range(72):
            sx, sy, sr = float(rng.uniform(0.08, 0.92)), float(rng.uniform(0.10, 0.90)), float(rng.uniform(0.006, 0.018))
            _blend_layer(canvas, (1.0, 0.97, 0.84), (1.0 - _smoothstep(sr * 0.25, sr, np.hypot(u - sx, v - sy))) * 0.88)
    else:
        band_pos = np.clip(1.0 - v + 0.14 * np.sin(u * math.pi * 1.1) - 0.08 * u, 0.0, 1.0)
        stops = np.array([0.00, 0.17, 0.34, 0.51, 0.68, 0.84, 1.00], dtype=np.float32)
        palette = np.array([
            [1.00, 0.20, 0.50],
            [1.00, 0.48, 0.16],
            [1.00, 0.88, 0.16],
            [0.20, 0.92, 0.52],
            [0.16, 0.78, 1.00],
            [0.52, 0.40, 1.00],
            [0.82, 0.32, 1.00],
        ], dtype=np.float32)
        rgb = np.zeros((size, size, 3), dtype=np.float32)
        for ch in range(3):
            rgb[..., ch] = np.interp(band_pos, stops, palette[:, ch])
        pearl_glow = np.exp(-(((u - 0.30) / 0.34) ** 2 + ((v - 0.54) / 0.34) ** 2)) * 0.45
        rgb = rgb * (1.0 - pearl_glow[..., None]) + np.array([1.0, 0.98, 0.95])[None, None, :] * pearl_glow[..., None]
        cell_wave = 0.5 + 0.5 * np.sin(u * 14.0 - v * 6.0) * np.cos(v * 12.0 + u * 5.0)
        canvas[..., :3] = np.clip(rgb + cell_wave[..., None] * 0.09, 0.0, 1.0)
        arc_edge = 1.0 - _smoothstep(0.0, 0.042, np.abs(u - (0.82 + 0.04 * np.sin(v * 18.0))))
        _blend_layer(canvas, (1.0, 0.98, 0.90), arc_edge * 0.50)

        rng = np.random.default_rng(108)
        for _ in range(58):
            sx, sy, sr = float(rng.uniform(0.12, 0.90)), float(rng.uniform(0.10, 0.90)), float(rng.uniform(0.008, 0.022))
            _blend_layer(canvas, (1.0, 0.99, 0.94), _paint_star_mask(u, v, sx, sy, sr, sr * 0.34, 4, rot=0.0) * 0.88)

    return _to_blender_image(f"WingTex_{variant}", canvas)


def build_outfit_atlas(variant: str, size: int = 512) -> bpy.types.Image:
    """LEAN & MEAN 8-column silk gradient outfit atlas (512x512 -> 1 single draw call for entire dress,
    bodice, petals, sleeves, bow, slippers, skin limbs & rainbow blossoms!).
    Column layout (u in [col/8 .. (col+1)/8], v in [0=hem .. 1=top]):
      col 0: Warm sunlit fairy skin (limbs, ears, neck)
      col 1: Bodice / main dress silk
      col 2: Primary petal / Rose
      col 3: Secondary petal / Orange
      col 4: Accent / Gold-Yellow
      col 5: Accent / Mint-Emerald
      col 6: Sleeve-Bow / Sky-Azure
      col 7: Slipper / Violet
    """
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        # (bot_rgb, mid_rgb, top_rgb, sparkle)
        cols = [
            ((0.97, 0.80, 0.70), (1.00, 0.88, 0.78), (1.00, 0.91, 0.81), False),  # 0: Skin
            ((0.10, 0.20, 0.64), (0.14, 0.28, 0.76), (0.20, 0.38, 0.86), False),  # 1: Royal Bodice
            ((0.56, 0.84, 1.00), (0.22, 0.46, 0.94), (0.14, 0.26, 0.74), True),   # 2: Deep Star Petal
            ((0.82, 0.96, 1.00), (0.42, 0.74, 1.00), (0.22, 0.44, 0.92), True),   # 3: Ice Star Petal
            ((1.00, 0.86, 0.32), (1.00, 0.92, 0.48), (1.00, 0.96, 0.68), True),   # 4: Star Gold Accent
            ((0.72, 0.90, 1.00), (0.48, 0.76, 1.00), (0.34, 0.62, 0.98), True),   # 5: Underskirt
            ((0.52, 0.82, 1.00), (0.38, 0.70, 1.00), (0.64, 0.88, 1.00), False),  # 6: Sleeves & Back Bow
            ((0.12, 0.24, 0.68), (0.18, 0.34, 0.82), (0.26, 0.44, 0.90), False),  # 7: Fairy Slippers
        ]
    else:
        cols = [
            ((0.97, 0.80, 0.70), (1.00, 0.88, 0.78), (1.00, 0.91, 0.81), False),  # 0: Skin
            ((0.98, 0.92, 0.97), (1.00, 0.97, 0.99), (1.00, 0.99, 1.00), False),  # 1: Pearl Bodice
            ((1.00, 0.26, 0.52), (1.00, 0.42, 0.64), (1.00, 0.72, 0.84), True),   # 2: Rose Petal
            ((1.00, 0.52, 0.16), (1.00, 0.66, 0.32), (1.00, 0.86, 0.58), True),   # 3: Orange Petal
            ((1.00, 0.84, 0.14), (1.00, 0.90, 0.32), (1.00, 0.97, 0.68), True),   # 4: Gold-Yellow Petal
            ((0.16, 0.88, 0.52), (0.36, 0.94, 0.66), (0.72, 0.98, 0.84), True),   # 5: Mint Petal
            ((0.14, 0.74, 1.00), (0.36, 0.84, 1.00), (0.72, 0.95, 1.00), True),   # 6: Sky Petal
            ((0.64, 0.32, 1.00), (0.76, 0.48, 1.00), (0.88, 0.74, 1.00), True),   # 7: Violet Petal / Slippers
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
            sheen = (0.5 + 0.5 * np.sin(sub_u * 24.0)) * 0.045
            rgb = np.clip(rgb + sheen[..., None], 0.0, 1.0)
        canvas[:, x0:x1, :3] = rgb

        if spk:
            sub_canvas = canvas[:, x0:x1, :]
            for _ in range(10):
                sx = float(rng.uniform(0.15, 0.85))
                sy = float(rng.uniform(0.08, 0.72))
                sr = float(rng.uniform(0.04, 0.09))
                st = _paint_star_mask(sub_u, sub_v, sx, sy, sr, sr * 0.4, 4, rot=0.0)
                _blend_layer(sub_canvas, (1.0, 0.97, 0.76), st * 0.82)

    return _to_blender_image(f"OutfitAtlas_{variant}", canvas)


def build_hair_texture(variant: str, size: int = 512) -> bpy.types.Image:
    """Silky multi-strand hair texture with subtle anisotropic halo sheen!"""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)  # 0 = tip, 1 = crown root
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        c_root = np.array([0.96, 0.76, 0.28], dtype=np.float32)
        c_mid = np.array([1.00, 0.87, 0.46], dtype=np.float32)
        c_tip = np.array([1.00, 0.95, 0.70], dtype=np.float32)
    else:
        c_root = np.array([0.96, 0.28, 0.60], dtype=np.float32)
        c_mid = np.array([1.00, 0.46, 0.74], dtype=np.float32)
        c_tip = np.array([1.00, 0.72, 0.84], dtype=np.float32)

    low_t = np.clip(v * 2.0, 0.0, 1.0)[..., None]
    hi_t = np.clip((v - 0.5) * 2.0, 0.0, 1.0)[..., None]
    rgb = np.where(v[..., None] < 0.5, c_tip * (1.0 - low_t) + c_mid * low_t, c_mid * (1.0 - hi_t) + c_root * hi_t)

    # Fine vertical hair fiber striations + soft silky crown specular band!
    strands = (0.5 + 0.5 * np.sin(u * 90.0 + np.sin(v * 8.0) * 1.4)) * 0.06
    halo = np.exp(-(((v - 0.68) / 0.09) ** 2)) * 0.14
    canvas[..., :3] = np.clip(rgb + strands[..., None] + halo[..., None], 0.0, 1.0)
    return _to_blender_image(f"HairTex_{variant}", canvas)


def build_world_palette_texture(size: int = 512) -> bpy.types.Image:
    """Shared vibrant 8-column storybook palette texture for clouds, rainbows, castles, balloons & props!
    Each column has soft vertical gradient shading (v=0 bottom -> v=1 top):
      col 0: Fluffy cumulus cloud (soft sky-blue belly -> sunlit cream-white top!)
      col 1: Turbo boost cloud (warm rose-peach belly -> radiant golden-cream top!)
      col 2: Rainbow Red-Rose -> Coral
      col 3: Rainbow Orange -> Peach
      col 4: Rainbow Sun-Gold -> Lemon
      col 5: Rainbow Mint-Emerald -> Aqua
      col 6: Rainbow Sky-Blue -> Pastel Cyan
      col 7: Rainbow Lavender-Violet -> Orchid
    """
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    cols = [
        ((0.68, 0.84, 1.00), (0.94, 0.97, 1.00), (1.00, 1.00, 0.99)),  # 0: Cumulus Cloud
        ((1.00, 0.70, 0.84), (1.00, 0.92, 0.80), (1.00, 0.98, 0.88)),  # 1: Turbo Cloud
        ((0.94, 0.18, 0.42), (1.00, 0.30, 0.50), (1.00, 0.52, 0.68)),  # 2: Red-Rose
        ((0.96, 0.46, 0.12), (1.00, 0.60, 0.22), (1.00, 0.78, 0.44)),  # 3: Orange
        ((0.96, 0.78, 0.10), (1.00, 0.88, 0.24), (1.00, 0.96, 0.58)),  # 4: Yellow-Gold
        ((0.14, 0.78, 0.44), (0.24, 0.90, 0.56), (0.58, 0.98, 0.76)),  # 5: Mint-Green
        ((0.12, 0.62, 0.96), (0.24, 0.78, 1.00), (0.64, 0.92, 1.00)),  # 6: Sky-Blue
        ((0.52, 0.26, 0.94), (0.68, 0.40, 1.00), (0.86, 0.66, 1.00)),  # 7: Violet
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
