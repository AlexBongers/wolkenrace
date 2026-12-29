extends Node3D
class_name CourseBuilder

# Builds 3 distinct, sweeping 3D cloud courses along smooth Curve3D tracks,
# complete with bouncy clouds, golden turbo clouds, golden & rainbow speed rings,
# finish arch, MultiMesh parallax clouds (1 draw call!), cloud sea, and sky landmarks.

var curve: Curve3D = Curve3D.new()
var track_length: float = 1400.0
var course_id: int = 0

# Interactive track elements (fast flat arrays for 60 FPS mobile checks!)
# Each cloud dict: {node, base_pos, progress, lateral, altitude, radius, is_boost, bounce_t, orig_scale}
var clouds: Array[Dictionary] = []
# Each ring dict: {node, portal_mat, pos, progress, lateral, altitude, radius, is_rainbow, passed_player, passed_ai, pulse_t}
var rings: Array[Dictionary] = []

var finish_arch_node: Node3D
var start_cloud_node: Node3D
var finish_cloud_node: Node3D
var _cloud_sea: MeshInstance3D
var _sky_env: WorldEnvironment
var _sun_light: DirectionalLight3D
var _decor_root: Node3D
var _track_root: Node3D

# Preloaded GLB scenes
var _scn_cloud_platform: PackedScene
var _scn_cloud_boost: PackedScene
var _scn_cloud_wide: PackedScene
var _scn_cloud_puff: PackedScene
var _scn_ring_gold: PackedScene
var _scn_ring_rainbow: PackedScene
var _scn_finish_arch: PackedScene
var _ring_portal_shader: Shader
var _cloud_sea_shader: Shader


func _ready() -> void:
	_scn_cloud_platform = load("res://assets/models/cloud_platform.glb")
	_scn_cloud_boost = load("res://assets/models/cloud_boost.glb")
	_scn_cloud_wide = load("res://assets/models/cloud_wide.glb")
	_scn_cloud_puff = load("res://assets/models/cloud_puff.glb")
	_scn_ring_gold = load("res://assets/models/ring_gold.glb")
	_scn_ring_rainbow = load("res://assets/models/ring_rainbow.glb")
	_scn_finish_arch = load("res://assets/models/finish_arch.glb")
	_ring_portal_shader = load("res://shaders/ring_portal.gdshader")
	_cloud_sea_shader = load("res://shaders/cloud_sea.gdshader")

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
	_sun_light.directional_shadow_max_distance = 120.0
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
	env.glow_intensity = 0.32
	env.glow_bloom = 0.16
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 180.0
	env.fog_depth_end = 780.0
	env.fog_sky_affect = 0.28
	_sky_env.environment = env
	add_child(_sky_env)


func _setup_cloud_sea() -> void:
	_cloud_sea = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(2800.0, 2800.0)
	plane.subdivide_width = 2
	plane.subdivide_depth = 2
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
	env.ambient_light_color = cfg["ambient_color"]
	env.ambient_light_energy = cfg["ambient_energy"]
	env.fog_light_color = cfg["fog_color"]

	_sun_light.light_color = cfg["sun_color"]
	_sun_light.light_energy = cfg["sun_energy"]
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
	finish_arch_node = null
	start_cloud_node = null
	finish_cloud_node = null
	for c in _track_root.get_children():
		c.queue_free()
	for d in _decor_root.get_children():
		d.queue_free()


func build_course(cid: int) -> void:
	course_id = clampi(cid, 0, GameData.COURSES.size() - 1)
	clear_course()
	apply_sky_theme(course_id)
	_build_spline(course_id)
	_spawn_start_and_finish()
	_populate_clouds_and_rings(course_id)
	_spawn_parallax_clouds(course_id)
	_spawn_sky_landmarks(course_id)


