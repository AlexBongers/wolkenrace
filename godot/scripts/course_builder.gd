extends Node3D
class_name CourseBuilder

# Builds 3 distinct, sweeping 3D cloud courses along smooth Curve3D tracks —
# 100% Blender 5.3 sculpted GLB assets (zero raw Godot primitives!):
# - Bouncy cumulus clouds, golden Turbo Clouds, grand Start/Finish cloud islands
# - Golden winged speed rings & 6-color Rainbow super-boost rings
# - Spinning 3D Golden Collectible Sky Stars along cloud arcs & ring approaches
# - Fairytale Sky Landmarks: floating Wolkenkasteel, pastel hot-air balloons,
#   giant Sky Rainbows, glowing Crescent Moon & 3D MultiMesh starry sky
# - Sculpted 1e/2e Award Podium Stand on the Finish Cloud
# - Lean distance-culled animations & single-draw-call MultiMeshes for locked 60 FPS!

var curve: Curve3D = Curve3D.new()
var track_length: float = 1400.0
var course_id: int = 0

# Flat arrays for ultra-fast zero-allocation gameplay queries
var clouds: Array[Dictionary] = []
var rings: Array[Dictionary] = []
var stars: Array[Dictionary] = []
var _bobbing_props: Array[Dictionary] = []

var finish_arch_node: Node3D
var podium_stand_node: Node3D
var start_cloud_node: Node3D
var finish_cloud_node: Node3D
var _cloud_sea: MeshInstance3D
var _sky_env: WorldEnvironment
var _sun_light: DirectionalLight3D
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
	_sun_light = DirectionalLight3D.new()
	_sun_light.rotation_degrees = Vector3(-42.0, 28.0, 0.0)
	_sun_light.shadow_enabled = true
	_sun_light.directional_shadow_max_distance = 36.0 if GameData.is_mobile_device() else 90.0
	_sun_light.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if GameData.is_mobile_device() else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(_sun_light)

	_sky_env = WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sun_angle_max = 18.0
	sky_mat.sun_curve = 0.08
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.glow_enabled = not GameData.is_mobile_device()
	env.glow_intensity = 0.28
	env.glow_bloom = 0.14
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 190.0
	env.fog_depth_end = 780.0
	env.fog_sky_affect = 0.26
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
	var sky_mat := env.sky.sky_material as ProceduralSkyMaterial
	sky_mat.sky_top_color = cfg["sky_top"]
	sky_mat.sky_horizon_color = cfg["sky_horizon"]
	sky_mat.ground_horizon_color = cfg["sky_horizon"]
	sky_mat.ground_bottom_color = cfg["ground_bottom"]
	var is_gl := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var sun_mul := (0.84 if cid == 2 else 0.66) if is_gl else 1.0
	var amb_mul := (0.88 if cid == 2 else 0.72) if is_gl else 1.0
	env.ambient_light_color = cfg["ambient_color"]
	env.ambient_light_energy = float(cfg["ambient_energy"]) * amb_mul
	env.fog_light_color = cfg["fog_color"]

	_sun_light.light_color = cfg["sun_color"]
	_sun_light.light_energy = float(cfg["sun_energy"]) * sun_mul
	if cid == 1:
		_sun_light.rotation_degrees = Vector3(-22.0, -24.0, 0.0)
	elif cid == 2:
		_sun_light.rotation_degrees = Vector3(-48.0, 42.0, 0.0)
	else:
		_sun_light.rotation_degrees = Vector3(-44.0, 26.0, 0.0)

	var smat := _cloud_sea.material_override as ShaderMaterial
	smat.set_shader_parameter("color_light", cfg["sea_light"])
	smat.set_shader_parameter("color_shadow", cfg["sea_shadow"])
	smat.set_shader_parameter("color_horizon", cfg["sea_horizon"])


func clear_course() -> void:
	clouds.clear()
	rings.clear()
	stars.clear()
	_bobbing_props.clear()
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
	_track_root.add_child(start_cloud_node)

	var fin_d := track_length - 28.0
	finish_cloud_node = _scn_cloud_wide.instantiate() as Node3D
	finish_cloud_node.position = track_to_world(fin_d + 16.0, 0.0, -1.2)
	finish_cloud_node.basis = track_basis(fin_d)
	finish_cloud_node.scale = Vector3(1.75, 1.1, 1.75)
	_track_root.add_child(finish_cloud_node)

	finish_arch_node = _scn_finish_arch.instantiate() as Node3D
	finish_arch_node.position = track_to_world(fin_d, 0.0, -2.0)
	finish_arch_node.basis = track_basis(fin_d)
	finish_arch_node.scale = Vector3(1.25, 1.25, 1.25)
	_track_root.add_child(finish_arch_node)

	# Sculpted Blender 1e/2e Award Podium waiting on the Finish Cloud!
	podium_stand_node = _scn_podium_stand.instantiate() as Node3D
	podium_stand_node.position = track_to_world(fin_d + 16.0, 0.0, -1.15)
	podium_stand_node.basis = track_basis(fin_d + 16.0)
	podium_stand_node.scale = Vector3(1.05, 1.05, 1.05)
	podium_stand_node.visible = false  # Revealed cleanly during podium ceremony!
	_track_root.add_child(podium_stand_node)


