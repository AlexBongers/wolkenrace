extends Node3D
class_name FairyRacer

# Controls either the human player fairy or the AI rival fairy!
# Handles:
# - Loading fairy_star.glb or fairy_rainbow.glb and animating WingLeft / WingRight!
# - Smooth spline-assisted 3D flight with diving speedups, banking, cloud-to-cloud bounce,
#   speed-ring turbo combos, wing-flap boosts, updraft rescue, and soft cloud shadow.
# - Fair, exciting AI opponent with lookahead ring/cloud targeting & kid-friendly rubber-banding.
# - Dynamic 3D RibbonTrail + sparkle burst particles!

signal cloud_bounced(racer: FairyRacer, is_boost_cloud: bool, world_pos: Vector3)
signal ring_passed(racer: FairyRacer, is_rainbow: bool, combo: int, world_pos: Vector3)
signal wing_boosted(racer: FairyRacer, world_pos: Vector3)
signal updraft_saved(racer: FairyRacer)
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

# Boost & combo state
var boost_energy: float = 1.0  # 0..1
var turbo_timer: float = 0.0
var turbo_power: float = 0.0
var combo_count: int = 0
var combo_timer: float = 0.0
var rings_collected: int = 0
var max_combo: int = 0
var finished: bool = false
var finish_time: float = 0.0

# Visual rigs
var _model_pivot: Node3D
var _model_root: Node3D
var _wing_left: Node3D
var _wing_right: Node3D
var _trail: RibbonTrail
var _shadow_disc: MeshInstance3D
var _sparkle_particles: GPUParticles3D

var _flap_phase: float = 0.0
var _flap_burst: float = 0.0
var _roll_angle: float = 0.0
var _pitch_angle: float = 0.0
var _cloud_cooldown: float = 0.0
var _updraft_cooldown: float = 0.0
var _ai_wobble_seed: float = 1.3
var _ai_target_lat: float = 0.0
var _ai_target_alt: float = 2.2
var _ai_miss_seed: int = 0
var _celebrate_mode: bool = false
var _showcase_mode: bool = false
var _spin_timer: float = 0.0


func setup(p_fairy_type: String, p_is_ai: bool) -> void:
	fairy_type = p_fairy_type
	is_ai = p_is_ai
	_ai_wobble_seed = 1.7 if p_fairy_type == GameData.FAIRY_STAR else 3.1
	_rebuild_visuals()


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
	_model_root.scale = Vector3(1.15, 1.15, 1.15)
	_model_pivot.add_child(_model_root)

	_wing_left = _find_node_by_name(_model_root, "WingLeft")
	_wing_right = _find_node_by_name(_model_root, "WingRight")

	# 3D Flight Trail!
	_trail = RibbonTrail.new()
	_trail.is_rainbow = (fairy_type == GameData.FAIRY_RAINBOW)
	_trail.max_points = 24 if GameData.is_mobile_device() else 32
	_trail.base_width = 0.62
	add_child(_trail)

	# Soft Blob Shadow projected straight onto clouds below (huge aid for cloud-to-cloud landing!)
	_shadow_disc = MeshInstance3D.new()
	_shadow_disc.top_level = true
	var smesh := CylinderMesh.new()
	smesh.top_radius = 1.15
	smesh.bottom_radius = 1.15
	smesh.height = 0.04
	smesh.radial_segments = 16
	_shadow_disc.mesh = smesh
	var smat := StandardMaterial3D.new()
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.albedo_color = Color(0.16, 0.24, 0.48, 0.36)
	smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	_shadow_disc.material_override = smat
	_shadow_disc.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_shadow_disc.visible = false
	add_child(_shadow_disc)

	# Continuous fairy dust sparkle trail particles!
	_sparkle_particles = GPUParticles3D.new()
	_sparkle_particles.amount = 18 if GameData.is_mobile_device() else 30
	_sparkle_particles.lifetime = 0.65
	_sparkle_particles.local_coords = false
	var pmat := ParticleProcessMaterial.new()
	pmat.direction = Vector3(0, 0, 1)
	pmat.spread = 35.0
	pmat.initial_velocity_min = 1.2
	pmat.initial_velocity_max = 3.2
	pmat.gravity = Vector3(0, -1.2, 0)
	pmat.scale_min = 0.14
	pmat.scale_max = 0.34
	if fairy_type == GameData.FAIRY_STAR:
		pmat.color = Color(1.0, 0.92, 0.42)
	else:
		pmat.color = Color(1.0, 0.56, 0.88)
	_sparkle_particles.process_material = pmat

	var draw_sph := SphereMesh.new()
	draw_sph.radius = 0.16
	draw_sph.height = 0.32
	draw_sph.radial_segments = 6
	draw_sph.rings = 3
	var dmat := StandardMaterial3D.new()
	dmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dmat.albedo_color = Color(1.0, 0.94, 0.48) if fairy_type == GameData.FAIRY_STAR else Color(1.0, 0.72, 0.94)
	draw_sph.material = dmat
	_sparkle_particles.draw_pass_1 = draw_sph
	_sparkle_particles.position = Vector3(0.0, 0.85, 0.42)
	_model_pivot.add_child(_sparkle_particles)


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
	rings_collected = 0
	max_combo = 0
	finished = false
	finish_time = 0.0
	_roll_angle = 0.0
	_pitch_angle = 0.0
	_cloud_cooldown = 0.0
	_updraft_cooldown = 0.0
	_ai_miss_seed = int(Time.get_ticks_msec()) % 997

	global_position = course.track_to_world(progress, lateral, altitude)
	global_basis = course.track_basis(progress)
	_model_pivot.rotation = Vector3.ZERO
	_trail.set_trail_active(true)
	_trail.reset_trail()
	_sparkle_particles.emitting = true
	_shadow_disc.visible = false


