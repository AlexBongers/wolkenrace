"""High-craft painterly procedural textures for Wolkenrace v5 (Storybook Lean Atlas Pipeline).
Rich Pixar/Nintendo palette calibration: warm sunlit peach skin, jewel-like expressive eyes,
spun-gold & berry-orchid hair fibers, stained-glass iridescent wings, and balanced cloud/world atlas.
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
    r_bound = r_in + (r_out - r_in) * np.power(1.0 - k, 1.35)
    return 1.0 - _smoothstep(r_bound * 0.88, r_bound * 1.05, dist)


def build_face_texture(variant: str, size: int = 512) -> bpy.types.Image:
    """Adorable warm Pixar/Nintendo storybook fairy face (512x512 — crisp & mobile VRAM-lean!)."""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)

    canvas = np.ones((size, size, 4), dtype=np.float32)
    # Warm sunlit peach-apricot skin tones that resist cool blue ambient cast!
    base_skin = np.array([1.00, 0.85, 0.74], dtype=np.float32)
    shadow_skin = np.array([0.96, 0.71, 0.59], dtype=np.float32)
    forehead_hi = np.array([1.00, 0.91, 0.82], dtype=np.float32)

    edge_shade = _smoothstep(0.24, 0.52, np.abs(u - 0.5)) * 0.34 + (1.0 - _smoothstep(0.16, 0.38, v)) * 0.30
    canvas[..., :3] = base_skin * (1.0 - edge_shade[..., None]) + shadow_skin * edge_shade[..., None]
    f_glow = np.exp(-(((u - 0.5) / 0.22) ** 2 + ((v - 0.62) / 0.14) ** 2)) * 0.36
    _blend_layer(canvas, forehead_hi, f_glow)

    # Subtle cute coral nose-bridge & tip blush + tiny highlight dot
    nose_blush = np.exp(-(((u - 0.5) / 0.046) ** 2 + ((v - 0.432) / 0.026) ** 2)) * 0.36
    _blend_layer(canvas, (0.99, 0.64, 0.56), nose_blush)
    nose_hi = np.exp(-(((u - 0.5) / 0.015) ** 2 + ((v - 0.440) / 0.010) ** 2)) * 0.34
    _blend_layer(canvas, (1.00, 0.95, 0.90), nose_hi)

    # Soft rosy peach-pink cheek blushes + tiny storybook sparkle freckles
    for sx in (-1.0, 1.0):
        cx = 0.5 + sx * 0.165
        cy = 0.398
        blush = np.exp(-(((u - cx) / 0.082) ** 2 + ((v - cy) / 0.045) ** 2)) * 0.54
        _blend_layer(canvas, (1.00, 0.50, 0.56), blush)
        for dx, dy, rad in ((-0.016 * sx, 0.010, 0.0085), (0.008 * sx, 0.004, 0.0055), (0.022 * sx, -0.004, 0.0042)):
            dot = 1.0 - _smoothstep(rad * 0.30, rad, np.hypot(u - (cx + dx), v - (cy + dy)))
            _blend_layer(canvas, (1.0, 0.95, 0.96), dot * 0.44)

    # Big expressive Disney/Nintendo jewel eyes!
    iris_dark = np.array([0.05, 0.18, 0.64], dtype=np.float32) if is_star else np.array([0.42, 0.10, 0.72], dtype=np.float32)
    iris_mid = np.array([0.14, 0.56, 1.00], dtype=np.float32) if is_star else np.array([0.92, 0.24, 0.80], dtype=np.float32)
    iris_glow = np.array([0.62, 0.96, 1.00], dtype=np.float32) if is_star else np.array([0.38, 0.95, 1.00], dtype=np.float32)
    lash_col = (0.18, 0.12, 0.28) if is_star else (0.32, 0.10, 0.28)
    brow_col = (0.66, 0.40, 0.10) if is_star else (0.72, 0.18, 0.46)

    for sx in (-1.0, 1.0):
        ex = 0.5 + sx * 0.118
        ey = 0.486
        du = (u - ex) * sx
        dv = v - ey
        tilt = 0.055
        lu = du * math.cos(tilt) + dv * math.sin(tilt)
        lv = -du * math.sin(tilt) + dv * math.cos(tilt)

        rx_eye = 0.075
        ry_eye = 0.074
        r_eye = np.sqrt((lu / rx_eye) ** 2 + ((lv - 0.002) / (ry_eye * np.where(lv >= 0, 1.06, 0.88))) ** 2)
        eye_mask = 1.0 - _smoothstep(0.92, 1.01, r_eye)

        # Delicate pastel shimmer eyeshadow above upper lid
        lid_shade = np.exp(-(((lu) / 0.088) ** 2 + ((lv - 0.028) / 0.058) ** 2)) * 0.28
        _blend_layer(canvas, (0.68, 0.80, 1.00) if is_star else (1.00, 0.68, 0.88), lid_shade * (1.0 - eye_mask))

        # Luminous sclera with gentle upper-eyelid shadow
        sclera_col = np.ones((size, size, 3), dtype=np.float32)
        top_sh = _smoothstep(0.018, 0.068, lv) * 0.16
        sclera_col[..., 0] -= top_sh * 0.72
        sclera_col[..., 1] -= top_sh * 0.52
        sclera_col[..., 2] -= top_sh * 0.14
        _blend_layer(canvas, sclera_col, eye_mask)

        # Rich radial-fiber jewel iris
        ix_off = -0.005
        iy_off = -0.003
        ir_dist = np.sqrt(((lu - ix_off) / 0.054) ** 2 + ((lv - iy_off) / 0.060) ** 2)
        iris_mask = (1.0 - _smoothstep(0.92, 1.02, ir_dist)) * eye_mask
        ir_ang = np.arctan2(lv - iy_off, lu - ix_off)
        fibers = (0.5 + 0.5 * np.sin(ir_ang * 24.0)) * 0.11

        grad_t = np.clip((iy_off - lv) / 0.10 + 0.52, 0.0, 1.0)
        iris_rgb = iris_dark[None, None, :] * (1.0 - grad_t[..., None]) + iris_mid[None, None, :] * grad_t[..., None]
        iris_rgb = np.clip(iris_rgb + fibers[..., None] * (1.0 - _smoothstep(0.3, 0.88, ir_dist))[..., None], 0.0, 1.0)
        cresc = np.exp(-(((lu - ix_off) / 0.036) ** 2 + ((lv - (iy_off - 0.028)) / 0.022) ** 2))
        iris_rgb = iris_rgb * (1.0 - cresc[..., None] * 0.85) + iris_glow[None, None, :] * (cresc[..., None] * 0.85)
        limbal = _smoothstep(0.75, 0.97, ir_dist) * 0.62
        iris_rgb = iris_rgb * (1.0 - limbal[..., None]) + (iris_dark * 0.42)[None, None, :] * limbal[..., None]
        _blend_layer(canvas, iris_rgb, iris_mask)

        # Deep glossy pupil
        pup_dist = np.sqrt(((lu - ix_off) / 0.024) ** 2 + ((lv - iy_off) / 0.028) ** 2)
        pup_mask = (1.0 - _smoothstep(0.86, 1.02, pup_dist)) * eye_mask
        _blend_layer(canvas, (0.09, 0.06, 0.18), pup_mask)

        # Magical 4-point twinkling star sparkle inside lower iris
        st_glint = _paint_star_mask(lu, lv, ix_off + 0.011, iy_off - 0.025, 0.017, 0.006, 4, rot=0.0 if is_star else 0.35) * eye_mask
        _blend_layer(canvas, (1.0, 0.97, 0.65) if is_star else (1.0, 0.97, 1.0), st_glint * 0.96)

        # Double crisp glossy catchlights
        hl1 = 1.0 - _smoothstep(0.76, 1.02, np.hypot((du - (-0.021 * sx)) / 0.020, (dv - 0.024) / 0.017))
        hl2 = 1.0 - _smoothstep(0.70, 1.02, np.hypot((du - (0.020 * sx)) / 0.009, (dv - (-0.018)) / 0.009))
        _blend_layer(canvas, (1.0, 1.0, 1.0), np.clip((hl1 * 0.99 + hl2 * 0.88) * eye_mask, 0.0, 1.0))

        # Graceful curved upper lash line + dainty flared outer lashes
        arc_u = np.clip(lu / (rx_eye * 1.12), -1.0, 1.0)
        arc_v = ry_eye * 1.03 * np.sqrt(np.maximum(0.0, 1.0 - arc_u * arc_u)) + 0.002
        thick_u = 0.0125 * (0.62 + 0.58 * _smoothstep(-0.55, 0.85, arc_u))
        lash_arc = (1.0 - _smoothstep(thick_u * 0.65, thick_u * 1.15, np.abs(lv - arc_v))) * (1.0 - _smoothstep(0.88, 1.05, np.abs(lu) / (rx_eye * 1.14))) * _smoothstep(-0.01, 0.01, lv)
        w1 = np.exp(-(((lu - rx_eye * 1.08) / 0.020) ** 2 + ((lv - (0.024 + (lu - rx_eye * 0.94) * 0.68)) / 0.0072) ** 2))
        w2 = np.exp(-(((lu - rx_eye * 1.01) / 0.016) ** 2 + ((lv - (0.044 + (lu - rx_eye * 0.88) * 0.55)) / 0.0064) ** 2))
        low_v = -ry_eye * 0.86 * np.sqrt(np.maximum(0.0, 1.0 - np.clip(lu / (rx_eye * 0.95), -1.0, 1.0) ** 2)) + 0.002
        low_lash = (1.0 - _smoothstep(0.0025, 0.0060, np.abs(lv - low_v))) * (1.0 - _smoothstep(0.60, 0.92, np.abs(lu) / rx_eye)) * 0.34
        _blend_layer(canvas, lash_col, np.clip(lash_arc + w1 * 0.90 + w2 * 0.76 + low_lash, 0.0, 1.0))

        # Soft arched expressive eyebrows
        bu = (u - ex) * sx
        brow_arch = ey + 0.106 + 0.015 * np.cos(np.clip(bu / 0.072, -1.0, 1.0) * math.pi * 0.5) - 0.003 * np.clip(bu / 0.072, -1.0, 1.0)
        brow_w = 0.0095 * (1.0 - 0.45 * np.abs(np.clip(bu / 0.072, -1.0, 1.0)))
        brow_mask = (1.0 - _smoothstep(brow_w * 0.65, brow_w * 1.15, np.abs(v - brow_arch))) * (1.0 - _smoothstep(0.056, 0.072, np.abs(bu)))
        _blend_layer(canvas, brow_col, brow_mask * 0.86)

    # Sweet warm beaming fairy smile with cupid's bow & glossy lower lip!
    mu = u - 0.5
    smile_y = 0.342 + 0.028 * ((mu / 0.068) ** 2)
    mouth_span = 1.0 - _smoothstep(0.052, 0.068, np.abs(mu))
    cupid = 0.004 * np.cos(np.clip(mu / 0.022, -1.0, 1.0) * math.pi) * (1.0 - _smoothstep(0.018, 0.032, np.abs(mu)))
    upper_lip = (1.0 - _smoothstep(0.0045, 0.0095, np.abs(v - (smile_y + 0.006 + cupid)))) * mouth_span
    smile_inner = (1.0 - _smoothstep(0.002, 0.015, np.abs(v - (smile_y - 0.002)))) * (1.0 - _smoothstep(0.042, 0.058, np.abs(mu)))
    lower_lip = np.exp(-(((mu) / 0.042) ** 2 + ((v - (smile_y - 0.014)) / 0.011) ** 2)) * 0.76
    lip_hi = np.exp(-(((mu) / 0.022) ** 2 + ((v - (smile_y - 0.013)) / 0.0045) ** 2)) * 0.58

    _blend_layer(canvas, (0.98, 0.45, 0.54), lower_lip)
    _blend_layer(canvas, (0.86, 0.26, 0.40), smile_inner * 0.92)
    _blend_layer(canvas, (0.98, 0.38, 0.52), upper_lip * 0.94)
    _blend_layer(canvas, (1.00, 0.90, 0.93), lip_hi)

    return _to_blender_image(f"FaceTex_{variant}", canvas)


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

        # Delicate filigree stained-glass shimmer waves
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
    """Lean 8-column silk gradient outfit atlas (1 draw call for entire dress, petals, sleeves, bow, slippers & skin!)."""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        cols = [
            ((0.95, 0.72, 0.60), (1.00, 0.85, 0.74), (1.00, 0.89, 0.78), False),  # 0: Warm Sunlit Skin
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
            ((0.95, 0.72, 0.60), (1.00, 0.85, 0.74), (1.00, 0.89, 0.78), False),  # 0: Warm Sunlit Skin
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
            # Delicate golden hem shimmer near v=0 on dress petals!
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
    """Rich spun-gold (Sterrenvleugels) & berry-rose-to-orchid (Regenboogvleugels) silky hair."""
    is_star = (variant == "star")
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)  # 0 = tip, 1 = crown root
    canvas = np.ones((size, size, 4), dtype=np.float32)

    if is_star:
        # Warm honey-gold blonde (never greenish under cool sky!)
        c_root = np.array([0.84, 0.54, 0.14], dtype=np.float32)
        c_mid = np.array([0.99, 0.78, 0.28], dtype=np.float32)
        c_tip = np.array([1.00, 0.91, 0.58], dtype=np.float32)
    else:
        # Vivid raspberry-magenta to dreamy pastel lavender-pink ombré!
        c_root = np.array([0.74, 0.14, 0.52], dtype=np.float32)
        c_mid = np.array([0.98, 0.34, 0.68], dtype=np.float32)
        c_tip = np.array([0.95, 0.66, 0.96], dtype=np.float32)

    low_t = np.clip(v * 2.0, 0.0, 1.0)[..., None]
    hi_t = np.clip((v - 0.5) * 2.0, 0.0, 1.0)[..., None]
    rgb = np.where(v[..., None] < 0.5, c_tip * (1.0 - low_t) + c_mid * low_t, c_mid * (1.0 - hi_t) + c_root * hi_t)

    # Fine glossy hair fiber strands + anisotropic angel-ring crown highlight
    strands = (0.5 + 0.5 * np.sin(u * 96.0 + np.sin(v * 9.0) * 1.3)) * 0.065
    halo = np.exp(-(((v - 0.68) / 0.085) ** 2)) * 0.16
    canvas[..., :3] = np.clip(rgb + strands[..., None] + halo[..., None], 0.0, 1.0)
    return _to_blender_image(f"HairTex_{variant}", canvas)


def build_world_palette_texture(size: int = 128) -> bpy.types.Image:
    """Balanced 8-column storybook world atlas (non-clipping fluffy clouds + rich jewel rainbow hues!).
    Column layout:
      col 0: Fluffy cumulus cloud (soft periwinkle-sky belly -> warm sunlit cream top, max 0.94 to prevent whiteout!)
      col 1: Turbo boost cloud (warm apricot-rose belly -> radiant honey-gold top!)
      col 2: Rainbow Ruby-Rose
      col 3: Rainbow Tangerine
      col 4: Rainbow Sun-Gold
      col 5: Rainbow Emerald-Mint
      col 6: Rainbow Cerulean-Sky
      col 7: Rainbow Amethyst-Violet
    """
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    v = yy / (size - 1)
    canvas = np.ones((size, size, 4), dtype=np.float32)

    cols = [
        ((0.60, 0.76, 0.96), (0.86, 0.91, 0.96), (0.95, 0.95, 0.93)),  # 0: Cumulus Cloud (balanced, never clips!)
        ((0.96, 0.54, 0.42), (0.98, 0.78, 0.36), (0.99, 0.92, 0.58)),  # 1: Turbo Golden Cloud
        ((0.88, 0.14, 0.36), (0.98, 0.26, 0.48), (1.00, 0.48, 0.66)),  # 2: Ruby-Rose
        ((0.92, 0.40, 0.08), (1.00, 0.56, 0.18), (1.00, 0.76, 0.42)),  # 3: Tangerine
        ((0.92, 0.70, 0.06), (0.99, 0.84, 0.18), (1.00, 0.94, 0.50)),  # 4: Sun-Gold
        ((0.10, 0.70, 0.40), (0.20, 0.86, 0.54), (0.54, 0.96, 0.74)),  # 5: Emerald-Mint
        ((0.08, 0.54, 0.92), (0.20, 0.74, 0.99), (0.60, 0.90, 1.00)),  # 6: Cerulean-Sky
        ((0.46, 0.20, 0.88), (0.64, 0.36, 0.98), (0.84, 0.64, 1.00)),  # 7: Amethyst-Violet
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