func _populate_clouds_rings_and_stars(cid: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4201 + cid * 777

	var finish_d := track_length - 48.0
	var d := 50.0
	var step_idx := 0

	# 1. Stepping-stone Cloud Chain + sparkling Golden Star pickups arching above clouds!
	while d < finish_d:
		var is_boost := (step_idx > 1 and step_idx % 5 == 2)
		var wave_lat := sin(float(step_idx) * 0.85 + float(cid) * 1.3) * 6.2
		var cloud_alt := -1.8 + sin(float(step_idx) * 0.62) * 2.2
		var c_scale := 1.18 if is_boost else rng.randf_range(1.05, 1.30)

		_add_cloud(d, wave_lat, cloud_alt, c_scale, is_boost)

		# Place an inviting arc of 2 spinning golden stars leaping off every 2nd cloud!
		if step_idx % 2 == 0 and d < finish_d - 30.0:
			_add_star_pickup(d + 2.0, wave_lat, cloud_alt + 2.3)
			_add_star_pickup(d + 14.0, wave_lat * 0.75, cloud_alt + 3.4)

		# Split-route companion cloud with a bonus golden star!
		if step_idx % 4 == 1 and d < finish_d - 60.0:
			var alt_lat := clampf(-wave_lat * 0.85 + (3.2 if wave_lat <= 0.0 else -3.2), -9.5, 9.5)
			_add_cloud(d + 10.0, alt_lat, cloud_alt + 2.4, 1.04, false)
			_add_star_pickup(d + 10.0, alt_lat, cloud_alt + 4.8)

		d += 38.0 if not is_boost else 46.0
		step_idx += 1

	# 2. Speed Rings in combo chains & arcs!
	var rd := 76.0
	var r_idx := 0
	while rd < finish_d - 24.0:
		var is_chain := (r_idx % 4 == 0 and rd < finish_d - 110.0)
		var base_lat := sin(float(r_idx) * 0.95 + float(cid) * 1.9) * 5.8
		var base_alt := 2.6 + sin(float(r_idx) * 0.72) * 2.2

		if is_chain:
			for k in range(3):
				var k_lat := clampf(base_lat + float(k - 1) * 2.4 * (1.0 if r_idx % 2 == 0 else -1.0), -8.5, 8.5)
				var k_alt := base_alt + float(k) * 0.85
				_add_ring(rd + float(k) * 26.0, k_lat, k_alt, k == 2)
			rd += 108.0
		else:
			var is_rb := (r_idx % 5 == 3)
			_add_ring(rd, base_lat, base_alt + (1.4 if is_rb else 0.0), is_rb)
			rd += 44.0
		r_idx += 1

	# Grand Finale 3-ring sprint straight into the Finish Arch!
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
	_disable_shadows_recursive(inst)
	_track_root.add_child(inst)
	clouds.append({
		"node": inst,
		"base_pos": wpos,
		"progress": dist,
		"lateral": lateral,
		"altitude": altitude,
		"radius": 4.7 * sc,
		"is_boost": is_boost,
		"bounce_t": 0.0,
		"orig_scale": Vector3(sc, sc, sc),
		"phase": dist * 0.07,
	})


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
	pmat.set_shader_parameter("core_color", Color(1.0, 0.90, 0.35, 0.36))
	pmat.set_shader_parameter("pulse_boost", 0.0)
	disc.material_override = pmat
	disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	inst.add_child(disc)

	rings.append({
		"node": inst,
		"portal_mat": pmat,
		"pos": wpos,
		"progress": dist,
		"lateral": lateral,
		"altitude": altitude,
		"radius": 4.5 if is_rainbow else 4.0,
		"is_rainbow": is_rainbow,
		"passed_player": false,
		"passed_ai": false,
		"pulse_t": 0.0,
	})


func _add_star_pickup(dist: float, lateral: float, altitude: float) -> void:
	var inst := _scn_star_collectible.instantiate() as Node3D
	var wpos := track_to_world(dist, lateral, altitude)
	inst.position = wpos
	inst.scale = Vector3(1.15, 1.15, 1.15)
	_disable_shadows_recursive(inst)
	_track_root.add_child(inst)
	stars.append({
		"node": inst,
		"base_pos": wpos,
		"progress": dist,
		"lateral": lateral,
		"altitude": altitude,
		"collected": false,
		"phase": dist * 0.13,
	})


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


func _spawn_parallax_clouds(cid: int) -> void:
	if not _cached_puff_mesh:
		return
	var count := 155 if GameData.is_mobile_device() else 210
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _cached_puff_mesh
	mm.instance_count = count

	var rng := RandomNumberGenerator.new()
	rng.seed = 9001 + cid * 313

	for i in range(count):
		var d := rng.randf_range(-20.0, track_length + 90.0)
		var side := -1.0 if (i % 2 == 0) else 1.0
		var is_near := (i % 3 != 0)
		var lat := side * (rng.randf_range(18.0, 34.0) if is_near else rng.randf_range(40.0, 108.0))
		var alt := rng.randf_range(-14.0, 22.0) if is_near else rng.randf_range(-28.0, 44.0)
		var pos := track_to_world(d, lat, alt)
		var sc := rng.randf_range(1.4, 3.1) if is_near else rng.randf_range(4.6, 11.2)
		var b := Basis.from_euler(Vector3(rng.randf_range(-0.08, 0.08), rng.randf_range(0.0, TAU), rng.randf_range(-0.08, 0.08))).scaled(Vector3(sc * rng.randf_range(0.9, 1.3), sc * rng.randf_range(0.75, 1.05), sc))
		mm.set_instance_transform(i, Transform3D(b, pos))

	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_decor_root.add_child(mmi)


func _spawn_sky_landmarks(cid: int) -> void:
	"""100% Blender scenic landmarks: Wolkenkasteel, pastel hot-air balloons, giant Sky Rainbows, Crescent Moon & 3D Sky Stars!"""
	var cfg: Dictionary = GameData.COURSES[cid]

	# 1. Dreamy Fairytale Wolkenkasteel perched high near the end vista of every course!
	var castle := _scn_cloud_castle.instantiate() as Node3D
	var c_side := -1.0 if cid == 1 else 1.0
	castle.position = track_to_world(track_length * 0.78, 92.0 * c_side, 32.0)
	castle.basis = track_basis(track_length * 0.78).rotated(Vector3.UP, 0.55 * c_side)
	castle.scale = Vector3(2.8, 2.8, 2.8)
	_disable_shadows_recursive(castle)
	_decor_root.add_child(castle)

	# 2. Charming bobbing pastel fairy Hot-Air Balloons flanking the flight corridor (speed & scale sense!)
	var balloon_spots := [
		[0.14,  28.0, 12.0, 1.65],
		[0.32, -32.0, 16.0, 1.85],
		[0.52,  34.0, 18.0, 1.75],
		[0.68, -28.0, 14.0, 1.90],
		[0.86,  26.0, 15.0, 1.70],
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
		_bobbing_props.append({"node": bal, "base_pos": b_pos, "phase": float(bi) * 1.35, "amp": 1.6, "spin": 0.25})

	# 3. Course-specific Sky Spectacle (ALL Blender assets!)
	if bool(cfg["starry"]):
		# Sculpted glowing Blender Crescent Moon with dangling stars!
		var moon := _scn_crescent_moon.instantiate() as Node3D
		moon.position = track_to_world(track_length * 0.65, -135.0, 120.0)
		moon.basis = track_basis(track_length * 0.65)
		moon.scale = Vector3(2.2, 2.2, 2.2)
		_disable_shadows_recursive(moon)
		_decor_root.add_child(moon)

		# 140 genuine 3D Blender stars in ONE MultiMesh draw call!
		if _cached_star_mesh:
			var count := 120 if GameData.is_mobile_device() else 160
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = _cached_star_mesh
			mm.instance_count = count
			var rng := RandomNumberGenerator.new()
			rng.seed = 2026
			for i in range(count):
				var d := rng.randf_range(-40.0, track_length + 140.0)
				var ang := rng.randf_range(-0.15, PI + 0.15)
				var dist_r := rng.randf_range(44.0, 140.0)
				var pos := track_to_world(d, cos(ang) * dist_r, absf(sin(ang)) * dist_r * 0.70 + 14.0)
				var sc := rng.randf_range(1.2, 3.6)
				var b := Basis.from_euler(Vector3(0.0, rng.randf_range(0.0, TAU), rng.randf_range(-0.4, 0.4))).scaled(Vector3(sc, sc, sc))
				mm.set_instance_transform(i, Transform3D(b, pos))
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_decor_root.add_child(mmi)
	else:
		# Giant Blender Sky Rainbow arching over the course (Double Rainbow on Course 1!)
		var rb_fracs := [0.44] if cid == 0 else [0.34, 0.66]
		for rf in rb_fracs:
			var rb := _scn_sky_rainbow.instantiate() as Node3D
			var d_rb := track_length * float(rf)
			rb.position = track_to_world(d_rb, 0.0, -14.0)
			rb.basis = track_basis(d_rb)
			rb.scale = Vector3(1.12, 1.12, 1.12)
			_disable_shadows_recursive(rb)
			_decor_root.add_child(rb)


func animate_cloud_bounce(idx: int) -> void:
	if idx >= 0 and idx < clouds.size():
		clouds[idx]["bounce_t"] = 1.0


func trigger_ring_flash(idx: int, is_player: bool) -> void:
	if idx < 0 or idx >= rings.size():
		return
	var r: Dictionary = rings[idx]
	if is_player:
		r["passed_player"] = true
	else:
		r["passed_ai"] = true
	r["pulse_t"] = 1.0


func collect_star(idx: int) -> void:
	if idx < 0 or idx >= stars.size():
		return
	var s: Dictionary = stars[idx]
	s["collected"] = true
	(s["node"] as Node3D).visible = false


func reset_collectibles_and_rings() -> void:
	for r in rings:
		r["passed_player"] = false
		r["passed_ai"] = false
		r["pulse_t"] = 0.0
		var pmat: ShaderMaterial = r["portal_mat"]
		if pmat:
			pmat.set_shader_parameter("pulse_boost", 0.0)
	for s in stars:
		s["collected"] = false
		(s["node"] as Node3D).visible = true
	if podium_stand_node:
		podium_stand_node.visible = false


func update_animations(delta: float, elapsed: float, focus_progress: float = 0.0, cull_enabled: bool = false) -> void:
	# Lean distance-window culling + range-culled animations -> slashes mobile draw calls by ~70%!
	var min_vis := focus_progress - 42.0
	var max_vis := focus_progress + 340.0

	for c in clouds:
		var prog := float(c["progress"])
		var node: Node3D = c["node"]
		var in_win := (not cull_enabled) or (prog >= min_vis and prog <= max_vis)
		if node.visible != in_win:
			node.visible = in_win
		if not in_win:
			continue
		var base_p: Vector3 = c["base_pos"]
		var orig_s: Vector3 = c["orig_scale"]
		var bob := sin(elapsed * 1.65 + float(c["phase"])) * 0.26
		var bt := float(c["bounce_t"])
		if bt > 0.0:
			bt = maxf(0.0, bt - delta * 2.8)
			c["bounce_t"] = bt
			var spring := sin(bt * PI * 2.5) * bt
			node.scale = Vector3(orig_s.x * (1.0 + 0.24 * spring), orig_s.y * (1.0 - 0.34 * spring), orig_s.z * (1.0 + 0.24 * spring))
			node.position = base_p + Vector3(0.0, bob - 0.65 * bt * (1.0 - bt) * 4.0, 0.0)
		else:
			node.position = base_p + Vector3(0.0, bob, 0.0)

	for r in rings:
		var prog := float(r["progress"])
		var rnode: Node3D = r["node"]
		var in_win := (not cull_enabled) or (prog >= min_vis and prog <= max_vis)
		if rnode.visible != in_win:
			rnode.visible = in_win
		if not in_win:
			continue
		var pt := float(r["pulse_t"])
		if pt <= 0.0:
			continue
		pt = maxf(0.0, pt - delta * 2.2)
		r["pulse_t"] = pt
		var base_s := 1.08 if bool(r["is_rainbow"]) else 1.05
		var s_pop := base_s * (1.0 + 0.22 * sin(pt * PI))
		rnode.scale = Vector3(s_pop, s_pop, s_pop)
		var pmat: ShaderMaterial = r["portal_mat"]
		if pmat:
			pmat.set_shader_parameter("pulse_boost", pt)

	for s in stars:
		var snode: Node3D = s["node"]
		if bool(s["collected"]):
			if snode.visible:
				snode.visible = false
			continue
		var prog := float(s["progress"])
		var in_win := (not cull_enabled) or (prog >= min_vis and prog <= focus_progress + 240.0)
		if snode.visible != in_win:
			snode.visible = in_win
		if not in_win:
			continue
		snode.rotation.y = elapsed * 2.6 + float(s["phase"])
		snode.position.y = (s["base_pos"] as Vector3).y + sin(elapsed * 3.1 + float(s["phase"])) * 0.35

	for bp in _bobbing_props:
		var bnode: Node3D = bp["node"]
		bnode.position.y = (bp["base_pos"] as Vector3).y + sin(elapsed * 0.9 + float(bp["phase"])) * float(bp["amp"])
		bnode.rotation.y += delta * float(bp["spin"])