func set_showcase_pose(world_pos: Vector3, look_yaw_deg: float) -> void:
	_showcase_mode = true
	_celebrate_mode = false
	global_position = world_pos
	rotation_degrees = Vector3(0.0, look_yaw_deg, 0.0)
	_model_pivot.rotation = Vector3.ZERO
	_trail.set_trail_active(false)
	_shadow_disc.visible = false
	_sparkle_particles.emitting = true


func trigger_happy_spin() -> void:
	_spin_timer = 0.55


func set_podium_pose(world_pos: Vector3, look_yaw_deg: float, is_winner: bool) -> void:
	_showcase_mode = false
	_celebrate_mode = true
	global_position = world_pos
	rotation_degrees = Vector3(0.0, look_yaw_deg, 0.0)
	_model_pivot.rotation = Vector3.ZERO
	_trail.set_trail_active(false)
	_shadow_disc.visible = false
	_sparkle_particles.emitting = is_winner


func update_idle_animation(delta: float, elapsed: float, bob_amp: float = 0.16) -> void:
	var speed_mult := 1.8 if _celebrate_mode else 1.0
	_animate_wings(delta, 7.2 * speed_mult, 0.0, 0.34)
	_model_pivot.position.y = sin(elapsed * 2.8 + _ai_wobble_seed) * bob_amp
	if _spin_timer > 0.0:
		_spin_timer = maxf(0.0, _spin_timer - delta)
		_model_pivot.rotation.y = (1.0 - _spin_timer / 0.55) * TAU
	elif _celebrate_mode:
		_model_pivot.rotation.y = sin(elapsed * 2.4) * 0.32
	else:
		_model_pivot.rotation.y = sin(elapsed * 1.4 + _ai_wobble_seed) * 0.14
	_model_pivot.rotation.x = 0.0
	_model_pivot.rotation.z = 0.0


