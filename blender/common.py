"""Shared Blender 5.3 utilities for Wolkenrace 3D assets."""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BLENDER_DIR)
PREVIEW_DIR = os.path.join(BLENDER_DIR, "previews")
MODELS_DIR = os.path.join(PROJECT_ROOT, "godot", "assets", "models")

os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def hex_to_linear(hex_color: str):
    """Convert #RRGGBB sRGB hex color to linear RGBA tuple for Blender."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def srgb_to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), 1.0)


def make_material(
    name: str,
    color_hex: str,
    roughness: float = 0.42,
    metallic: float = 0.0,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    double_sided: bool = False,
    specular: float = 0.35,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = hex_to_linear(color_hex)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission_hex and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = hex_to_linear(emission_hex)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = (rgba[0], rgba[1], rgba[2], alpha)
    if double_sided:
        mat.use_backface_culling = False
    return mat


def set_smooth(obj, smooth: bool = True):
    if obj.type != "MESH" or not obj.data:
        return
    mesh = obj.data
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def assign_material(obj, mat):
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def link_obj(obj, parent=None):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def create_empty(name: str, location=(0, 0, 0), rotation=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = location
    obj.rotation_euler = rotation
    link_obj(obj, parent=parent)
    return obj


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, mat=None, smooth: bool = True, parent=None):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, parent=parent)
    if mat is not None:
        assign_material(obj, mat)
    set_smooth(obj, smooth)
    return obj


def create_lathe_mesh(
    name: str,
    profile_rz: list[tuple[float, float]],
    segments: int = 24,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    scale=(1, 1, 1),
    mat=None,
    smooth: bool = True,
    parent=None,
    atlas_col: int | None = None,
    cap_bottom: bool = True,
    cap_top: bool = True,
):
    """Create a smooth revolved solid from [(radius, z), ...] with clean UVs."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []
    n_p = len(profile_rz)
    z_min = min(p[1] for p in profile_rz)
    z_max = max(p[1] for p in profile_rz)
    dz = max(1e-5, z_max - z_min)

    u_lo = (atlas_col + 0.14) / 8.0 if atlas_col is not None else 0.0
    u_hi = (atlas_col + 0.86) / 8.0 if atlas_col is not None else 1.0

    for rad, z in profile_rz:
        v_uv = max(0.03, min(0.97, (z - z_min) / dz))
        ring = []
        for j in range(segments):
            ang = 2.0 * math.pi * j / segments
            ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z)))
        rings.append((ring, v_uv))

    for i in range(n_p - 1):
        r0, v0 = rings[i]
        r1, v1 = rings[i + 1]
        for j in range(segments):
            nj = (j + 1) % segments
            f = bm.faces.new((r0[j], r0[nj], r1[nj], r1[j]))
            u0 = u_lo + (u_hi - u_lo) * (j / segments)
            u1 = u_lo + (u_hi - u_lo) * ((j + 1) / segments)
            for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                lp[uv_layer].uv = uv

    u_mid = 0.5 * (u_lo + u_hi)
    if cap_bottom and profile_rz[0][0] > 0.002:
        cb = bm.verts.new((0.0, 0.0, profile_rz[0][1]))
        for j in range(segments):
            nj = (j + 1) % segments
            f = bm.faces.new((cb, rings[0][0][nj], rings[0][0][j]))
            for lp in f.loops:
                lp[uv_layer].uv = (u_mid, 0.05)
    if cap_top and profile_rz[-1][0] > 0.002:
        ct = bm.verts.new((0.0, 0.0, profile_rz[-1][1]))
        for j in range(segments):
            nj = (j + 1) % segments
            f = bm.faces.new((ct, rings[-1][0][j], rings[-1][0][nj]))
            for lp in f.loops:
                lp[uv_layer].uv = (u_mid, 0.95)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_obj(name, bm, mat=mat, smooth=smooth, parent=parent)
    obj.location = location
    obj.rotation_euler = rotation
    obj.scale = scale
    return obj


def create_uv_sphere(
    name: str,
    radius=1.0,
    segments=24,
    rings=16,
    scale=(1, 1, 1),
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    mat=None,
    smooth=True,
    parent=None,
):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    obj = create_mesh_obj(name, bm, mat=mat, smooth=smooth, parent=parent)
    obj.scale = scale
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def create_cylinder(
    name: str,
    radius1=0.5,
    radius2=0.5,
    depth=1.0,
    segments=20,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    scale=(1, 1, 1),
    mat=None,
    smooth=True,
    parent=None,
):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    obj = create_mesh_obj(name, bm, mat=mat, smooth=smooth, parent=parent)
    obj.location = location
    obj.rotation_euler = rotation
    obj.scale = scale
    return obj


