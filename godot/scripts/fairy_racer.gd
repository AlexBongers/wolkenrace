extends Node3D
class_name FairyRacer

# Lean, silky-smooth fairy flight controller (Player & AI) — 100% Blender GLB assets!
# Features:
# - High-detail Blender v5 fairy_star.glb / fairy_rainbow.glb + WingLeft / WingRight flapping
# - Frame-rate independent exponential smoothing everywhere (player & AI!)
# - Cloud-to-cloud bounce + cloud-bounce rhythm speed chain
# - Golden & Rainbow speed-ring turbo combos
# - Magnetic golden sky stars (+top speed up to 10 stars + boost fill!)
# - Mario-Kart-style Slipstream drafting behind rival fairy
# - Shader-driven glowing silk RibbonTrail, shadow_blob.glb, updraft_swirl.glb & 3D star sparkles!

signal cloud_bounced(racer: FairyRacer, is_boost_cloud: bool, cloud_chain: int, world_pos: Vector3)
signal ring_passed(racer: FairyRacer, is_rainbow: bool, combo: int, world_pos: Vector3)
signal star_collected(racer: FairyRacer, total_stars: int, world_pos: Vector3)
signal wing_boosted(racer: FairyRacer, world_pos: Vector3)
signal updraft_saved(racer: FairyRacer)
signal slipstream_triggered(racer: FairyRacer)
signal finished_race(racer: FairyRacer, finish_time: float)

var fairy_type: String = GameData.FAIRY_STAR
var is_ai: bool = false

# Spline-relative flight coordinates
var progress: float = 0.0
var lateral: float = 0.0
var altitude: float = 2.0
var vel_lat: float = 0.0
var vel_alt: float = 0.0
var forward_speed: float = 0.0

# Boost, combo, stars & drafting state
var boost_energy: float = 1.0
var turbo_timer: float = 0.0
var turbo_power: float = 0.0
var combo_count: int = 0
var combo_timer: float = 0.0
var cloud_chain: int = 0
var cloud_chain_timer: float = 0.0
var stars_collected: int = 0
var rings_collected: int = 0
var max_combo: int = 0
var slipstream_charge: float = 0.0
var slipstream_active: bool = false
var finished: bool = false
var finish_time: float = 0.0

# Visual rigs (100% Blender GLB meshes!)
var _model_pivot: Node3D
var _model_root: Node3D
var _wing_left: Node3D
var _wing_right: Node3D
var _trail: RibbonTrail
var _shadow_node: Node3D
var _updraft_node: Node3D
var _sparkle_particles: GPUParticles3D

var _flap_phase: float = 0.0
var _flap_burst: float = 0.0
var _roll_angle: float = 0.0
var _pitch_angle: float = 0.0
var _cloud_cooldown: float = 0.0
var _updraft_cooldown: float = 0.0
var _updraft_visual_timer: float = 0.0
var _ai_wobble_seed: float = 1.3
var _ai_target_lat: float = 0.0
var _ai_target_alt: float = 2.2
var _ai_miss_seed: int = 0
var _celebrate_mode: bool = false
var _celebrate_winner: bool = false
var _showcase_mode: bool = false
var _spin_timer: float = 0.0


static func _exp_alpha(rate: float, dt: float) -> float:
	return 1.0 - exp(-rate * dt)


func setup(p_fairy_type: String, p_is_ai: bool) -> void:
	fairy_type = p_fairy_type
	is_ai = p_is_ai
	_ai_wobble_seed = 1.7 if p_fairy_type == GameData.FAIRY_STAR else 3.1
	_rebuild_visuals()


func _extract_first_mesh(scn: PackedScene) -> Mesh:
	var tmp := scn.instantiate()
	var found := _find_mesh_rec(tmp)
	tmp.free()
	return found


func _find_mesh_rec(node: Node) -> Mesh:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		return (node as MeshInstance3D).mesh
	for c in node.get_children():
		var m := _find_mesh_rec(c)
		if m != null:
			return m
	return null


