extends Node3D
class_name CourseBuilder

# Builds 3 distinct, sweeping 3D cloud courses along smooth Curve3D tracks —
# Adreno 619 / Samsung Galaxy Tab A9+ optimized:
# - Typed item structs (ZERO per-frame string Dictionary hash lookups on ARM64!)
# - Zero directional shadow-pass overhead on mobile (relies on soft radial shadow_blob!)
# - Vertex-lit zero-discard cloud shader (100% Hardware Early-Z / LRZ enabled!)
# - O(1) CPU camera-clearance protection for nearby clouds (zero shader discard!)
# - Tight mobile culling window & ultra-lean MultiMeshes!

class CloudItem extends RefCounted:
	var node: Node3D
	var base_pos: Vector3
	var progress: float
	var lateral: float
	var altitude: float
	var radius: float
	var is_boost: bool
	var bounce_t: float
	var orig_scale: Vector3
	var phase: float

class RingItem extends RefCounted:
	var node: Node3D
	var portal_mat: ShaderMaterial
	var pos: Vector3
	var base_pos: Vector3
	var progress: float
	var lateral: float
	var altitude: float
	var radius: float
	var is_rainbow: bool
	var passed_player: bool
	var passed_ai: bool
	var pulse_t: float
	var phase: float

class StarItem extends RefCounted:
	var node: Node3D
	var base_pos: Vector3
	var progress: float
	var lateral: float
	var altitude: float
	var collected: bool
	var phase: float

class BobItem extends RefCounted:
	var node: Node3D
	var base_pos: Vector3
	var progress: float
	var phase: float
	var amp: float
	var spin: float

var curve: Curve3D = Curve3D.new()
var track_length: float = 1400.0
var course_id: int = 0

var clouds: Array[CloudItem] = []
var rings: Array[RingItem] = []
var stars: Array[StarItem] = []
var _bobbing_props: Array[BobItem] = []
var _sky_rainbows: Array[Array] = []  # [Node3D, progress_float]

var finish_arch_node: Node3D
var podium_stand_node: Node3D
var start_cloud_node: Node3D
var finish_cloud_node: Node3D
var _cloud_sea: MeshInstance3D
var _sky_env: WorldEnvironment
var _sky_mat: ShaderMaterial
var _sun_light: DirectionalLight3D
var _fill_light: DirectionalLight3D
var _decor_root: Node3D
var _track_root: Node3D

# Preloaded Blender 5.3 GLB assets
var _scn_cloud_platform: PackedScene
var _scn_cloud_boost: PackedScene
var _scn_cloud_wide: PackedScene
var _scn_cloud_puff: PackedScene
var _scn_ring_gold: PackedScene
var _scn_ring_rainbow: PackedScene
var _scn_star_collectible: PackedScene
var _scn_finish_arch: PackedScene
var _scn_podium_stand: PackedScene
var _scn_sky_rainbow: PackedScene
var _scn_cloud_castle: PackedScene
var _scn_sky_balloon: PackedScene
var _scn_crescent_moon: PackedScene
var _scn_sky_star: PackedScene

var _ring_portal_shader: Shader
var _cloud_sea_shader: Shader
var _cloud_stylized_shader: Shader
var _sky_storybook_shader: Shader

var _cloud_mat_normal: ShaderMaterial
var _cloud_mat_boost: ShaderMaterial
var _cached_puff_mesh: Mesh
var _cached_star_mesh: Mesh