func _build_spline(cid: int) -> void:
	curve = Curve3D.new()
	curve.bake_interval = 3.0

	var pts: Array[Vector3] = []
	if cid == 0:
		# Course 1: Zonne-Wolkenbaan — bright, sweeping, inviting S-curves & sunny dives!
		pts = [
			Vector3(0, 22, 0),
			Vector3(0, 22, -90),
			Vector3(38, 18, -200),
			Vector3(96, 10, -320),
			Vector3(115, 22, -455),
			Vector3(56, 30, -590),
			Vector3(-32, 24, -715),
			Vector3(-92, 12, -845),
			Vector3(-68, 20, -985),
			Vector3(16, 26, -1125),
			Vector3(48, 18, -1265),
			Vector3(12, 22, -1410),
			Vector3(0, 24, -1520),
		]
	elif cid == 1:
		# Course 2: Regenboog-Avond — dramatic sweeping sunset canyon curves & big drops!
		pts = [
			Vector3(0, 26, 0),
			Vector3(0, 25, -85),
			Vector3(-48, 19, -195),
			Vector3(-120, 8, -320),
			Vector3(-102, 24, -460),
			Vector3(-12, 34, -590),
			Vector3(92, 26, -715),
			Vector3(145, 10, -855),
			Vector3(110, 22, -1005),
			Vector3(24, 30, -1145),
			Vector3(-54, 18, -1290),
			Vector3(-24, 24, -1435),
			Vector3(0, 26, -1555),
		]
	else:
		# Course 3: Sterrenhemel-Express — thrilling roller-coaster dives & high-speed starlight bends!
		pts = [
			Vector3(0, 32, 0),
			Vector3(0, 30, -90),
			Vector3(55, 16, -210),
			Vector3(128, 6, -340),
			Vector3(90, 28, -480),
			Vector3(-16, 36, -610),
			Vector3(-118, 20, -745),
			Vector3(-135, 8, -895),
			Vector3(-52, 26, -1040),
			Vector3(52, 34, -1175),
			Vector3(106, 16, -1320),
			Vector3(42, 24, -1465),
			Vector3(0, 28, -1590),
		]

	for i in range(pts.size()):
		var p := pts[i]
		var prev_p := pts[maxi(i - 1, 0)]
		var next_p := pts[mini(i + 1, pts.size() - 1)]
		var tang := (next_p - prev_p) * 0.28
		curve.add_point(p, -tang if i > 0 else Vector3.ZERO, tang if i < pts.size() - 1 else Vector3.ZERO)

	track_length = curve.get_baked_length()
	# Position cloud sea safely below the lowest track point
	var min_y := 999.0
	for p in pts:
		min_y = minf(min_y, p.y)
	_cloud_sea.position.y = min_y - 48.0


func sample_frame(dist: float) -> Dictionary:
	"""Return clean world-up stabilized track frame at spline distance `dist`."""
	var d := clampf(dist, 0.0, track_length)
	var pos := curve.sample_baked(d)
	var d_next := minf(d + 2.5, track_length)
	var d_prev := maxf(d - 2.5, 0.0)
	var fwd := (curve.sample_baked(d_next) - curve.sample_baked(d_prev))
	if fwd.length_squared() < 0.0001:
		fwd = Vector3.FORWARD
	else:
		fwd = fwd.normalized()
	var right := fwd.cross(Vector3.UP)
	if right.length_squared() < 0.0001:
		right = Vector3.RIGHT
	else:
		right = right.normalized()
	var up := right.cross(fwd).normalized()
	return {"pos": pos, "forward": fwd, "right": right, "up": up}


func track_to_world(dist: float, lateral: float, altitude: float) -> Vector3:
	var f := sample_frame(dist)
	return (f["pos"] as Vector3) + (f["right"] as Vector3) * lateral + Vector3.UP * altitude


func track_basis(dist: float) -> Basis:
	var f := sample_frame(dist)
	var fwd: Vector3 = f["forward"]
	var right: Vector3 = f["right"]
	var up: Vector3 = f["up"]
	# Godot forward is -Z
	return Basis(right, up, -fwd).orthonormalized()