func _rebuild_visuals() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	_wing_left = null
	_wing_right = null

	_model_pivot = Node3D.new()
	_model_pivot.name = "ModelPivot"
	add_child(_model_pivot)

	var glb_path := "res://assets/models/fairy_star.glb" if fairy_type == GameData.FAIRY_STAR else "res://assets/models/fairy_rainbow.glb"
	var scn := load(glb_path) as PackedScene
	_model_root = scn.instantiate() as Node3D
	_model_root.scale = Vector3(1.12, 1.12, 1.12)
	_model_pivot.add_child(_model_root)

	_wing_left = _find_node_by_name(_model_root, "WingLeft")
	_wing_right = _find_node_by_name(_model_root, "WingRight")

	# Dynamic Shader-Powered Silk Flight Ribbon Trail
	_trail = RibbonTrail.new()
	_trail.is_rainbow = (fairy_type == GameData.FAIRY_RAINBOW)
	_trail.max_points = 24 if GameData.is_mobile_device() else 32
	_trail.base_width = 0.62
	add_child(_trail)

	# Blender Soft Cloud Shadow Disc (shadow_blob.glb + radial feathered shadow shader!)
	var sh_scn := load("res://assets/models/shadow_blob.glb") as PackedScene
	_shadow_node = sh_scn.instantiate() as Node3D
	_shadow_node.top_level = true
	_shadow_node.visible = false
	var sh_mat := ShaderMaterial.new()
	sh_mat.shader = load("res://shaders/shadow_blob.gdshader")
	_apply_shadow_mat_rec(_shadow_node, sh_mat)
	add_child(_shadow_node)

	# Blender Spiral Updraft Vortex (updraft_swirl.glb!)
	var up_scn := load("res://assets/models/updraft_swirl.glb") as PackedScene
	_updraft_node = up_scn.instantiate() as Node3D
	_updraft_node.visible = false
	_updraft_node.scale = Vector3(0.65, 0.65, 0.65)
	_updraft_node.position = Vector3(0.0, -1.6, 0.0)
	add_child(_updraft_node)

	# Fairy Dust Trail using genuine 20-tri Blender 3D Star Mesh (sky_star.glb!)
	_sparkle_particles = GPUParticles3D.new()
	_sparkle_particles.amount = 14 if GameData.is_mobile_device() else 24
	_sparkle_particles.lifetime = 0.65
	_sparkle_particles.local_coords = false
	var pmat := ParticleProcessMaterial.new()
	pmat.direction = Vector3(0, 0, 1)
	pmat.spread = 34.0
	pmat.initial_velocity_min = 1.0
	pmat.initial_velocity_max = 3.0
	pmat.gravity = Vector3(0, -1.0, 0)
	pmat.angular_velocity_min = -180.0
	pmat.angular_velocity_max = 180.0
	pmat.scale_min = 0.14
	pmat.scale_max = 0.30
	_sparkle_particles.process_material = pmat

	var star_scn := load("res://assets/models/sky_star.glb") as PackedScene
	var star_mesh := _extract_first_mesh(star_scn)
	if star_mesh:
		_sparkle_particles.draw_pass_1 = star_mesh
	_sparkle_particles.position = Vector3(0.0, 0.85, 0.42)
	_model_pivot.add_child(_sparkle_particles)


func _apply_shadow_mat_rec(node: Node, mat: Material) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.material_override = mat
	for c in node.get_children():
		_apply_shadow_mat_rec(c, mat)


func _find_node_by_name(node: Node, target: String) -> Node3D:
	if node.name == target and node is Node3D:
		return node as Node3D
	for c in node.get_children():
		var res := _find_node_by_name(c, target)
		if res != null:
			return res
	return null