func _animate_wings(delta: float, freq: float, sweep_back: float, amp: float) -> void:
	_flap_burst = maxf(0.0, _flap_burst - delta * 3.5)
	_flap_phase += delta * (freq + _flap_burst * 14.0)
	var flap := sin(_flap_phase) * (amp + _flap_burst * 0.25)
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
	rival_progress: float,
	race_time: float,
) -> void:
	if _cloud_cooldown > 0.0:
		_cloud_cooldown -= delta
	if _updraft_cooldown > 0.0:
		_updraft_cooldown -= delta
	if combo_timer > 0.0:
		combo_timer -= delta
		if combo_timer <= 0.0:
			combo_count = 0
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
		var ai_cmd := _compute_ai_steering(course, diff_cfg, elapsed, rival_progress)
		in_lat = ai_cmd.x
		in_alt = ai_cmd.y
		want_boost_tap = ai_cmd.z > 0.5
		want_boost_hold = false
		# Smooth kid-friendly rubber-banding so races stay close & exciting!
		var gap := progress - rival_progress  # >0 means AI is ahead
		if gap < -18.0:
			base_spd += clampf((-gap - 18.0) * 0.14, 0.0, float(diff_cfg["rubber_behind_boost"]))
		elif gap > 16.0:
			base_spd -= clampf((gap - 16.0) * 0.14, 0.0, float(diff_cfg["rubber_ahead_ease"]))

	# --- SIMPLE STEERING ALTITUDE ASSIST (for younger kids!) ---
	if not is_ai and simple_steering:
		var desired_alt := _find_assist_altitude(course)
		in_alt = clampf((desired_alt - altitude) * 0.42, -0.85, 0.85)

	# --- WING-FLAP / BOOST ACTION ---
	boost_energy = minf(1.0, boost_energy + delta * 0.18)
	if want_boost_tap and boost_energy >= 0.24 and not finished:
		boost_energy = maxf(0.0, boost_energy - 0.26)
		turbo_timer = maxf(turbo_timer, 0.65)
		turbo_power = maxf(turbo_power, 11.5)
		vel_alt = maxf(vel_alt, 5.2)
		_flap_burst = 1.0
		wing_boosted.emit(self, global_position)
	elif want_boost_hold and boost_energy > 0.05 and not finished:
		boost_energy = maxf(0.0, boost_energy - delta * 0.38)
		turbo_timer = maxf(turbo_timer, 0.15)
		turbo_power = maxf(turbo_power, 8.5)
		_flap_burst = maxf(_flap_burst, 0.45)

	# --- FORWARD SPEED (base + diving speedup + combo bonus + turbo!) ---
	var dive_bonus := clampf(-vel_alt * 0.65, -2.5, 6.5)
	var combo_bonus := float(mini(combo_count, 6)) * 1.45
	var target_spd := base_spd + dive_bonus + combo_bonus + turbo_power
	if finished:
		# Graceful coast past finish arch
		target_spd = base_spd * 0.55
	target_spd = clampf(target_spd, 14.0, max_spd + 10.0)

	var accel_rate := 5.8 if target_spd > forward_speed else 2.6
	forward_speed = lerpf(forward_speed, target_spd, minf(1.0, delta * accel_rate))

	# --- LATERAL & VERTICAL GLIDE PHYSICS ---
	var target_vlat := in_lat * 17.5
	vel_lat = lerpf(vel_lat, target_vlat, minf(1.0, delta * 7.2))
	lateral = clampf(lateral + vel_lat * delta, -12.5, 12.5)
	if absf(lateral) >= 12.4:
		vel_lat *= 0.4

	# Gentle aerodynamic gravity + soaring pitch lift
	var gravity := -7.2
	var lift_accel := in_alt * 21.5
	vel_alt += (gravity + lift_accel) * delta
	# Natural airy glide damping so fairies float gracefully instead of dropping like bricks!
	vel_alt = lerpf(vel_alt, in_alt * 11.5 - 1.35, minf(1.0, delta * 3.0))
	vel_alt = clampf(vel_alt, -13.0, 15.0)
	altitude += vel_alt * delta

	if altitude > 12.0:
		altitude = 12.0
		vel_alt = minf(vel_alt, 0.0)

	# Gentle warm updraft if dipping too low below the clouds (zero frustration!)
	if altitude < -5.6:
		altitude = -5.6
		vel_alt = 10.5
		if _updraft_cooldown <= 0.0:
			_updraft_cooldown = 1.4
			updraft_saved.emit(self)

	# Advance along spline!
	progress += forward_speed * delta

	# --- CHECK CLOUD-TO-CLOUD BOUNCE & CLOUD SHADOW ---
	_check_clouds_and_shadow(course)

	# --- CHECK SPEED RINGS ---
	if not finished:
		_check_rings(course)

	# --- CHECK FINISH LINE ---
	var finish_line_d := course.track_length - 28.0
	if not finished and progress >= finish_line_d:
		finished = true
		finish_time = race_time
		finished_race.emit(self, finish_time)

	# --- UPDATE WORLD TRANSFORM & EXPRESSIVE FLIGHT POSE ---
	var clamp_d := minf(progress, course.track_length - 1.0)
	global_position = course.track_to_world(clamp_d, lateral, altitude)
	var tb := course.track_basis(clamp_d)
	global_basis = tb

	# Graceful leaning Superman/Tinkerbell flight attitude!
	var speed_ratio := clampf((forward_speed - 20.0) / 36.0, 0.0, 1.0)
	var target_roll := clampf(-vel_lat * 0.042, -0.68, 0.68)
	var target_pitch := -0.68 - speed_ratio * 0.34 + clampf(vel_alt * 0.032, -0.25, 0.32)
	_roll_angle = lerpf(_roll_angle, target_roll, minf(1.0, delta * 8.5))
	_pitch_angle = lerpf(_pitch_angle, target_pitch, minf(1.0, delta * 7.5))
	_model_pivot.rotation = Vector3(_pitch_angle, 0.0, _roll_angle)
	_model_pivot.position.y = 0.0

	# Wing flapping: lively rapid beats while gliding, swept sleekly back during turbo!
	var wing_freq := 10.5 + speed_ratio * 6.5
	var sweep := clampf(turbo_power * 0.035 + speed_ratio * 0.22, 0.0, 0.65)
	var amp := lerpf(0.46, 0.24, clampf(turbo_power / 16.0, 0.0, 1.0))
	_animate_wings(delta, wing_freq, sweep, amp)

	# Update shimmering 3D Ribbon Trail right behind the fairy's wings!
	var trail_pos := global_position + tb.z * 0.75 + tb.y * 0.65
	var trail_right := (tb.x * cos(_roll_angle) + tb.y * sin(_roll_angle)).normalized()
	var width_scale := 0.85 + speed_ratio * 0.75 + (0.45 if turbo_timer > 0.0 else 0.0)
	_trail.push_sample(trail_pos, trail_right, width_scale, delta)