func _ready() -> void:
	_scn_cloud_platform = load("res://assets/models/cloud_platform.glb")
	_scn_cloud_boost = load("res://assets/models/cloud_boost.glb")
	_scn_cloud_wide = load("res://assets/models/cloud_wide.glb")
	_scn_cloud_puff = load("res://assets/models/cloud_puff.glb")
	_scn_ring_gold = load("res://assets/models/ring_gold.glb")
	_scn_ring_rainbow = load("res://assets/models/ring_rainbow.glb")
	_scn_star_collectible = load("res://assets/models/star_collectible.glb")
	_scn_finish_arch = load("res://assets/models/finish_arch.glb")
	_scn_podium_stand = load("res://assets/models/podium_stand.glb")
	_scn_sky_rainbow = load("res://assets/models/sky_rainbow.glb")
	_scn_cloud_castle = load("res://assets/models/cloud_castle.glb")
	_scn_sky_balloon = load("res://assets/models/sky_balloon.glb")
	_scn_crescent_moon = load("res://assets/models/crescent_moon.glb")
	_scn_sky_star = load("res://assets/models/sky_star.glb")

	_ring_portal_shader = load("res://shaders/ring_portal.gdshader")
	_cloud_sea_shader = load("res://shaders/cloud_sea.gdshader")
	_cloud_stylized_shader = load("res://shaders/cloud_stylized.gdshader")
	_sky_storybook_shader = load("res://shaders/sky_storybook.gdshader")

	_cloud_mat_normal = ShaderMaterial.new()
	_cloud_mat_normal.shader = _cloud_stylized_shader

	_cloud_mat_boost = ShaderMaterial.new()
	_cloud_mat_boost.shader = _cloud_stylized_shader
	_cloud_mat_boost.set_shader_parameter("top_color", Color(1.00, 0.94, 0.64))
	_cloud_mat_boost.set_shader_parameter("mid_color", Color(1.00, 0.78, 0.36))
	_cloud_mat_boost.set_shader_parameter("shadow_color", Color(0.92, 0.48, 0.36))
	_cloud_mat_boost.set_shader_parameter("rim_color", Color(1.00, 0.97, 0.76))
	_cloud_mat_boost.set_shader_parameter("rim_strength", 0.44)

	_cached_puff_mesh = _extract_first_mesh(_scn_cloud_puff)
	_cached_star_mesh = _extract_first_mesh(_scn_sky_star)

	_setup_lighting_and_sky()
	_setup_cloud_sea()

	_track_root = Node3D.new()
	_track_root.name = "TrackElements"
	add_child(_track_root)

	_decor_root = Node3D.new()
	_decor_root.name = "SkyDecor"
	add_child(_decor_root)


func _setup_lighting_and_sky() -> void:
	var is_mob := GameData.is_mobile_device()

	# Primary sunlit key directional light (shadows disabled on mobile: soft radial shadow_blob replaces entire shadow pass!)
	_sun_light = DirectionalLight3D.new()
	_sun_light.rotation_degrees = Vector3(-42.0, 28.0, 0.0)
	_sun_light.shadow_enabled = not is_mob
	if not is_mob:
		_sun_light.directional_shadow_max_distance = 90.0
		_sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(_sun_light)

	# Shadowless warm-pastel bounce/rim fill light -> rich 3-point lighting with minimal GPU cost!
	_fill_light = DirectionalLight3D.new()
	_fill_light.rotation_degrees = Vector3(-24.0, -148.0, 0.0)
	_fill_light.shadow_enabled = false
	_fill_light.light_energy = 0.34
	add_child(_fill_light)

	_sky_env = WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	_sky_mat = ShaderMaterial.new()
	_sky_mat.shader = _sky_storybook_shader
	sky.sky_material = _sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.96
	env.tonemap_white = 1.18
	env.glow_enabled = not is_mob
	env.glow_intensity = 0.24
	env.glow_bloom = 0.12
	env.glow_hdr_threshold = 1.05
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 210.0
	env.fog_depth_end = 820.0
	env.fog_sky_affect = 0.22
	_sky_env.environment = env
	add_child(_sky_env)


func _setup_cloud_sea() -> void:
	_cloud_sea = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2800.0, 2800.0)
	plane.subdivide_width = 1
	plane.subdivide_depth = 1
	_cloud_sea.mesh = plane
	var smat := ShaderMaterial.new()
	smat.shader = _cloud_sea_shader
	_cloud_sea.material_override = smat
	_cloud_sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_cloud_sea.position = Vector3(0.0, -56.0, 0.0)
	add_child(_cloud_sea)