func reset_for_race(course: CourseBuilder, start_lat: float) -> void:
	_celebrate_mode = false
	_celebrate_winner = false
	_showcase_mode = false
	progress = 10.0
	lateral = start_lat
	altitude = 1.15
	vel_lat = 0.0
	vel_alt = 0.0
	forward_speed = 0.0
	boost_energy = 1.0
	turbo_timer = 0.0
	turbo_power = 0.0
	combo_count = 0
	combo_timer = 0.0
	cloud_chain = 0
	cloud_chain_timer = 0.0
	stars_collected = 0
	rings_collected = 0
	max_combo = 0
	slipstream_charge = 0.0
	slipstream_active = false
	finished = false
	finish_time = 0.0
	_roll_angle = 0.0
	_pitch_angle = 0.0
	_cloud_cooldown = 0.0
	_updraft_cooldown = 0.0
	_updraft_visual_timer = 0.0
	_ai_miss_seed = int(Time.get_ticks_msec()) % 997

	global_position = course.track_to_world(progress, lateral, altitude)
	global_basis = course.track_basis(progress)
	_model_pivot.rotation = Vector3.ZERO
	_trail.set_trail_active(true)
	_trail.reset_trail()
	_sparkle_particles.emitting = true
	_shadow_node.visible = false
	_updraft_node.visible = false


func set_showcase_pose(world_pos: Vector3, look_yaw_deg: float) -> void:
	_showcase_mode = true
	_celebrate_mode = false
	_celebrate_winner = false
	global_position = world_pos
	rotation_degrees = Vector3(0.0, look_yaw_deg, 0.0)
	_model_pivot.rotation = Vector3.ZERO
	_trail.set_trail_active(false)
	_shadow_node.visible = false
	_updraft_node.visible = false
	_sparkle_particles.emitting = true


func trigger_happy_spin() -> void:
	_spin_timer = 0.55
	_flap_burst = 0.9


func set_podium_pose(world_pos: Vector3, look_yaw_deg: float, is_winner: bool) -> void:
	_showcase_mode = false
	_celebrate_mode = true
	_celebrate_winner = is_winner
	global_position = world_pos
	rotation_degrees = Vector3(0.0, look_yaw_deg, 0.0)
	_model_pivot.rotation = Vector3.ZERO
	_trail.set_trail_active(false)
	_shadow_node.visible = false
	_updraft_node.visible = false
	_sparkle_particles.emitting = is_winner


func update_idle_animation(delta: float, elapsed: float, bob_amp: float = 0.14) -> void:
	var speed_mult := 1.85 if _celebrate_winner else (1.35 if _celebrate_mode else 1.0)
	_animate_wings(delta, 7.2 * speed_mult, 0.0, 0.36)
	var extra_hop := absf(sin(elapsed * 3.4)) * 0.14 if _celebrate_winner else 0.0
	_model_pivot.position.y = sin(elapsed * 2.8 + _ai_wobble_seed) * bob_amp + extra_hop
	if _spin_timer > 0.0:
		_spin_timer = maxf(0.0, _spin_timer - delta)
		_model_pivot.rotation.y = (1.0 - _spin_timer / 0.55) * TAU
	elif _celebrate_winner:
		_model_pivot.rotation.y = sin(elapsed * 2.6) * 0.30
	elif _celebrate_mode:
		_model_pivot.rotation.y = sin(elapsed * 1.9 + 1.0) * 0.18
	else:
		_model_pivot.rotation.y = sin(elapsed * 1.4 + _ai_wobble_seed) * 0.14
	_model_pivot.rotation.x = 0.0
	_model_pivot.rotation.z = sin(elapsed * 2.6) * 0.06 if _celebrate_winner else 0.0


func _animate_wings(delta: float, freq: float, sweep_back: float, amp: float) -> void:
	_flap_burst = maxf(0.0, _flap_burst - delta * 3.5)
	_flap_phase += delta * (freq + _flap_burst * 14.0)
	var flap := sin(_flap_phase) * (amp + _flap_burst * 0.24)
	if _wing_left:
		_wing_left.rotation = Vector3(0.0, 0.22 + sweep_back + flap, 0.0)
	if _wing_right:
		_wing_right.rotation = Vector3(0.0, -(0.22 + sweep_back + flap), 0.0)