func _check_clouds_and_shadow(course: CourseBuilder) -> void:
	var best_shadow_y := -9999.0
	var has_shadow := false
	var shadow_pos := Vector3.ZERO

	for i in range(course.clouds.size()):
		var c: Dictionary = course.clouds[i]
		var cd := float(c["progress"])
		var dp := absf(progress - cd)
		if dp > 12.0:
			continue
		var clat := float(c["lateral"])
		var dl := absf(lateral - clat)
		var rad := float(c["radius"])
		var horiz := sqrt(dp * dp * 0.65 + dl * dl)
		if horiz < rad:
			var calt := float(c["altitude"])
			var ctop_world_y := (c["base_pos"] as Vector3).y + 0.12
			if altitude >= calt - 1.2 and ctop_world_y > best_shadow_y:
				best_shadow_y = ctop_world_y
				has_shadow = true
				shadow_pos = Vector3(global_position.x, ctop_world_y, global_position.z)

			# Trigger juicy cloud-to-cloud bounce when touching top surface!
			if _cloud_cooldown <= 0.0 and altitude <= calt + 1.35 and altitude >= calt - 1.25 and vel_alt <= 3.5:
				var is_boost := bool(c["is_boost"])
				altitude = calt + 1.38
				vel_alt = 12.8 if is_boost else 9.2
				turbo_timer = maxf(turbo_timer, 1.35 if is_boost else 0.55)
				turbo_power = maxf(turbo_power, 16.5 if is_boost else 7.2)
				boost_energy = minf(1.0, boost_energy + (0.55 if is_boost else 0.30))
				_cloud_cooldown = 0.38
				_flap_burst = 1.0
				course.animate_cloud_bounce(i)
				cloud_bounced.emit(self, is_boost, global_position)

	if has_shadow:
		_shadow_disc.visible = true
		_shadow_disc.global_position = shadow_pos
		var h_dist := clampf(global_position.y - shadow_pos.y, 0.0, 12.0)
		var sc := lerpf(1.0, 0.45, h_dist / 12.0)
		_shadow_disc.scale = Vector3(sc, 1.0, sc)
	else:
		_shadow_disc.visible = false