func apply_sky_theme(cid: int) -> void:
	var cfg: Dictionary = GameData.COURSES[clampi(cid, 0, GameData.COURSES.size() - 1)]
	var env := _sky_env.environment

	if cid == 1:
		_sun_light.rotation_degrees = Vector3(-18.0, -24.0, 0.0)
		_fill_light.rotation_degrees = Vector3(-28.0, 145.0, 0.0)
	elif cid == 2:
		_sun_light.rotation_degrees = Vector3(-44.0, 38.0, 0.0)
		_fill_light.rotation_degrees = Vector3(-24.0, -142.0, 0.0)
	else:
		_sun_light.rotation_degrees = Vector3(-40.0, 26.0, 0.0)
		_fill_light.rotation_degrees = Vector3(-24.0, -150.0, 0.0)

	var sun_to_sky := (_sun_light.global_transform.basis.z).normalized()

	_sky_mat.set_shader_parameter("sky_top", cfg["sky_top"])
	_sky_mat.set_shader_parameter("sky_mid", cfg["sky_mid"])
	_sky_mat.set_shader_parameter("sky_horizon", cfg["sky_horizon"])
	_sky_mat.set_shader_parameter("ground_bottom", cfg["ground_bottom"])
	_sky_mat.set_shader_parameter("sun_dir", sun_to_sky)
	_sky_mat.set_shader_parameter("sun_color", cfg["sun_color"])
	_sky_mat.set_shader_parameter("sun_glow_strength", float(cfg["sun_glow"]))
	_sky_mat.set_shader_parameter("cirrus_strength", float(cfg["cirrus_strength"]))
	_sky_mat.set_shader_parameter("cirrus_color", cfg["cirrus_color"])
	_sky_mat.set_shader_parameter("starry_amount", 1.0 if bool(cfg["starry"]) else 0.0)
	_sky_mat.set_shader_parameter("aurora_strength", float(cfg["aurora_strength"]))

	var is_gl := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var sun_mul := (0.86 if cid == 2 else 0.72) if is_gl else 1.0
	var amb_mul := (0.88 if cid == 2 else 0.76) if is_gl else 1.0

	env.ambient_light_color = cfg["ambient_color"]
	env.ambient_light_energy = float(cfg["ambient_energy"]) * amb_mul
	env.fog_light_color = cfg["fog_color"]

	_sun_light.light_color = cfg["sun_color"]
	_sun_light.light_energy = float(cfg["sun_energy"]) * sun_mul
	_fill_light.light_color = cfg["fill_color"]
	_fill_light.light_energy = float(cfg["fill_energy"]) * amb_mul

	_cloud_mat_normal.set_shader_parameter("top_color", cfg["cloud_top"])
	_cloud_mat_normal.set_shader_parameter("mid_color", cfg["cloud_mid"])
	_cloud_mat_normal.set_shader_parameter("shadow_color", cfg["cloud_shadow"])
	_cloud_mat_normal.set_shader_parameter("rim_color", cfg["cloud_rim"])
	_cloud_mat_normal.set_shader_parameter("fog_color", cfg["fog_color"])
	_cloud_mat_normal.set_shader_parameter("sun_dir", sun_to_sky)
	_cloud_mat_normal.set_shader_parameter("rim_strength", 0.36 if cid != 2 else 0.44)
	_cloud_mat_boost.set_shader_parameter("fog_color", cfg["fog_color"])
	_cloud_mat_boost.set_shader_parameter("sun_dir", sun_to_sky)

	var smat := _cloud_sea.material_override as ShaderMaterial
	smat.set_shader_parameter("color_light", cfg["sea_light"])
	smat.set_shader_parameter("color_shadow", cfg["sea_shadow"])
	smat.set_shader_parameter("color_horizon", cfg["sea_horizon"])
	smat.set_shader_parameter("color_highlight", cfg["sea_highlight"])


func _apply_cloud_shader(node: Node, is_boost: bool = false) -> void:
	"""Apply ultra-fast vertex-lit stylized cloud shader to cloud surfaces."""
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if not is_boost:
			mi.material_override = _cloud_mat_normal
		elif mi.mesh:
			for s_idx in range(mi.mesh.get_surface_count()):
				var sm := mi.mesh.surface_get_material(s_idx)
				if sm != null and (sm.resource_name.contains("WorldPal") or s_idx == 0):
					mi.set_surface_override_material(s_idx, _cloud_mat_boost)
	for c in node.get_children():
		_apply_cloud_shader(c, is_boost)