func step_race(
	delta: float,
	elapsed: float,
	course: CourseBuilder,
	diff_cfg: Dictionary,
	steer_input: Vector2,
	boost_tap: bool,
	boost_hold: bool,
	simple_steering: bool,
	rival: FairyRacer,
	race_time: float,
) -> void:
	if _cloud_cooldown > 0.0:
		_cloud_cooldown -= delta
	if _updraft_cooldown > 0.0:
		_updraft_cooldown -= delta
	if _updraft_visual_timer > 0.0:
		_updraft_visual_timer -= delta
		_updraft_node.visible = true
		_updraft_node.rotation.y += delta * 9.0
		if _updraft_visual_timer <= 0.0:
			_updraft_node.visible = false
	if combo_timer > 0.0:
		combo_timer -= delta
		if combo_timer <= 0.0:
			combo_count = 0
	if cloud_chain_timer > 0.0:
		cloud_chain_timer -= delta
		if cloud_chain_timer <= 0.0:
			cloud_chain = 0
	if turbo_timer > 0.0:
		turbo_timer = maxf(0.0, turbo_timer - delta)
		if turbo_timer <= 0.0:
			turbo_power = 0.0

	var base_spd := float(diff_cfg["ai_base_speed"] if is_ai else diff_cfg["player_base_speed"])
	var max_spd := float(diff_cfg["player_max_speed"])

	var in_lat := steer_input.x
	var in_alt := steer_input.y
	var want_boost_tap := boost_tap
	var want_boost_hold := boost_hold

	# --- AI BRAIN ---
	if is_ai:
		var ai_cmd := _compute_ai_steering(course, diff_cfg, elapsed, rival.progress, delta)
		in_lat = ai_cmd.x
		in_alt = ai_cmd.y
		want_boost_tap = ai_cmd.z > 0.5
		want_boost_hold = false
		var gap := progress - rival.progress
		if gap < -18.0:
			base_spd += clampf((-gap - 18.0) * 0.14, 0.0, float(diff_cfg["rubber_behind_boost"]))
		elif gap > 16.0:
			base_spd -= clampf((gap - 16.0) * 0.14, 0.0, float(diff_cfg["rubber_ahead_ease"]))

	# --- SIMPLE STEERING ALTITUDE ASSIST ---
	if not is_ai and simple_steering:
		var desired_alt := _find_assist_altitude(course)
		in_alt = clampf((desired_alt - altitude) * 0.44, -0.85, 0.85)

	# --- SLIPSTREAM DRAFTING BEHIND RIVAL FAIRY! ---
	if not is_ai and not finished and rival != null:
		var ahead_d := rival.progress - progress
		var d_lat := absf(rival.lateral - lateral)
		var d_alt := absf(rival.altitude - altitude)
		if ahead_d > 3.5 and ahead_d < 25.0 and d_lat < 4.8 and d_alt < 4.8:
			slipstream_charge = minf(1.0, slipstream_charge + delta * 1.20)
			if slipstream_charge >= 0.95 and not slipstream_active:
				slipstream_active = true
				turbo_timer = maxf(turbo_timer, 1.40)
				turbo_power = maxf(turbo_power, 13.0)
				boost_energy = minf(1.0, boost_energy + 0.36)
				slipstream_triggered.emit(self)
		else:
			slipstream_charge = maxf(0.0, slipstream_charge - delta * 0.95)
			if slipstream_charge < 0.2:
				slipstream_active = false

	# --- WING-FLAP / BOOST ACTION ---
	boost_energy = minf(1.0, boost_energy + delta * 0.19)
	if want_boost_tap and boost_energy >= 0.24 and not finished:
		boost_energy = maxf(0.0, boost_energy - 0.26)
		turbo_timer = maxf(turbo_timer, 0.68)
		turbo_power = maxf(turbo_power, 12.2)
		vel_alt = maxf(vel_alt, 5.4)
		_flap_burst = 1.0
		wing_boosted.emit(self, global_position)
	elif want_boost_hold and boost_energy > 0.05 and not finished:
		boost_energy = maxf(0.0, boost_energy - delta * 0.36)
		turbo_timer = maxf(turbo_timer, 0.15)
		turbo_power = maxf(turbo_power, 9.0)
		_flap_burst = maxf(_flap_burst, 0.45)

	# --- FORWARD SPEED (base + stars + cloud rhythm + diving + ring combo + turbo!) ---
	var star_bonus := float(mini(stars_collected, 10)) * 0.72
	var cloud_bonus := float(mini(cloud_chain, 4)) * 1.15
	var dive_bonus := clampf(-vel_alt * 0.65, -2.5, 6.8)
	var combo_bonus := float(mini(combo_count, 6)) * 1.50
	var target_spd := base_spd + star_bonus + cloud_bonus + dive_bonus + combo_bonus + turbo_power
	if finished:
		# Smoothly decelerate into victory hover over the finish cloud instead of clipping past track end!
		var rem_track := maxf(0.0, (course.track_length - 10.0) - progress)
		target_spd = clampf(rem_track * 1.35, 3.0, base_spd * 0.55)
		in_lat = clampf(-lateral * 0.25, -0.5, 0.5)
		in_alt = clampf((2.4 - altitude) * 0.35, -0.5, 0.5)
	target_spd = clampf(target_spd, 3.0 if finished else 14.0, max_spd + 12.0)

	var accel_rate := 5.8 if target_spd > forward_speed else 2.8
	forward_speed = lerpf(forward_speed, target_spd, _exp_alpha(accel_rate, delta))

	# --- LATERAL & VERTICAL GLIDE PHYSICS ---
	vel_lat = lerpf(vel_lat, in_lat * 18.0, _exp_alpha(8.0, delta))
	lateral = clampf(lateral + vel_lat * delta, -12.5, 12.5)
	if absf(lateral) >= 12.4:
		vel_lat *= 0.45

	vel_alt += (-7.0 + in_alt * 22.0) * delta
	vel_alt = lerpf(vel_alt, in_alt * 11.8 - 1.30, _exp_alpha(3.2, delta))
	vel_alt = clampf(vel_alt, -13.0, 15.2)
	altitude += vel_alt * delta

	if altitude > 12.2:
		altitude = 12.2
		vel_alt = minf(vel_alt, 0.0)

	if altitude < -5.6:
		altitude = -5.6
		vel_alt = 10.8
		_updraft_visual_timer = 0.85
		if _updraft_cooldown <= 0.0:
			_updraft_cooldown = 1.4
			updraft_saved.emit(self)

	progress = minf(progress + forward_speed * delta, course.track_length - 4.0)

	# --- INTERACTIONS ---
	_check_clouds_and_shadow(course)
	if not finished:
		_check_rings(course)
		if not is_ai:
			_check_stars(course, delta)

	var finish_line_d := course.track_length - 28.0
	if not finished and progress >= finish_line_d:
		finished = true
		finish_time = race_time
		finished_race.emit(self, finish_time)

	# --- WORLD TRANSFORM & EXPRESSIVE POSE ---
	var clamp_d := minf(progress, course.track_length - 1.0)
	global_position = course.track_to_world(clamp_d, lateral, altitude)
	var tb := course.track_basis(clamp_d)
	global_basis = tb

	var speed_ratio := clampf((forward_speed - 20.0) / 38.0, 0.0, 1.0)
	_roll_angle = lerpf(_roll_angle, clampf(-vel_lat * 0.042, -0.68, 0.68), _exp_alpha(9.0, delta))
	_pitch_angle = lerpf(_pitch_angle, -0.66 - speed_ratio * 0.34 + clampf(vel_alt * 0.032, -0.24, 0.32), _exp_alpha(8.0, delta))
	_model_pivot.rotation = Vector3(_pitch_angle, 0.0, _roll_angle)
	_model_pivot.position.y = 0.0

	var wing_freq := 10.5 + speed_ratio * 6.5
	var sweep := clampf(turbo_power * 0.035 + speed_ratio * 0.22, 0.0, 0.65)
	var amp := lerpf(0.46, 0.24, clampf(turbo_power / 16.0, 0.0, 1.0))
	_animate_wings(delta, wing_freq, sweep, amp)

	var trail_pos := global_position + tb.z * 0.72 + tb.y * 0.64
	var trail_right := (tb.x * cos(_roll_angle) + tb.y * sin(_roll_angle)).normalized()
	var width_scale := 0.85 + speed_ratio * 0.72 + (0.45 if turbo_timer > 0.0 else 0.0)
	var boost_glow := clampf(turbo_power / 16.0, 0.0, 1.0)
	_trail.push_sample(trail_pos, trail_right, width_scale, delta, boost_glow)