func _spawn_start_and_finish() -> void:
	# Grand Start Cloud Island
	start_cloud_node = _scn_cloud_wide.instantiate() as Node3D
	start_cloud_node.position = track_to_world(8.0, 0.0, -1.2)
	start_cloud_node.basis = track_basis(8.0)
	start_cloud_node.scale = Vector3(1.15, 1.0, 1.15)
	_track_root.add_child(start_cloud_node)

	# Grand Finish Cloud Island
	var fin_d := track_length - 28.0
	finish_cloud_node = _scn_cloud_wide.instantiate() as Node3D
	finish_cloud_node.position = track_to_world(fin_d + 16.0, 0.0, -1.2)
	finish_cloud_node.basis = track_basis(fin_d)
	finish_cloud_node.scale = Vector3(1.65, 1.1, 1.65)
	_track_root.add_child(finish_cloud_node)

	# Majestic Rainbow & Gold Finish Arch right at the finish line!
	finish_arch_node = _scn_finish_arch.instantiate() as Node3D
	finish_arch_node.position = track_to_world(fin_d, 0.0, -2.0)
	finish_arch_node.basis = track_basis(fin_d)
	finish_arch_node.scale = Vector3(1.25, 1.25, 1.25)
	_track_root.add_child(finish_arch_node)