func _apply_podium_cloud_shader(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for s_idx in range(mi.mesh.get_surface_count()):
				var sm := mi.mesh.surface_get_material(s_idx)
				if sm != null and sm.resource_name.contains("WorldPal"):
					mi.set_surface_override_material(s_idx, _cloud_mat_normal)
	for c in node.get_children():
		_apply_podium_cloud_shader(c)


func clear_course() -> void:
	clouds.clear()
	rings.clear()
	stars.clear()
	_bobbing_props.clear()
	_sky_rainbows.clear()
	finish_arch_node = null
	podium_stand_node = null
	start_cloud_node = null
	finish_cloud_node = null
	for c in _track_root.get_children():
		_track_root.remove_child(c)
		c.queue_free()
	for d in _decor_root.get_children():
		_decor_root.remove_child(d)
		d.queue_free()


func build_course(cid: int) -> void:
	course_id = clampi(cid, 0, GameData.COURSES.size() - 1)
	clear_course()
	apply_sky_theme(course_id)
	_build_spline(course_id)
	_spawn_start_and_finish()
	_populate_clouds_rings_and_stars(course_id)
	_spawn_parallax_clouds(course_id)
	_spawn_sky_landmarks(course_id)


func _build_spline(cid: int) -> void:
	curve = Curve3D.new()
	curve.bake_interval = 3.5

	var pts: Array[Vector3] = []
	if cid == 0:
		pts = [
			Vector3(0, 22, 0), Vector3(0, 22, -90), Vector3(38, 18, -200),
			Vector3(96, 10, -320), Vector3(115, 22, -455), Vector3(56, 30, -590),
			Vector3(-32, 24, -715), Vector3(-92, 12, -845), Vector3(-68, 20, -985),
			Vector3(16, 26, -1125), Vector3(48, 18, -1265), Vector3(12, 22, -1410),
			Vector3(0, 24, -1520),
		]
	elif cid == 1:
		pts = [
			Vector3(0, 26, 0), Vector3(0, 25, -85), Vector3(-48, 19, -195),
			Vector3(-120, 8, -320), Vector3(-102, 24, -460), Vector3(-12, 34, -590),
			Vector3(92, 26, -715), Vector3(145, 10, -855), Vector3(110, 22, -1005),
			Vector3(24, 30, -1145), Vector3(-54, 18, -1290), Vector3(-24, 24, -1435),
			Vector3(0, 26, -1555),
		]
	else:
		pts = [
			Vector3(0, 32, 0), Vector3(0, 30, -90), Vector3(55, 16, -210),
			Vector3(128, 6, -340), Vector3(90, 28, -480), Vector3(-16, 36, -610),
			Vector3(-118, 20, -745), Vector3(-135, 8, -895), Vector3(-52, 26, -1040),
			Vector3(52, 34, -1175), Vector3(106, 16, -1320), Vector3(42, 24, -1465),
			Vector3(0, 28, -1590),
		]

	for i in range(pts.size()):
		var p := pts[i]
		var prev_p := pts[maxi(i - 1, 0)]
		var next_p := pts[mini(i + 1, pts.size() - 1)]
		var tang := (next_p - prev_p) * 0.28
		curve.add_point(p, -tang if i > 0 else Vector3.ZERO, tang if i < pts.size() - 1 else Vector3.ZERO)

	track_length = curve.get_baked_length()
	var min_y := 999.0
	for p in pts:
		min_y = minf(min_y, p.y)
	_cloud_sea.position.y = min_y - 48.0


func sample_frame(dist: float) -> Dictionary:
	var d := clampf(dist, 0.0, track_length)
	var pos := curve.sample_baked(d)
	var d_next := minf(d + 2.5, track_length)
	var d_prev := maxf(d - 2.5, 0.0)
	var fwd := (curve.sample_baked(d_next) - curve.sample_baked(d_prev))
	fwd = fwd.normalized() if fwd.length_squared() > 0.0001 else Vector3.FORWARD
	var right := fwd.cross(Vector3.UP)
	right = right.normalized() if right.length_squared() > 0.0001 else Vector3.RIGHT
	var up := right.cross(fwd).normalized()
	return {"pos": pos, "forward": fwd, "right": right, "up": up}


func track_to_world(dist: float, lateral: float, altitude: float) -> Vector3:
	var f := sample_frame(dist)
	return (f["pos"] as Vector3) + (f["right"] as Vector3) * lateral + Vector3.UP * altitude


func track_basis(dist: float) -> Basis:
	var f := sample_frame(dist)
	return Basis(f["right"] as Vector3, f["up"] as Vector3, -(f["forward"] as Vector3)).orthonormalized()


func _spawn_start_and_finish() -> void:
	start_cloud_node = _scn_cloud_wide.instantiate() as Node3D
	start_cloud_node.position = track_to_world(8.0, 0.0, -1.2)
	start_cloud_node.basis = track_basis(8.0)
	start_cloud_node.scale = Vector3(1.15, 1.0, 1.15)
	_apply_cloud_shader(start_cloud_node, false)
	_disable_shadows_recursive(start_cloud_node)
	_track_root.add_child(start_cloud_node)

	var fin_d := track_length - 28.0
	finish_cloud_node = _scn_cloud_wide.instantiate() as Node3D
	finish_cloud_node.position = track_to_world(fin_d + 16.0, 0.0, -1.2)
	finish_cloud_node.basis = track_basis(fin_d)
	finish_cloud_node.scale = Vector3(1.75, 1.1, 1.75)
	_apply_cloud_shader(finish_cloud_node, false)
	_disable_shadows_recursive(finish_cloud_node)
	_track_root.add_child(finish_cloud_node)

	finish_arch_node = _scn_finish_arch.instantiate() as Node3D
	finish_arch_node.position = track_to_world(fin_d, 0.0, -2.0)
	finish_arch_node.basis = track_basis(fin_d)
	finish_arch_node.scale = Vector3(1.25, 1.25, 1.25)
	_disable_shadows_recursive(finish_arch_node)
	_track_root.add_child(finish_arch_node)

	podium_stand_node = _scn_podium_stand.instantiate() as Node3D
	podium_stand_node.position = track_to_world(fin_d + 16.0, 0.0, -1.15)
	podium_stand_node.basis = track_basis(fin_d + 16.0)
	podium_stand_node.scale = Vector3(1.05, 1.05, 1.05)
	podium_stand_node.visible = false
	_apply_podium_cloud_shader(podium_stand_node)
	_disable_shadows_recursive(podium_stand_node)
	_track_root.add_child(podium_stand_node)


func _populate_clouds_rings_and_stars(cid: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4201 + cid * 777

	var finish_d := track_length - 48.0
	var d := 52.0
	var step_idx := 0

	var boost_mod := 4 if cid == 2 else 5
	var rb_mod := 4 if cid == 1 else 5

	while d < finish_d:
		var is_boost := (step_idx > 1 and step_idx % boost_mod == 2)
		var wave_lat := sin(float(step_idx) * 0.85 + float(cid) * 1.3) * 6.0
		var cloud_alt := -2.0 + sin(float(step_idx) * 0.62) * 2.0
		var c_scale := 1.18 if is_boost else rng.randf_range(1.04, 1.26)

		_add_cloud(d, wave_lat, cloud_alt, c_scale, is_boost)

		if step_idx % 2 == 0 and d < finish_d - 32.0:
			_add_star_pickup(d + 2.0, wave_lat, cloud_alt + 2.4)
			_add_star_pickup(d + 14.0, wave_lat * 0.72, cloud_alt + 3.5)

		if step_idx % 4 == 1 and d < finish_d - 60.0:
			var alt_lat := clampf(-wave_lat * 0.82 + (3.2 if wave_lat <= 0.0 else -3.2), -9.2, 9.2)
			_add_cloud(d + 10.0, alt_lat, cloud_alt + 2.1, 1.02, false)
			_add_star_pickup(d + 10.0, alt_lat, cloud_alt + 4.5)

		d += 39.0 if not is_boost else 47.0
		step_idx += 1

	var rd := 76.0
	var r_idx := 0
	while rd < finish_d - 24.0:
		var is_chain := (r_idx % 4 == 0 and rd < finish_d - 110.0)
		var base_lat := sin(float(r_idx) * 0.95 + float(cid) * 1.9) * 5.6
		var base_alt := 2.7 + sin(float(r_idx) * 0.72) * 2.1

		if is_chain:
			for k in range(3):
				var k_lat := clampf(base_lat + float(k - 1) * 2.3 * (1.0 if r_idx % 2 == 0 else -1.0), -8.2, 8.2)
				var k_alt := base_alt + float(k) * 0.80
				_add_ring(rd + float(k) * 26.0, k_lat, k_alt, k == 2)
			rd += 108.0
		else:
			var is_rb := (r_idx % rb_mod == 3)
			_add_ring(rd, base_lat, base_alt + (1.3 if is_rb else 0.0), is_rb)
			rd += 44.0
		r_idx += 1

	var fin_line := track_length - 28.0
	_add_ring(fin_line - 92.0, -2.5, 2.8, false)
	_add_ring(fin_line - 64.0,  2.5, 3.4, false)
	_add_ring(fin_line - 36.0,  0.0, 3.6, true)


func _add_cloud(dist: float, lateral: float, altitude: float, sc: float, is_boost: bool) -> void:
	var inst := (_scn_cloud_boost if is_boost else _scn_cloud_platform).instantiate() as Node3D
	var wpos := track_to_world(dist, lateral, altitude)
	inst.position = wpos
	inst.basis = track_basis(dist)
	inst.scale = Vector3(sc, sc, sc)
	_apply_cloud_shader(inst, is_boost)
	_disable_shadows_recursive(inst)
	_track_root.add_child(inst)

	var item := CloudItem.new()
	item.node = inst
	item.base_pos = wpos
	item.progress = dist
	item.lateral = lateral
	item.altitude = altitude
	item.radius = 4.7 * sc
	item.is_boost = is_boost
	item.bounce_t = 0.0
	item.orig_scale = Vector3(sc, sc, sc)
	item.phase = dist * 0.07
	clouds.append(item)


func _add_ring(dist: float, lateral: float, altitude: float, is_rainbow: bool) -> void:
	var inst := (_scn_ring_rainbow if is_rainbow else _scn_ring_gold).instantiate() as Node3D
	var wpos := track_to_world(dist, lateral, altitude)
	inst.position = wpos
	inst.basis = track_basis(dist)
	var sc := 1.08 if is_rainbow else 1.05
	inst.scale = Vector3(sc, sc, sc)
	_disable_shadows_recursive(inst)
	_track_root.add_child(inst)

	var disc := MeshInstance3D.new()
	var quad := QuadMesh.new()
	var qsize := 7.0 if is_rainbow else 6.0
	quad.size = Vector2(qsize, qsize)
	disc.mesh = quad
	var pmat := ShaderMaterial.new()
	pmat.shader = _ring_portal_shader
	pmat.set_shader_parameter("is_rainbow", 1.0 if is_rainbow else 0.0)
	pmat.set_shader_parameter("core_color", Color(1.0, 0.88, 0.32, 0.38))
	pmat.set_shader_parameter("pulse_boost", 0.0)
	disc.material_override = pmat
	disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	inst.add_child(disc)

	var item := RingItem.new()
	item.node = inst
	item.portal_mat = pmat
	item.pos = wpos
	item.base_pos = wpos
	item.progress = dist
	item.lateral = lateral
	item.altitude = altitude
	item.radius = 4.5 if is_rainbow else 4.0
	item.is_rainbow = is_rainbow
	item.passed_player = false
	item.passed_ai = false
	item.pulse_t = 0.0
	item.phase = dist * 0.09
	rings.append(item)


func _add_star_pickup(dist: float, lateral: float, altitude: float) -> void:
	var inst := _scn_star_collectible.instantiate() as Node3D
	var wpos := track_to_world(dist, lateral, altitude)
	inst.position = wpos
	inst.scale = Vector3(1.18, 1.18, 1.18)
	_disable_shadows_recursive(inst)
	_track_root.add_child(inst)

	var item := StarItem.new()
	item.node = inst
	item.base_pos = wpos
	item.progress = dist
	item.lateral = lateral
	item.altitude = altitude
	item.collected = false
	item.phase = dist * 0.13
	stars.append(item)


func _disable_shadows_recursive(node: Node) -> void:
	if node is GeometryInstance3D:
		(node as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in node.get_children():
		_disable_shadows_recursive(c)


func _extract_first_mesh(scn: PackedScene) -> Mesh:
	var tmp := scn.instantiate()
	var found := _find_mesh_recursive(tmp)
	tmp.free()
	return found


func _find_mesh_recursive(node: Node) -> Mesh:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		return (node as MeshInstance3D).mesh
	for c in node.get_children():
		var m := _find_mesh_recursive(c)
		if m != null:
			return m
	return null


func _is_clear_of_corridor(world_pos: Vector3, min_clearance: float) -> bool:
	var closest := curve.get_closest_point(world_pos)
	var dx := world_pos.x - closest.x
	var dz := world_pos.z - closest.z
	var dy := world_pos.y - closest.y
	return (dx * dx + dz * dz) > (min_clearance * min_clearance) or absf(dy) > 18.0


func _spawn_parallax_clouds(cid: int) -> void:
	if not _cached_puff_mesh:
		return
	var target_count := 108 if GameData.is_mobile_device() else 190
	var transforms: Array[Transform3D] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 9001 + cid * 313

	var attempts := 0
	while transforms.size() < target_count and attempts < target_count * 4:
		attempts += 1
		var d := rng.randf_range(-20.0, track_length + 90.0)
		var side := -1.0 if (attempts % 2 == 0) else 1.0
		var is_near := (attempts % 3 != 0)
		var lat := side * (rng.randf_range(29.0, 48.0) if is_near else rng.randf_range(52.0, 118.0))
		var alt := rng.randf_range(-16.0, 22.0) if is_near else rng.randf_range(-28.0, 46.0)
		var pos := track_to_world(d, lat, alt)
		var sc := rng.randf_range(1.6, 3.2) if is_near else rng.randf_range(4.8, 11.5)
		var required_clear := 21.0 + sc * 2.4
		if not _is_clear_of_corridor(pos, required_clear):
			continue
		var b := Basis.from_euler(Vector3(rng.randf_range(-0.08, 0.08), rng.randf_range(0.0, TAU), rng.randf_range(-0.08, 0.08))).scaled(Vector3(sc * rng.randf_range(0.9, 1.3), sc * rng.randf_range(0.75, 1.05), sc))
		transforms.append(Transform3D(b, pos))

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _cached_puff_mesh
	mm.instance_count = transforms.size()
	for i in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])

	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = _cloud_mat_normal
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_decor_root.add_child(mmi)


func _spawn_sky_landmarks(cid: int) -> void:
	var cfg: Dictionary = GameData.COURSES[cid]

	var castle := _scn_cloud_castle.instantiate() as Node3D
	var c_side := -1.0 if cid == 1 else 1.0
	castle.position = track_to_world(track_length * 0.80, 88.0 * c_side, 30.0)
	castle.basis = track_basis(track_length * 0.80).rotated(Vector3.UP, 0.55 * c_side)
	castle.scale = Vector3(2.9, 2.9, 2.9)
	_disable_shadows_recursive(castle)
	_decor_root.add_child(castle)

	var balloon_spots := [
		[0.14,  30.0, 12.0, 1.75],
		[0.32, -34.0, 16.0, 1.95],
		[0.52,  36.0, 18.0, 1.85],
		[0.68, -30.0, 14.0, 2.00],
		[0.86,  28.0, 15.0, 1.80],
	]
	for bi in range(balloon_spots.size()):
		var bs: Array = balloon_spots[bi]
		var bal := _scn_sky_balloon.instantiate() as Node3D
		var b_d := track_length * float(bs[0])
		var b_pos := track_to_world(b_d, float(bs[1]) * (-1.0 if cid == 1 else 1.0), float(bs[2]))
		bal.position = b_pos
		bal.scale = Vector3(float(bs[3]), float(bs[3]), float(bs[3]))
		_disable_shadows_recursive(bal)
		_decor_root.add_child(bal)
		var bp := BobItem.new()
		bp.node = bal
		bp.base_pos = b_pos
		bp.progress = b_d
		bp.phase = float(bi) * 1.35
		bp.amp = 1.6
		bp.spin = 0.25
		_bobbing_props.append(bp)

	if bool(cfg["starry"]):
		var moon := _scn_crescent_moon.instantiate() as Node3D
		moon.position = track_to_world(track_length * 0.62, -130.0, 115.0)
		moon.basis = track_basis(track_length * 0.62)
		moon.scale = Vector3(2.3, 2.3, 2.3)
		_disable_shadows_recursive(moon)
		_decor_root.add_child(moon)

		if _cached_star_mesh:
			var count := 88 if GameData.is_mobile_device() else 140
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = _cached_star_mesh
			mm.instance_count = count
			var rng := RandomNumberGenerator.new()
			rng.seed = 2026
			for i in range(count):
				var d := rng.randf_range(-40.0, track_length + 140.0)
				var ang := rng.randf_range(-0.15, PI + 0.15)
				var dist_r := rng.randf_range(46.0, 142.0)
				var pos := track_to_world(d, cos(ang) * dist_r, absf(sin(ang)) * dist_r * 0.70 + 16.0)
				var sc := rng.randf_range(1.2, 3.6)
				var b := Basis.from_euler(Vector3(0.0, rng.randf_range(0.0, TAU), rng.randf_range(-0.4, 0.4))).scaled(Vector3(sc, sc, sc))
				mm.set_instance_transform(i, Transform3D(b, pos))
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_decor_root.add_child(mmi)
	else:
		var rb_fracs := [0.42] if cid == 0 else [0.32, 0.64]
		for rf in rb_fracs:
			var rb := _scn_sky_rainbow.instantiate() as Node3D
			var d_rb := track_length * float(rf)
			rb.position = track_to_world(d_rb, 0.0, -14.0)
			rb.basis = track_basis(d_rb)
			rb.scale = Vector3(1.14, 1.14, 1.14)
			_disable_shadows_recursive(rb)
			_decor_root.add_child(rb)
			_sky_rainbows.append([rb, d_rb])


func animate_cloud_bounce(idx: int) -> void:
	if idx >= 0 and idx < clouds.size():
		clouds[idx].bounce_t = 1.0


func trigger_ring_flash(idx: int, is_player: bool) -> void:
	if idx < 0 or idx >= rings.size():
		return
	var r := rings[idx]
	if is_player:
		r.passed_player = true
	else:
		r.passed_ai = true
	r.pulse_t = 1.0


func collect_star(idx: int) -> void:
	if idx < 0 or idx >= stars.size():
		return
	var s := stars[idx]
	s.collected = true
	s.node.visible = false


func reset_collectibles_and_rings() -> void:
	for r in rings:
		r.passed_player = false
		r.passed_ai = false
		r.pulse_t = 0.0
		if r.portal_mat:
			r.portal_mat.set_shader_parameter("pulse_boost", 0.0)
	for s in stars:
		s.collected = false
		s.node.position = s.base_pos
		s.node.scale = Vector3(1.18, 1.18, 1.18)
		s.node.visible = true
	if podium_stand_node:
		podium_stand_node.visible = false


func update_animations(delta: float, elapsed: float, focus_progress: float = 0.0, cull_enabled: bool = false, cam_pos: Vector3 = Vector3.INF) -> void:
	var is_mob := GameData.is_mobile_device()
	var min_vis := focus_progress - (24.0 if is_mob else 38.0)
	var max_vis := focus_progress + (255.0 if is_mob else 330.0)
	var max_star_vis := focus_progress + (175.0 if is_mob else 235.0)
	var check_cam := cam_pos.x < 1e20

	for c in clouds:
		var in_win := (not cull_enabled) or (c.progress >= min_vis and c.progress <= max_vis)
		# Zero-discard CPU camera clearance: if a passed/nearby cloud is right in the camera lens, hide cleanly!
		if in_win and check_cam and absf(c.progress - focus_progress) < 16.0:
			var cam_d2 := cam_pos.distance_squared_to(c.base_pos)
			if cam_d2 < (c.radius * c.radius * 1.45):
				in_win = false
		if c.node.visible != in_win:
			c.node.visible = in_win
		if not in_win:
			continue
		var bob := sin(elapsed * 1.65 + c.phase) * 0.24
		if c.bounce_t > 0.0:
			c.bounce_t = maxf(0.0, c.bounce_t - delta * 2.8)
			var bt := c.bounce_t
			var spring := sin(bt * PI * 2.5) * bt
			c.node.scale = Vector3(c.orig_scale.x * (1.0 + 0.24 * spring), c.orig_scale.y * (1.0 - 0.34 * spring), c.orig_scale.z * (1.0 + 0.24 * spring))
			c.node.position = Vector3(c.base_pos.x, c.base_pos.y + bob - 0.65 * bt * (1.0 - bt) * 4.0, c.base_pos.z)
		else:
			c.node.position = Vector3(c.base_pos.x, c.base_pos.y + bob, c.base_pos.z)

	for r in rings:
		var in_win := (not cull_enabled) or (r.progress >= min_vis and r.progress <= max_vis)
		if r.node.visible != in_win:
			r.node.visible = in_win
		if not in_win:
			continue
		r.node.position = Vector3(r.base_pos.x, r.base_pos.y + sin(elapsed * 1.8 + r.phase) * 0.16, r.base_pos.z)
		if r.pulse_t > 0.0:
			r.pulse_t = maxf(0.0, r.pulse_t - delta * 2.2)
			var base_s := 1.08 if r.is_rainbow else 1.05
			var s_pop := base_s * (1.0 + 0.24 * sin(r.pulse_t * PI))
			r.node.scale = Vector3(s_pop, s_pop, s_pop)
			if r.portal_mat:
				r.portal_mat.set_shader_parameter("pulse_boost", r.pulse_t)

	for s in stars:
		if s.collected:
			if s.node.visible:
				s.node.visible = false
			continue
		var in_win := (not cull_enabled) or (s.progress >= min_vis and s.progress <= max_star_vis)
		if s.node.visible != in_win:
			s.node.visible = in_win
		if not in_win:
			continue
		s.node.rotation.y = elapsed * 2.8 + s.phase
		s.node.position.y = s.base_pos.y + sin(elapsed * 3.1 + s.phase) * 0.35

	for bp in _bobbing_props:
		var bp_vis := (not cull_enabled) or (bp.progress >= focus_progress - 75.0 and bp.progress <= focus_progress + 420.0)
		if bp.node.visible != bp_vis:
			bp.node.visible = bp_vis
		if not bp_vis:
			continue
		bp.node.position.y = bp.base_pos.y + sin(elapsed * 0.9 + bp.phase) * bp.amp
		bp.node.rotation.y += delta * bp.spin

	# Distance-cull distant start/finish structures & giant sky rainbows during mid-race!
	if cull_enabled:
		if start_cloud_node:
			var sc_vis := focus_progress < 130.0
			if start_cloud_node.visible != sc_vis:
				start_cloud_node.visible = sc_vis
		var fin_vis := focus_progress > track_length - 440.0
		if finish_cloud_node and finish_cloud_node.visible != fin_vis:
			finish_cloud_node.visible = fin_vis
		if finish_arch_node and finish_arch_node.visible != fin_vis:
			finish_arch_node.visible = fin_vis
		for sr in _sky_rainbows:
			var sr_node: Node3D = sr[0]
			var sr_prog: float = sr[1]
			var sr_vis := sr_prog >= focus_progress - 120.0 and sr_prog <= focus_progress + 680.0
			if sr_node.visible != sr_vis:
				sr_node.visible = sr_vis