func _check_clouds_and_shadow(course: CourseBuilder) -> void:
	var best_shadow_y := -9999.0
	var has_shadow := false
	var shadow_pos := Vector3.ZERO

	for i in range(course.clouds.size()):
		var c: Dictionary = course.clouds[i]
		var dp := absf(progress - float(c["progress"]))
		if dp > 12.0:
			continue
		var dl := absf(lateral - float(c["lateral"]))
		var rad := float(c["radius"])
		var horiz := sqrt(dp * dp * 0.65 + dl * dl)
		if horiz < rad:
			var calt := float(c["altitude"])
			var ctop_world_y := (c["base_pos"] as Vector3).y + 0.14
			if altitude >= calt - 1.2 and ctop_world_y > best_shadow_y:
				best_shadow_y = ctop_world_y
				has_shadow = true
				shadow_pos = Vector3(global_position.x, ctop_world_y, global_position.z)

			if _cloud_cooldown <= 0.0 and altitude <= calt + 1.38 and altitude >= calt - 1.25 and vel_alt <= 3.5:
				var is_boost := bool(c["is_boost"])
				altitude = calt + 1.40
				vel_alt = 13.0 if is_boost else 9.4
				cloud_chain += 1
				cloud_chain_timer = 4.6
				turbo_timer = maxf(turbo_timer, 1.40 if is_boost else 0.60)
				turbo_power = maxf(turbo_power, 17.0 if is_boost else 7.6)
				boost_energy = minf(1.0, boost_energy + (0.55 if is_boost else 0.32))
				_cloud_cooldown = 0.38
				_flap_burst = 1.0
				course.animate_cloud_bounce(i)
				cloud_bounced.emit(self, is_boost, cloud_chain, global_position)

	if has_shadow:
		_shadow_node.visible = true
		_shadow_node.global_position = shadow_pos
		var h_dist := clampf(global_position.y - shadow_pos.y, 0.0, 12.0)
		var sc := lerpf(1.05, 0.45, h_dist / 12.0)
		_shadow_node.scale = Vector3(sc, 1.0, sc)
	else:
		_shadow_node.visible = false