func _populate_clouds_and_rings(cid: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4201 + cid * 777

	var finish_d := track_length - 48.0
	var d := 52.0
	var step_idx := 0

	# 1. Stepping-stone Cloud Chain from start to finish (van wolk naar wolk!)
	while d < finish_d:
		var is_boost := (step_idx > 1 and step_idx % 5 == 2)
		var wave_lat := sin(float(step_idx) * 0.85 + float(cid) * 1.3) * 6.2
		var cloud_alt := -1.8 + sin(float(step_idx) * 0.62) * 2.2
		var c_scale := 1.18 if is_boost else rng.randf_range(1.05, 1.32)

		_add_cloud(d, wave_lat, cloud_alt, c_scale, is_boost)

		# Every ~4 steps, place a playful split-route companion cloud on the opposite side!
		if step_idx % 4 == 1 and d < finish_d - 60.0:
			var alt_lat := -wave_lat * 0.85 + (3.2 if wave_lat <= 0.0 else -3.2)
			_add_cloud(d + 10.0, clampf(alt_lat, -9.5, 9.5), cloud_alt + 2.4, 1.02, false)

		d += 38.0 if not is_boost else 46.0
		step_idx += 1

	# 2. Thrilling Speed Rings in graceful arcs & 3-ring combo chains between clouds!
	var rd := 76.0
	var r_idx := 0
	while rd < finish_d - 24.0:
		var is_chain := (r_idx % 4 == 0 and rd < finish_d - 110.0)
		var base_lat := sin(float(r_idx) * 0.95 + float(cid) * 1.9) * 5.8
		var base_alt := 2.6 + sin(float(r_idx) * 0.72) * 2.2

		if is_chain:
			# 3-ring joyful aerial combo chain ending in a sparkling Rainbow Ring!
			for k in range(3):
				var k_lat := clampf(base_lat + float(k - 1) * 2.4 * (1.0 if r_idx % 2 == 0 else -1.0), -8.5, 8.5)
				var k_alt := base_alt + float(k) * 0.85
				var is_rb := (k == 2)
				_add_ring(rd + float(k) * 26.0, k_lat, k_alt, is_rb)
			rd += 108.0
		else:
			var is_rb := (r_idx % 5 == 3)
			_add_ring(rd, base_lat, base_alt + (1.4 if is_rb else 0.0), is_rb)
			rd += 44.0
		r_idx += 1

	# Grand Finale 3-ring sprint leading straight into the Finish Arch!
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
	_track_root.add_child(inst)

	clouds.append({
		"node": inst,
		"base_pos": wpos,
		"progress": dist,
		"lateral": lateral,
		"altitude": altitude,
		"radius": 4.6 * sc,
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
	_track_root.add_child(inst)

	# Shimmering translucent boost membrane inside the ring!
	var disc := MeshInstance3D.new()
	var quad := QuadMesh.new()
	var qsize := 7.0 if is_rainbow else 6.0
	quad.size = Vector2(qsize, qsize)
	disc.mesh = quad
	var pmat := ShaderMaterial.new()
	pmat.shader = _ring_portal_shader
	pmat.set_shader_parameter("is_rainbow", 1.0 if is_rainbow else 0.0)
	pmat.set_shader_parameter("core_color", Color(1.0, 0.90, 0.35, 0.38))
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
		"radius": 4.4 if is_rainbow else 3.9,
		"is_rainbow": is_rainbow,
		"passed_player": false,
		"passed_ai": false,
		"pulse_t": 0.0,
	})


func _extract_first_mesh(scn: PackedScene) -> Mesh:
	var tmp := scn.instantiate()
	var found := _find_mesh_recursive(tmp)
	tmp.queue_free()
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
	"""Spawn ~210 fluffy parallax clouds flanking the track in ONE MultiMesh draw call for blazing speed feel!"""
	var puff_mesh := _extract_first_mesh(_scn_cloud_puff)
	if not puff_mesh:
		return

	var count := 170 if GameData.is_mobile_device() else 230
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = puff_mesh
	mm.instance_count = count

	var rng := RandomNumberGenerator.new()
	rng.seed = 9001 + cid * 313

	for i in range(count):
		var d := rng.randf_range(-20.0, track_length + 90.0)
		var side := -1.0 if (i % 2 == 0) else 1.0
		# Mix close fast-rushing wisps (18..34m out) + grand scenic distant clouds (38..110m out)!
		var is_near := (i % 3 != 0)
		var lat := side * (rng.randf_range(17.0, 34.0) if is_near else rng.randf_range(38.0, 105.0))
		var alt := rng.randf_range(-14.0, 22.0) if is_near else rng.randf_range(-28.0, 44.0)
		var pos := track_to_world(d, lat, alt)
		var sc := rng.randf_range(1.4, 3.2) if is_near else rng.randf_range(4.5, 11.5)
		var b := Basis.from_euler(Vector3(
			rng.randf_range(-0.08, 0.08),
			rng.randf_range(0.0, TAU),
			rng.randf_range(-0.08, 0.08)
		)).scaled(Vector3(sc * rng.randf_range(0.9, 1.3), sc * rng.randf_range(0.75, 1.05), sc))
		mm.set_instance_transform(i, Transform3D(b, pos))

	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_decor_root.add_child(mmi)


func _spawn_sky_landmarks(cid: int) -> void:
	"""Add giant scenic sky rainbows (Courses 0 & 1) and sparkling sky stars (Course 2)!"""
	var cfg: Dictionary = GameData.COURSES[cid]
	if bool(cfg["starry"]):
		# Twinkling giant glowing sky stars all around the starry express!
		var star_mesh := SphereMesh.new()
		star_mesh.radius = 0.85
		star_mesh.height = 1.7
		star_mesh.radial_segments = 8
		star_mesh.rings = 4
		var smat := StandardMaterial3D.new()
		smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		smat.albedo_color = Color(1.0, 0.96, 0.72)
		star_mesh.material = smat

		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = star_mesh
		mm.instance_count = 160
		var rng := RandomNumberGenerator.new()
		rng.seed = 2026
		for i in range(160):
			var d := rng.randf_range(-40.0, track_length + 140.0)
			var ang := rng.randf_range(-0.2, PI + 0.2)
			var dist_r := rng.randf_range(42.0, 145.0)
			var pos := track_to_world(d, cos(ang) * dist_r, absf(sin(ang)) * dist_r * 0.72 + 12.0)
			var sc := rng.randf_range(0.45, 1.8)
			mm.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3(sc, sc, sc)), pos))

		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_decor_root.add_child(mmi)

		# Glowing crescent-style full moon high above the course!
		var moon := MeshInstance3D.new()
		var msph := SphereMesh.new()
		msph.radius = 34.0
		msph.height = 68.0
		moon.mesh = msph
		var mmat := StandardMaterial3D.new()
		mmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mmat.albedo_color = Color(1.0, 0.97, 0.80)
		moon.material_override = mmat
		moon.position = track_to_world(track_length * 0.72, -160.0, 165.0)
		_decor_root.add_child(moon)
	else:
		# Grand scenic sky rainbow arching majestically over the middle of the course!
		var rb_colors := [
			Color(1.0, 0.28, 0.44, 0.55),
			Color(1.0, 0.60, 0.16, 0.55),
			Color(1.0, 0.90, 0.22, 0.55),
			Color(0.24, 0.90, 0.52, 0.55),
			Color(0.22, 0.76, 1.0, 0.55),
			Color(0.68, 0.38, 1.0, 0.55),
		]
		var arch_center_d := track_length * (0.48 if cid == 0 else 0.42)
		var arch_root := Node3D.new()
		arch_root.position = track_to_world(arch_center_d, 0.0, -14.0)
		arch_root.basis = track_basis(arch_center_d)
		_decor_root.add_child(arch_root)

		for bi in range(rb_colors.size()):
			var tor := MeshInstance3D.new()
			var tmesh := TorusMesh.new()
			var r_maj := 72.0 + float(bi) * 2.9
			tmesh.inner_radius = r_maj - 1.45
			tmesh.outer_radius = r_maj + 1.45
			tmesh.rings = 32
			tmesh.ring_segments = 8
			tor.mesh = tmesh
			var rmat := StandardMaterial3D.new()
			rmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			rmat.albedo_color = rb_colors[bi]
			rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			rmat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
			tor.material_override = rmat
			tor.rotation_degrees = Vector3(90.0, 0.0, 0.0)
			tor.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			arch_root.add_child(tor)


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