def create_capsule(
    name: str,
    radius=0.1,
    length=0.3,
    segments=16,
    rings=8,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    scale=(1, 1, 1),
    mat=None,
    parent=None,
):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings * 2, radius=radius)
    half_len = length * 0.5
    for v in bm.verts:
        if v.co.z > 0.0001:
            v.co.z += half_len
        elif v.co.z < -0.0001:
            v.co.z -= half_len
    obj = create_mesh_obj(name, bm, mat=mat, smooth=True, parent=parent)
    obj.location = location
    obj.rotation_euler = rotation
    obj.scale = scale
    return obj


def create_torus(
    name: str,
    major_radius=1.0,
    minor_radius=0.14,
    major_seg=36,
    minor_seg=14,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    scale=(1, 1, 1),
    mat=None,
    smooth=True,
    parent=None,
):
    bm = bmesh.new()
    ring_verts = []
    for i in range(major_seg):
        theta = 2.0 * math.pi * i / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = 2.0 * math.pi * j / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_radius + minor_radius * cp
            x = r * ct
            y = r * st
            z = minor_radius * sp
            ring.append(bm.verts.new((x, y, z)))
        ring_verts.append(ring)
    for i in range(major_seg):
        ni = (i + 1) % major_seg
        for j in range(minor_seg):
            nj = (j + 1) % minor_seg
            bm.faces.new((
                ring_verts[i][j],
                ring_verts[ni][j],
                ring_verts[ni][nj],
                ring_verts[i][nj],
            ))
    obj = create_mesh_obj(name, bm, mat=mat, smooth=smooth, parent=parent)
    obj.location = location
    obj.rotation_euler = rotation
    obj.scale = scale
    return obj


def create_star_3d(
    name: str,
    outer_r=0.22,
    inner_r=0.095,
    thickness=0.06,
    points=5,
    location=(0, 0, 0),
    rotation=(0, 0, 0),
    mat=None,
    parent=None,
):
    """Puffy faceted 3D star facing along +Y/-Y (lies in XZ plane)."""
    bm = bmesh.new()
    front = bm.verts.new((0.0, thickness * 0.5, 0.0))
    back = bm.verts.new((0.0, -thickness * 0.5, 0.0))
    rim = []
    for i in range(points * 2):
        ang = math.pi * 0.5 + i * math.pi / points
        r = outer_r if (i % 2 == 0) else inner_r
        rim.append(bm.verts.new((r * math.cos(ang), 0.0, r * math.sin(ang))))
    n = len(rim)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((front, rim[ni], rim[i]))
        bm.faces.new((back, rim[i], rim[ni]))
    obj = create_mesh_obj(name, bm, mat=mat, smooth=False, parent=parent)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def create_extruded_profile(
    name: str,
    pts_2d: list[tuple[float, float]],
    thickness: float = 0.03,
    curve_y: float = 0.0,
    mat=None,
    smooth: bool = True,
    parent=None,
):
    """Create a smooth puffy 2D silhouette in XZ extruded along Y with beveled pillow center."""
    bm = bmesh.new()
    cx = sum(p[0] for p in pts_2d) / len(pts_2d)
    cz = sum(p[1] for p in pts_2d) / len(pts_2d)
    half_t = thickness * 0.5

    def bend(x, z):
        return -curve_y * (x * x)

    rim = []
    inner_f = []
    inner_b = []
    for x, z in pts_2d:
        by = bend(x, z)
        rim.append(bm.verts.new((x, by, z)))
        ix = cx + (x - cx) * 0.68
        iz = cz + (z - cz) * 0.68
        iby = bend(ix, iz)
        inner_f.append(bm.verts.new((ix, iby + half_t, iz)))
        inner_b.append(bm.verts.new((ix, iby - half_t, iz)))

    cby = bend(cx, cz)
    cf = bm.verts.new((cx, cby + half_t * 1.35, cz))
    cb = bm.verts.new((cx, cby - half_t * 1.35, cz))

    n = len(pts_2d)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((rim[i], rim[ni], inner_f[ni], inner_f[i]))
        bm.faces.new((inner_f[i], inner_f[ni], cf))
        bm.faces.new((rim[ni], rim[i], inner_b[i], inner_b[ni]))
        bm.faces.new((inner_b[ni], inner_b[i], cb))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_mesh_obj(name, bm, mat=mat, smooth=smooth, parent=parent)