func _check_rings(course: CourseBuilder) -> void:
	var key := "passed_ai" if is_ai else "passed_player"
	for i in range(course.rings.size()):
		var r: Dictionary = course.rings[i]
		if bool(r[key]):
			continue
		var rd := float(r["progress"])
		if absf(progress - rd) > 4.2:
			continue
		var d_lat := lateral - float(r["lateral"])
		var d_alt := altitude - float(r["altitude"])
		var rad := float(r["radius"])
		if d_lat * d_lat + d_alt * d_alt <= rad * rad:
			var is_rb := bool(r["is_rainbow"])
			combo_count += 1
			max_combo = maxi(max_combo, combo_count)
			combo_timer = 5.2
			rings_collected += 1
			turbo_timer = maxf(turbo_timer, 2.15 if is_rb else 1.35)
			turbo_power = maxf(turbo_power, 20.0 if is_rb else 13.5)
			boost_energy = minf(1.0, boost_energy + (0.75 if is_rb else 0.42))
			_flap_burst = 1.0
			course.trigger_ring_flash(i, not is_ai)
			ring_passed.emit(self, is_rb, combo_count, r["pos"])


func _find_assist_altitude(course: CourseBuilder) -> float:
	"""Pick helpful target altitude toward upcoming ring or cloud for Simple Steering mode."""
	for r in course.rings:
		var d := float(r["progress"]) - progress
		if d > 4.0 and d < 46.0 and absf(float(r["lateral"]) - lateral) < 7.5:
			return float(r["altitude"])
	for c in course.clouds:
		var d := float(c["progress"]) - progress
		if d > 4.0 and d < 36.0 and absf(float(c["lateral"]) - lateral) < 6.0:
			return float(c["altitude"]) + 1.0
	return 2.4


func _compute_ai_steering(course: CourseBuilder, diff_cfg: Dictionary, elapsed: float, rival_progress: float) -> Vector3:
	var skill := float(diff_cfg["ai_ring_skill"])
	var found := false
	var t_lat := sin(elapsed * 0.9 + _ai_wobble_seed) * 3.5
	var t_alt := 2.4

	# Look ahead for the next speed ring!
	for idx in range(course.rings.size()):
		var r: Dictionary = course.rings[idx]
		var d := float(r["progress"]) - progress
		if d > 2.0 and d < 62.0:
			# Deterministic per-ring skill check so AI feels organic and occasionally misses a ring
			var h := fmod(absf(sin(float(idx * 17 + _ai_miss_seed) * 12.9898) * 43758.5453), 1.0)
			if h < skill:
				t_lat = float(r["lateral"]) + sin(elapsed * 1.8) * 0.85
				t_alt = float(r["altitude"])
			else:
				t_lat = float(r["lateral"]) + (4.2 if idx % 2 == 0 else -4.2)
				t_alt = float(r["altitude"]) - 1.2
			found = true
			break

	# Otherwise bounce happily from cloud to cloud!
	if not found:
		for c in course.clouds:
			var d := float(c["progress"]) - progress
			if d > 2.0 and d < 48.0:
				t_lat = float(c["lateral"])
				t_alt = float(c["altitude"]) + 0.8
				break

	_ai_target_lat = lerpf(_ai_target_lat, t_lat, 0.12)
	_ai_target_alt = lerpf(_ai_target_alt, t_alt, 0.12)

	var sx := clampf((_ai_target_lat - lateral) * 0.24, -0.92, 0.92)
	var sy := clampf((_ai_target_alt - altitude) * 0.34, -0.82, 0.85)
	var use_boost := 1.0 if (boost_energy > 0.78 and progress < rival_progress + 6.0 and not finished) else 0.0
	return Vector3(sx, sy, use_boost)