func _check_rings(course: CourseBuilder) -> void:
	var key := "passed_ai" if is_ai else "passed_player"
	for i in range(course.rings.size()):
		var r: Dictionary = course.rings[i]
		if bool(r[key]):
			continue
		if absf(progress - float(r["progress"])) > 4.4:
			continue
		var d_lat := lateral - float(r["lateral"])
		var d_alt := altitude - float(r["altitude"])
		var rad := float(r["radius"])
		if d_lat * d_lat + d_alt * d_alt <= rad * rad:
			var is_rb := bool(r["is_rainbow"])
			combo_count += 1
			max_combo = maxi(max_combo, combo_count)
			combo_timer = 5.4
			rings_collected += 1
			turbo_timer = maxf(turbo_timer, 2.20 if is_rb else 1.40)
			turbo_power = maxf(turbo_power, 20.5 if is_rb else 14.0)
			boost_energy = minf(1.0, boost_energy + (0.78 if is_rb else 0.45))
			_flap_burst = 1.0
			course.trigger_ring_flash(i, not is_ai)
			ring_passed.emit(self, is_rb, combo_count, r["pos"])


func _check_stars(course: CourseBuilder, delta: float) -> void:
	var fairy_pos := global_position
	for i in range(course.stars.size()):
		var s: Dictionary = course.stars[i]
		if bool(s["collected"]):
			continue
		var dp := absf(progress - float(s["progress"]))
		if dp > 9.0:
			continue
		var snode: Node3D = s["node"]
		var dist_sq := snode.global_position.distance_squared_to(fairy_pos)
		# Gentle magnetic pull when flying nearby so star pickups feel joyous & forgiving!
		if dist_sq < 42.0 and dist_sq > 10.5:
			snode.global_position = snode.global_position.lerp(fairy_pos, _exp_alpha(12.0, delta))
		if dist_sq <= 11.5:
			var pop_pos := snode.global_position
			course.collect_star(i)
			stars_collected += 1
			boost_energy = minf(1.0, boost_energy + 0.16)
			turbo_timer = maxf(turbo_timer, 0.35)
			turbo_power = maxf(turbo_power, 5.2)
			star_collected.emit(self, stars_collected, pop_pos)