def join_children_to_mesh(objs, final_name: str, pivot=(0.0, 0.0, 0.0), parent=None):
    """Join a list of mesh objects into one mesh whose origin is cleanly at `pivot`."""
    mesh_objs = [o for o in objs if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = final_name
    obj.data.name = final_name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    px, py, pz = pivot
    for v in obj.data.vertices:
        v.co.x -= px
        v.co.y -= py
        v.co.z -= pz
    obj.data.update()
    obj.location = pivot
    if parent is not None:
        obj.parent = parent
    return obj


def export_glb(root_objs, filepath: str):
    """Export selected objects (and all their children) to GLB with hierarchy preserved."""
    bpy.ops.object.select_all(action="DESELECT")

    def select_recursive(o):
        o.select_set(True)
        for c in o.children:
            select_recursive(c)

    if not isinstance(root_objs, (list, tuple)):
        root_objs = [root_objs]
    for o in root_objs:
        select_recursive(o)

    bpy.context.view_layer.objects.active = root_objs[0]
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    print(f"[GLB] Exported {filepath}")


def setup_studio_render(
    target_objs,
    cam_dir=(1.0, -2.2, 0.7),
    distance_mult=1.5,
    res=(640, 640),
    bg_hex="#CFEBFF",
    lens=44,
):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.05
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    w_out = next(n for n in wnt.nodes if n.type == "OUTPUT_WORLD")
    bg_cam = next(n for n in wnt.nodes if n.type == "BACKGROUND")
    bg_cam.inputs[0].default_value = hex_to_linear(bg_hex)
    bg_cam.inputs[1].default_value = 0.92
    # Use clean neutral warm daylight ambient for lighting while preserving colored camera backdrop!
    bg_light = wnt.nodes.new("ShaderNodeBackground")
    bg_light.inputs[0].default_value = hex_to_linear("#FFF6EC")
    bg_light.inputs[1].default_value = 0.65
    lp = wnt.nodes.new("ShaderNodeLightPath")
    mix = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    wnt.links.new(bg_light.outputs["Background"], mix.inputs[1])
    wnt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    wnt.links.new(mix.outputs["Shader"], w_out.inputs["Surface"])

    if not isinstance(target_objs, (list, tuple)):
        target_objs = [target_objs]
    all_objs = []

    def gather(o):
        all_objs.append(o)
        for c in o.children:
            gather(c)

    for o in target_objs:
        gather(o)

    bpy.context.view_layer.update()
    pts = []
    for o in all_objs:
        if o.type == "MESH":
            for corner in o.bound_box:
                pts.append(o.matrix_world @ Vector(corner))

    if pts:
        min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        center = (min_v + max_v) * 0.5
        size = (max_v - min_v).length
    else:
        center = Vector((0, 0, 0.8))
        size = 2.0

    lights = []
    # Warm sunlit 3/4 front key light (illuminates face & trophy warmly!)
    sun1_data = bpy.data.lights.new("KeySun", type="SUN")
    sun1_data.energy = 2.65
    sun1_data.color = (1.0, 0.96, 0.88)
    sun1 = bpy.data.objects.new("KeySun", sun1_data)
    sun1.rotation_euler = (math.radians(-42), math.radians(16), math.radians(-26))
    link_obj(sun1)
    lights.append(sun1)

    # Soft peach-cream bounce fill from opposite front side (keeps skin warm & luminous!)
    sun2_data = bpy.data.lights.new("FillSun", type="SUN")
    sun2_data.energy = 1.45
    sun2_data.color = (1.0, 0.93, 0.88)
    sun2 = bpy.data.objects.new("FillSun", sun2_data)
    sun2.rotation_euler = (math.radians(-26), math.radians(-18), math.radians(38))
    link_obj(sun2)
    lights.append(sun2)

    # Crisp rim light separating hair & wings from backdrop
    sun3_data = bpy.data.lights.new("RimSun", type="SUN")
    sun3_data.energy = 1.20
    sun3_data.color = (0.94, 0.97, 1.0)
    sun3 = bpy.data.objects.new("RimSun", sun3_data)
    sun3.rotation_euler = (math.radians(48), math.radians(0), math.radians(165))
    link_obj(sun3)
    lights.append(sun3)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = lens
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    link_obj(cam)
    scene.camera = cam

    d_vec = Vector(cam_dir).normalized()
    cam.location = center + d_vec * max(size * distance_mult, 1.4)
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam, lights


def render_preview(
    target_objs,
    out_name: str,
    cam_dir=(0.9, -2.2, 0.55),
    distance_mult=1.35,
    res=(640, 640),
    bg_hex="#CFEBFF",
    lens=44,
):
    cam, lights = setup_studio_render(
        target_objs,
        cam_dir=cam_dir,
        distance_mult=distance_mult,
        res=res,
        bg_hex=bg_hex,
        lens=lens,
    )
    out_path = os.path.join(PREVIEW_DIR, out_name)
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    for o in [cam] + lights:
        bpy.data.objects.remove(o, do_unlink=True)
    print(f"[PNG] Rendered {out_path}")
    return out_path