func reset_ring_states() -> void:
	for r in rings:
		r["passed_player"] = false
		r["passed_ai"] = false
		r["pulse_t"] = 0.0
		var pmat: ShaderMaterial = r["portal_mat"]
		if pmat:
			pmat.set_shader_parameter("pulse_boost", 0.0)


func update_animations(delta: float, elapsed: float) -> void:
	# Gentle breathing bob + juicy squash-and-stretch bounce on every cloud!
	for c in clouds:
		var node: Node3D = c["node"]
		var base_p: Vector3 = c["base_pos"]
		var orig_s: Vector3 = c["orig_scale"]
		var bob := sin(elapsed * 1.65 + float(c["phase"])) * 0.28
		var bt := float(c["bounce_t"])
		if bt > 0.0:
			bt = maxf(0.0, bt - delta * 2.8)
			c["bounce_t"] = bt
			var spring := sin(bt * PI * 2.5) * bt
			node.scale = Vector3(
				orig_s.x * (1.0 + 0.24 * spring),
				orig_s.y * (1.0 - 0.34 * spring),
				orig_s.z * (1.0 + 0.24 * spring)
			)
			node.position = base_p + Vector3(0.0, bob - 0.65 * bt * (1.0 - bt) * 4.0, 0.0)
		else:
			node.scale = orig_s
			node.position = base_p + Vector3(0.0, bob, 0.0)

	# Spin rings slowly & animate celebratory ring flash!
	for r in rings:
		var rnode: Node3D = r["node"]
		var pt := float(r["pulse_t"])
		if pt > 0.0:
			pt = maxf(0.0, pt - delta * 2.2)
			r["pulse_t"] = pt
			var s_pop := (1.08 if bool(r["is_rainbow"]) else 1.05) * (1.0 + 0.22 * sin(pt * PI))
			rnode.scale = Vector3(s_pop, s_pop, s_pop)
			var pmat: ShaderMaterial = r["portal_mat"]
			if pmat:
				pmat.set_shader_parameter("pulse_boost", pt)
		else:
			var base_s := 1.08 if bool(r["is_rainbow"]) else 1.05
			rnode.scale = Vector3(base_s, base_s, base_s)