func _find_assist_altitude(course: CourseBuilder) -> float:
	for r in course.rings:
		var d := float(r["progress"]) - progress
		if d > 4.0 and d < 46.0 and absf(float(r["lateral"]) - lateral) < 7.5:
			return float(r["altitude"])
	for c in course.clouds:
		var d := float(c["progress"]) - progress
		if d > 4.0 and d < 36.0 and absf(float(c["lateral"]) - lateral) < 6.0:
			return float(c["altitude"]) + 1.0
	return 2.4


func _compute_ai_steering(course: CourseBuilder, diff_cfg: Dictionary, elapsed: float, rival_progress: float, delta: float = 0.016) -> Vector3:
	var skill := float(diff_cfg["ai_ring_skill"])
	var found := false
	var t_lat := sin(elapsed * 0.9 + _ai_wobble_seed) * 3.5
	var t_alt := 2.4

	for idx in range(course.rings.size()):
		var r: Dictionary = course.rings[idx]
		var d := float(r["progress"]) - progress
		if d > 2.0 and d < 62.0:
			var h := fmod(absf(sin(float(idx * 17 + _ai_miss_seed) * 12.9898) * 43758.5453), 1.0)
			if h < skill:
				t_lat = float(r["lateral"]) + sin(elapsed * 1.8) * 0.85
				t_alt = float(r["altitude"])
			else:
				t_lat = float(r["lateral"]) + (4.2 if idx % 2 == 0 else -4.2)
				t_alt = float(r["altitude"]) - 1.2
			found = true
			break

	if not found:
		for c in course.clouds:
			var d := float(c["progress"]) - progress
			if d > 2.0 and d < 48.0:
				t_lat = float(c["lateral"])
				t_alt = float(c["altitude"]) + 0.8
				break

	var ai_alpha := _exp_alpha(8.5, delta)
	_ai_target_lat = lerpf(_ai_target_lat, t_lat, ai_alpha)
	_ai_target_alt = lerpf(_ai_target_alt, t_alt, ai_alpha)

	var sx := clampf((_ai_target_lat - lateral) * 0.24, -0.92, 0.92)
	var sy := clampf((_ai_target_alt - altitude) * 0.34, -0.82, 0.85)
	var use_boost := 1.0 if (boost_energy > 0.78 and progress < rival_progress + 6.0 and not finished) else 0.0
	return Vector3(sx, sy, use_boost)
