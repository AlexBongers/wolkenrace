extends Node3D
class_name RaceWorld

# Main Wolkenrace 3D Game Controller:
# - Live 3D Start Screen diorama (both Sterrenvleugels & Regenboogvleugels hovering live!)
# - 3-2-1-GO launch, 60 FPS spline-assisted cloud racing with dynamic FOV + speedlines
# - Sparkle/cloud burst effects on bounces & rings + gentle tablet haptics
# - Celebratory 3D Trophy Podium with spinning winged golden trophy (or silver medal) & confetti!
# - Supports desktop keyboard, Bluetooth gamepad, multi-touch Android tablets & screenshot verification!

enum State { START, COUNTDOWN, RACING, FINISH_COAST, PODIUM, PAUSED }

var state: State = State.START
var data: GameData = GameData.new()
var audio: AudioManager
var course: CourseBuilder
var hud: RaceHUD
var touch: TouchControls
var cam: Camera3D

var player_fairy: FairyRacer
var ai_fairy: FairyRacer

# Start Showcase & Podium Props
var _showcase_ring: Node3D
var _podium_award: Node3D
var _confetti_particles: GPUParticles3D
var _burst_pool: Array[GPUParticles3D] = []
var _burst_idx: int = 0
var _scn_trophy_gold: PackedScene
var _scn_medal_silver: PackedScene
var _scn_ring_rainbow: PackedScene

# Timing & camera state
var _elapsed: float = 0.0
var _race_time: float = 0.0
var _countdown_timer: float = 0.0
var _countdown_step: int = 4
var _finish_coast_timer: float = 0.0
var _player_won: bool = true
var _newly_earned_trophy: bool = false
var _cam_shake: float = 0.0
var _cam_fov_boost: float = 0.0
var _cam_roll: float = 0.0
var _podium_orbit: float = 0.0
var _podium_center: Vector3 = Vector3.ZERO
var _speedline_rainbow: float = 0.0
var _prev_state_before_pause: State = State.RACING

# Screenshot self-test mode (triggered only via --screenshot-test CLI argument!)
var _screenshot_mode: bool = false
var _ss_phase: int = 0
var _ss_timer: float = 0.0


func _ready() -> void:
	data.load_save()

	_scn_trophy_gold = load("res://assets/models/trophy_gold.glb")
	_scn_medal_silver = load("res://assets/models/medal_silver.glb")
	_scn_ring_rainbow = load("res://assets/models/ring_rainbow.glb")

	audio = AudioManager.new()
	add_child(audio)
	audio.set_muted(data.music_muted)

	course = CourseBuilder.new()
	add_child(course)

	cam = Camera3D.new()
	cam.fov = 62.0
	cam.near = 0.25
	cam.far = 1400.0
	cam.current = true
	add_child(cam)

	hud = RaceHUD.new()
	add_child(hud)
	hud.fairy_chosen.connect(_on_fairy_chosen)
	hud.course_chosen.connect(_on_course_chosen)
	hud.difficulty_chosen.connect(_on_difficulty_chosen)
	hud.steering_toggled.connect(_on_steering_toggled)
	hud.mute_toggled.connect(_on_mute_toggled)
	hud.start_race_pressed.connect(_start_race)
	hud.resume_pressed.connect(_resume_from_pause)
	hud.restart_pressed.connect(_start_race)
	hud.next_course_pressed.connect(_on_next_course)
	hud.back_to_menu_pressed.connect(_enter_start_screen)

	touch = TouchControls.new()
	add_child(touch)
	touch.pause_pressed.connect(_toggle_pause)
	touch.set_simple_mode(data.simple_steering)

	_init_burst_pool()
	_init_confetti()

	player_fairy = FairyRacer.new()
	add_child(player_fairy)
	_connect_racer_signals(player_fairy)

	ai_fairy = FairyRacer.new()
	add_child(ai_fairy)
	_connect_racer_signals(ai_fairy)

	_rebuild_fairies()
	_enter_start_screen()

	# Check optional automated screenshot verification flag
	for arg in OS.get_cmdline_user_args():
		if arg == "--screenshot-test":
			_screenshot_mode = true
			_ss_phase = 0
			_ss_timer = 0.65
			get_window().unresizable = true
			get_window().size = Vector2i(1280, 720)
			audio.set_muted(true)
			touch.set_force_preview(true)


func _connect_racer_signals(r: FairyRacer) -> void:
	r.cloud_bounced.connect(_on_racer_cloud_bounced)
	r.ring_passed.connect(_on_racer_ring_passed)
	r.wing_boosted.connect(_on_racer_wing_boosted)
	r.updraft_saved.connect(_on_racer_updraft_saved)
	r.finished_race.connect(_on_racer_finished)


func _init_burst_pool() -> void:
	var pool_sz := 4 if GameData.is_mobile_device() else 6
	for i in range(pool_sz):
		var gp := GPUParticles3D.new()
		gp.one_shot = true
		gp.explosiveness = 0.92
		gp.amount = 18 if GameData.is_mobile_device() else 28
		gp.lifetime = 0.68
		gp.emitting = false
		var pm := ParticleProcessMaterial.new()
		pm.direction = Vector3(0, 1, 0)
		pm.spread = 180.0
		pm.initial_velocity_min = 4.0
		pm.initial_velocity_max = 11.0
		pm.gravity = Vector3(0, -4.5, 0)
		pm.scale_min = 0.22
		pm.scale_max = 0.55
		gp.process_material = pm

		var sph := SphereMesh.new()
		sph.radius = 0.35
		sph.height = 0.70
		sph.radial_segments = 6
		sph.rings = 4
		var sm := StandardMaterial3D.new()
		sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		sm.albedo_color = Color(1.0, 0.95, 0.50)
		sph.material = sm
		gp.draw_pass_1 = sph
		add_child(gp)
		_burst_pool.append(gp)


func _spawn_burst(pos: Vector3, col: Color) -> void:
	var gp := _burst_pool[_burst_idx]
	_burst_idx = (_burst_idx + 1) % _burst_pool.size()
	gp.global_position = pos
	var sm := (gp.draw_pass_1 as SphereMesh).material as StandardMaterial3D
	sm.albedo_color = col
	gp.restart()
	gp.emitting = true


func _init_confetti() -> void:
	_confetti_particles = GPUParticles3D.new()
	_confetti_particles.amount = 64 if GameData.is_mobile_device() else 110
	_confetti_particles.lifetime = 3.2
	_confetti_particles.emitting = false
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(6.5, 1.0, 5.0)
	pm.direction = Vector3(0, -1, 0)
	pm.spread = 35.0
	pm.initial_velocity_min = 1.5
	pm.initial_velocity_max = 3.6
	pm.gravity = Vector3(0, -1.8, 0)
	pm.angular_velocity_min = -180.0
	pm.angular_velocity_max = 180.0
	pm.scale_min = 0.16
	pm.scale_max = 0.34
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75, 1.0])
	grad.colors = PackedColorArray([
		Color(1.0, 0.88, 0.22),
		Color(1.0, 0.38, 0.66),
		Color(0.28, 0.86, 1.0),
		Color(0.36, 0.94, 0.56),
		Color(0.76, 0.44, 1.0),
	])
	var gtex := GradientTexture1D.new()
	gtex.gradient = grad
	pm.color_initial_ramp = gtex
	_confetti_particles.process_material = pm

	var quad := QuadMesh.new()
	quad.size = Vector2(0.45, 0.45)
	var qmat := StandardMaterial3D.new()
	qmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	qmat.vertex_color_use_as_albedo = true
	qmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	quad.material = qmat
	_confetti_particles.draw_pass_1 = quad
	add_child(_confetti_particles)


func _rebuild_fairies() -> void:
	player_fairy.setup(data.selected_fairy, false)
	ai_fairy.setup(GameData.other_fairy(data.selected_fairy), true)


func _clear_extra_props() -> void:
	if _showcase_ring and is_instance_valid(_showcase_ring):
		_showcase_ring.queue_free()
		_showcase_ring = null
	if _podium_award and is_instance_valid(_podium_award):
		_podium_award.queue_free()
		_podium_award = null
	_confetti_particles.emitting = false


func _enter_start_screen() -> void:
	state = State.START
	_clear_extra_props()
	course.build_course(data.selected_course)
	audio.play_music("menu")
	audio.update_wind_speed(0.0, false)
	touch.set_gameplay_visible(false)
	hud.show_mode("start")
	hud.refresh_menu_state(data)

	# Place both fairies prominently side-by-side above the sunny start cloud!
	# Star fairy ALWAYS on left, Rainbow fairy ALWAYS on right to match the two menu cards!
	var center := course.track_to_world(12.0, 0.0, 1.6)
	var star_racer := player_fairy if data.selected_fairy == GameData.FAIRY_STAR else ai_fairy
	var rb_racer := ai_fairy if data.selected_fairy == GameData.FAIRY_STAR else player_fairy
	star_racer.set_showcase_pose(center + Vector3(-2.05, 0.55, 0.0), 160.0)
	rb_racer.set_showcase_pose(center + Vector3( 2.05, 0.55, 0.0), -160.0)

	# Decorative rainbow ring framing them cleanly from slightly behind!
	_showcase_ring = _scn_ring_rainbow.instantiate() as Node3D
	_showcase_ring.position = center + Vector3(0.0, 1.55, -5.2)
	_showcase_ring.scale = Vector3(1.18, 1.18, 1.18)
	add_child(_showcase_ring)

	cam.fov = 50.0
	cam.global_position = center + Vector3(0.0, 1.65, 8.8)
	cam.look_at(center + Vector3(0.0, 0.65, 0.0), Vector3.UP)


func _on_fairy_chosen(fid: String) -> void:
	if data.selected_fairy == fid:
		return
	data.selected_fairy = fid
	data.save_progress()
	audio.play_sfx("fairy_select", 1.0, -2.0)
	_rebuild_fairies()
	_reposition_showcase_fairies()
	player_fairy.trigger_happy_spin()
	hud.refresh_menu_state(data)


func _reposition_showcase_fairies() -> void:
	var center := course.track_to_world(12.0, 0.0, 1.6)
	var star_racer := player_fairy if data.selected_fairy == GameData.FAIRY_STAR else ai_fairy
	var rb_racer := ai_fairy if data.selected_fairy == GameData.FAIRY_STAR else player_fairy
	star_racer.set_showcase_pose(center + Vector3(-2.05, 0.55, 0.0), 160.0)
	rb_racer.set_showcase_pose(center + Vector3( 2.05, 0.55, 0.0), -160.0)


func _on_course_chosen(cid: int) -> void:
	data.selected_course = clampi(cid, 0, GameData.COURSES.size() - 1)
	data.save_progress()
	audio.play_sfx("ui_click", 1.0 + cid * 0.08, -4.0)
	course.build_course(data.selected_course)
	_reposition_showcase_fairies()
	if _showcase_ring and is_instance_valid(_showcase_ring):
		var center := course.track_to_world(12.0, 0.0, 1.6)
		_showcase_ring.position = center + Vector3(0.0, 1.55, -5.2)
		cam.global_position = center + Vector3(0.0, 1.65, 8.8)
		cam.look_at(center + Vector3(0.0, 0.65, 0.0), Vector3.UP)
	hud.refresh_menu_state(data)


func _on_difficulty_chosen(did: int) -> void:
	data.selected_difficulty = clampi(did, 0, GameData.DIFFICULTIES.size() - 1)
	data.save_progress()
	audio.play_sfx("ui_click", 0.95 + did * 0.12, -4.0)
	hud.refresh_menu_state(data)


func _on_steering_toggled(_unused: bool) -> void:
	data.simple_steering = not data.simple_steering
	data.save_progress()
	touch.set_simple_mode(data.simple_steering)
	audio.play_sfx("ui_click", 1.08, -4.0)
	hud.refresh_menu_state(data)


func _on_mute_toggled() -> void:
	data.music_muted = not data.music_muted
	data.save_progress()
	audio.set_muted(data.music_muted)
	audio.play_sfx("ui_click", 1.0, -4.0)
	hud.refresh_menu_state(data)


func _on_next_course() -> void:
	data.selected_course = mini(data.selected_course + 1, GameData.COURSES.size() - 1)
	data.save_progress()
	_start_race()


func _start_race() -> void:
	_clear_extra_props()
	course.build_course(data.selected_course)
	course.reset_ring_states()

	player_fairy.reset_for_race(course, -2.4)
	ai_fairy.reset_for_race(course, 2.4)

	state = State.COUNTDOWN
	_race_time = 0.0
	_countdown_timer = 2.65
	_countdown_step = 4
	_cam_shake = 0.0
	_cam_fov_boost = 0.0
	_cam_roll = 0.0
	_speedline_rainbow = 0.0

	var cfg: Dictionary = GameData.COURSES[data.selected_course]
	audio.play_music(str(cfg["music"]))
	hud.show_mode("race")
	touch.set_simple_mode(data.simple_steering)
	touch.set_gameplay_visible(true)

	# Snap camera neatly behind player fairy for countdown!
	var f := course.sample_frame(player_fairy.progress)
	cam.global_position = player_fairy.global_position - (f["forward"] as Vector3) * 8.2 + Vector3.UP * 3.4
	cam.look_at(player_fairy.global_position + (f["forward"] as Vector3) * 18.0 + Vector3.UP * 1.2, Vector3.UP)
	cam.fov = 62.0


func _toggle_pause() -> void:
	if state == State.RACING or state == State.COUNTDOWN:
		_prev_state_before_pause = state
		state = State.PAUSED
		audio.update_wind_speed(0.0, false)
		touch.set_gameplay_visible(false)
		hud.refresh_menu_state(data)
		hud.show_mode("pause")
	elif state == State.PAUSED:
		_resume_from_pause()


func _resume_from_pause() -> void:
	if state != State.PAUSED:
		return
	state = _prev_state_before_pause
	hud.show_mode("race")
	touch.set_gameplay_visible(true)
	audio.play_sfx("ui_click", 1.05, -4.0)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		if state == State.RACING or state == State.COUNTDOWN or state == State.PAUSED:
			_toggle_pause()


func _read_player_inputs() -> Dictionary:
	var steer := Vector2.ZERO
	var boost_tap := false
	var boost_hold := false

	# Keyboard (WASD / Arrow keys + Space/Shift for Boost)
	var kx := Input.get_axis("ui_left", "ui_right")
	if Input.is_key_pressed(KEY_A):
		kx -= 1.0
	if Input.is_key_pressed(KEY_D):
		kx += 1.0
	var ky := Input.get_axis("ui_down", "ui_up")
	if Input.is_key_pressed(KEY_W):
		ky += 1.0
	if Input.is_key_pressed(KEY_S):
		ky -= 1.0

	# Bluetooth Gamepad support!
	if Input.get_connected_joypads().size() > 0:
		var jx := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
		var jy := -Input.get_joy_axis(0, JOY_AXIS_LEFT_Y)
		if absf(jx) > 0.14:
			kx = jx
		if absf(jy) > 0.14:
			ky = jy
		if Input.is_joy_button_pressed(0, JOY_BUTTON_A) or Input.is_joy_button_pressed(0, JOY_BUTTON_RIGHT_SHOULDER):
			boost_hold = true

	steer = Vector2(clampf(kx, -1.0, 1.0), clampf(ky, -1.0, 1.0))

	if Input.is_action_just_pressed("ui_accept") or Input.is_action_just_pressed("ui_select"):
		boost_tap = true
	if Input.is_key_pressed(KEY_SPACE) or Input.is_key_pressed(KEY_SHIFT):
		boost_hold = true

	# Multi-touch overrides when touched!
	if touch.steer_vector.length() > 0.05:
		steer = touch.steer_vector
	if touch.consume_boost_tap():
		boost_tap = true
	if touch.boost_held:
		boost_hold = true

	return {"steer": steer, "boost_tap": boost_tap, "boost_hold": boost_hold}


func _process(delta: float) -> void:
	var dt := minf(delta, 0.05)
	_elapsed += dt

	if _screenshot_mode:
		_step_screenshot_sequence(dt)

	if state == State.PAUSED:
		return

	course.update_animations(dt, _elapsed)

	match state:
		State.START:
			_process_start(dt)
		State.COUNTDOWN:
			_process_countdown(dt)
		State.RACING:
			_process_racing(dt)
		State.FINISH_COAST:
			_process_finish_coast(dt)
		State.PODIUM:
			_process_podium(dt)


func _process_start(dt: float) -> void:
	player_fairy.update_idle_animation(dt, _elapsed, 0.18)
	ai_fairy.update_idle_animation(dt, _elapsed, 0.18)
	if _showcase_ring and is_instance_valid(_showcase_ring):
		_showcase_ring.rotation.z += dt * 0.22
	# Gentle breathing camera drift on start screen
	var center := course.track_to_world(12.0, 0.0, 1.6)
	var sway := Vector3(sin(_elapsed * 0.45) * 0.42, sin(_elapsed * 0.7) * 0.12, 0.0)
	cam.global_position = center + Vector3(0.0, 1.65, 8.8) + sway
	cam.look_at(center + Vector3(0.0, 0.65, 0.0), Vector3.UP)


func _process_countdown(dt: float) -> void:
	player_fairy.update_idle_animation(dt, _elapsed, 0.14)
	ai_fairy.update_idle_animation(dt, _elapsed, 0.14)

	_countdown_timer -= dt
	var step := int(ceil(_countdown_timer))
	if step < _countdown_step and step >= 1:
		_countdown_step = step
		hud.set_countdown_text(str(step), Color(1.0, 0.94, 0.32))
		audio.play_sfx("countdown_tick", 0.96 + (3 - step) * 0.08, -2.0)

	# Keep camera locked cleanly behind player ready to launch!
	var f := course.sample_frame(player_fairy.progress)
	var target_cam := player_fairy.global_position - (f["forward"] as Vector3) * 8.2 + Vector3.UP * 3.2
	cam.global_position = cam.global_position.lerp(target_cam, minf(1.0, dt * 6.0))
	cam.look_at(player_fairy.global_position + (f["forward"] as Vector3) * 20.0 + Vector3.UP * 1.1, Vector3.UP)

	if _countdown_timer <= 0.0:
		state = State.RACING
		hud.set_countdown_text("GO!", Color(0.36, 1.0, 0.54))
		audio.play_sfx("countdown_go", 1.0, -1.0)
		player_fairy.turbo_timer = 0.85
		player_fairy.turbo_power = 9.5
		ai_fairy.turbo_timer = 0.75
		ai_fairy.turbo_power = 8.5
		get_tree().create_timer(0.75).timeout.connect(func():
			if state == State.RACING:
				hud.set_countdown_text("")
		)


func _process_racing(dt: float) -> void:
	_race_time += dt
	var diff_cfg: Dictionary = GameData.DIFFICULTIES[data.selected_difficulty]
	var inp := _read_player_inputs()

	player_fairy.step_race(
		dt, _elapsed, course, diff_cfg,
		inp["steer"], inp["boost_tap"], inp["boost_hold"],
		data.simple_steering, ai_fairy.progress, _race_time
	)
	ai_fairy.step_race(
		dt, _elapsed, course, diff_cfg,
		Vector2.ZERO, false, false,
		false, player_fairy.progress, _race_time
	)

	_update_race_camera_and_fx(dt, diff_cfg)

	var finish_d := course.track_length - 28.0
	touch.set_boost_charge(player_fairy.boost_energy)
	hud.update_race_hud(
		dt,
		player_fairy.progress, ai_fairy.progress, finish_d,
		data.selected_fairy, player_fairy.combo_count, player_fairy.boost_energy,
		cam, ai_fairy.global_position
	)


func _process_finish_coast(dt: float) -> void:
	var diff_cfg: Dictionary = GameData.DIFFICULTIES[data.selected_difficulty]
	player_fairy.step_race(dt, _elapsed, course, diff_cfg, Vector2.ZERO, false, false, true, ai_fairy.progress, _race_time)
	ai_fairy.step_race(dt, _elapsed, course, diff_cfg, Vector2.ZERO, false, false, false, player_fairy.progress, _race_time)
	_update_race_camera_and_fx(dt, diff_cfg)

	_finish_coast_timer -= dt
	if _finish_coast_timer <= 0.0:
		_enter_podium()


func _update_race_camera_and_fx(dt: float, diff_cfg: Dictionary) -> void:
	var f := course.sample_frame(minf(player_fairy.progress, course.track_length - 1.0))
	var fwd: Vector3 = f["forward"]
	var right: Vector3 = f["right"]

	var base_spd := float(diff_cfg["player_base_speed"])
	var max_spd := float(diff_cfg["player_max_speed"])
	var speed_norm := clampf((player_fairy.forward_speed - base_spd * 0.72) / maxf(max_spd - base_spd * 0.72, 10.0), 0.0, 1.3)

	# Dynamic FOV: widens thrillingly as speed & ring combos soar!
	_cam_fov_boost = lerpf(_cam_fov_boost, 0.0, minf(1.0, dt * 3.5))
	var target_fov := 62.0 + clampf(speed_norm, 0.0, 1.15) * 18.0 + _cam_fov_boost
	cam.fov = lerpf(cam.fov, clampf(target_fov, 60.0, 88.0), minf(1.0, dt * 6.5))

	# Smooth spring-follow camera slightly pulled back during boost so trails & wings shine!
	var pull_back := 8.0 + speed_norm * 1.4
	var desired_pos := player_fairy.global_position - fwd * pull_back + Vector3.UP * (3.05 - clampf(player_fairy.vel_alt * 0.04, -0.5, 0.7)) - right * (player_fairy.vel_lat * 0.04)
	cam.global_position = cam.global_position.lerp(desired_pos, minf(1.0, dt * 9.5))

	# Subtle camera punch shake on ring/boost cloud
	if _cam_shake > 0.0:
		_cam_shake = maxf(0.0, _cam_shake - dt * 3.8)
		cam.global_position += Vector3(
			sin(_elapsed * 58.0) * _cam_shake * 0.22,
			cos(_elapsed * 64.0) * _cam_shake * 0.18,
			0.0
		)

	var look_target := player_fairy.global_position + fwd * 22.0 + Vector3.UP * 1.05
	cam.look_at(look_target, Vector3.UP)
	# Subtle exciting camera roll into turns!
	_cam_roll = lerpf(_cam_roll, clampf(-player_fairy.vel_lat * 0.0085, -0.14, 0.14), minf(1.0, dt * 6.0))
	cam.rotate_object_local(Vector3.BACK, _cam_roll)

	# Speedlines shader intensity & wind audio!
	_speedline_rainbow = maxf(0.0, _speedline_rainbow - dt * 0.85)
	var sl_int := clampf((speed_norm - 0.38) * 1.15 + (0.35 if player_fairy.turbo_timer > 0.0 else 0.0), 0.0, 1.0)
	var tint := Color(1.0, 0.96, 0.74) if data.selected_fairy == GameData.FAIRY_STAR else Color(1.0, 0.86, 0.98)
	hud.set_speedlines(sl_int, tint, _speedline_rainbow)
	audio.update_wind_speed(clampf(speed_norm, 0.0, 1.1), state == State.RACING)


func _enter_podium() -> void:
	state = State.PODIUM
	touch.set_gameplay_visible(false)
	audio.update_wind_speed(0.0, false)
	audio.duck_music_for_fanfare(2.8)
	if _player_won:
		audio.play_sfx("victory_fanfare", 1.0, -0.5)
	else:
		audio.play_sfx("second_place", 1.0, -1.0)

	# Place both fairies + spinning 3D Golden Trophy (or Silver Medal) right in front of the Rainbow Finish Arch!
	var fin_d := course.track_length - 12.0
	_podium_center = course.track_to_world(fin_d, 0.0, -0.3)
	var tb := course.track_basis(fin_d)
	# Look back from ahead of the podium toward the rainbow finish arch behind them!
	var yaw_toward_cam := rad_to_deg(atan2(tb.z.x, tb.z.z))

	var winner := player_fairy if _player_won else ai_fairy
	var runner_up := ai_fairy if _player_won else player_fairy

	winner.set_podium_pose(_podium_center + tb.x * -1.45 + Vector3.UP * 0.55, yaw_toward_cam - 16.0, true)
	runner_up.set_podium_pose(_podium_center + tb.x * 2.10 + tb.z * 0.8 + Vector3.UP * 0.35, yaw_toward_cam + 22.0, false)

	_podium_award = (_scn_trophy_gold if _player_won else _scn_medal_silver).instantiate() as Node3D
	_podium_award.position = _podium_center + tb.x * 0.28 + Vector3.UP * 0.35
	_podium_award.scale = Vector3(1.22, 1.22, 1.22) if _player_won else Vector3(1.12, 1.12, 1.12)
	add_child(_podium_award)

	_confetti_particles.global_position = _podium_center + Vector3.UP * 5.8
	_confetti_particles.emitting = true
	_podium_orbit = 0.0

	var f0 := course.sample_frame(fin_d)
	var fwd0 := f0["forward"] as Vector3
	cam.fov = 50.0
	cam.global_position = _podium_center + fwd0 * 6.0 + Vector3.UP * 1.95
	cam.look_at(_podium_center + Vector3.UP * 1.35, Vector3.UP)

	hud.show_finish_summary(
		_player_won,
		data.selected_course,
		player_fairy.finish_time,
		player_fairy.rings_collected,
		player_fairy.max_combo,
		_newly_earned_trophy
	)


func _process_podium(dt: float) -> void:
	player_fairy.update_idle_animation(dt, _elapsed, 0.16)
	ai_fairy.update_idle_animation(dt, _elapsed, 0.14)
	if _podium_award and is_instance_valid(_podium_award):
		_podium_award.rotation.y += dt * 1.35
		_podium_award.position.y = _podium_center.y + 0.35 + sin(_elapsed * 2.6) * 0.14

	_podium_orbit += dt * 0.28
	var f := course.sample_frame(course.track_length - 12.0)
	var fwd_dir := f["forward"] as Vector3
	var right_dir := f["right"] as Vector3
	var cam_offset := (fwd_dir * cos(sin(_podium_orbit) * 0.36) + right_dir * sin(sin(_podium_orbit) * 0.36)) * 6.0 + Vector3.UP * 1.95
	cam.fov = lerpf(cam.fov, 50.0, minf(1.0, dt * 4.0))
	cam.global_position = cam.global_position.lerp(_podium_center + cam_offset, minf(1.0, dt * 5.0))
	cam.look_at(_podium_center + Vector3.UP * 1.35, Vector3.UP)


# ==================== RACER EVENT CALLBACKS ====================

func _on_racer_cloud_bounced(racer: FairyRacer, is_boost: bool, pos: Vector3) -> void:
	_spawn_burst(pos, Color(1.0, 0.88, 0.30) if is_boost else Color(0.96, 0.99, 1.0))
	if racer == player_fairy:
		audio.play_sfx("cloud_boost" if is_boost else "cloud_bounce", 1.0, -1.5 if is_boost else -3.0)
		if is_boost:
			_cam_fov_boost = maxf(_cam_fov_boost, 8.5)
			_cam_shake = maxf(_cam_shake, 0.65)
			hud.show_callout("TURBO WOLK!", Color(1.0, 0.90, 0.26))
			_vibrate(45)
		else:
			_vibrate(22)


func _on_racer_ring_passed(racer: FairyRacer, is_rainbow: bool, combo: int, pos: Vector3) -> void:
	_spawn_burst(pos, Color(1.0, 0.48, 0.84) if is_rainbow else Color(1.0, 0.92, 0.32))
	if racer == player_fairy:
		audio.play_ring_pass(is_rainbow, combo)
		_cam_fov_boost = maxf(_cam_fov_boost, 12.0 if is_rainbow else 7.5)
		_cam_shake = maxf(_cam_shake, 0.85 if is_rainbow else 0.45)
		if is_rainbow:
			_speedline_rainbow = 1.0
			hud.show_callout("REGENBOOG TURBO!", Color(1.0, 0.72, 0.96))
			_vibrate(60)
		else:
			if combo >= 3:
				hud.show_callout("COMBO x%d!" % combo, Color(1.0, 0.94, 0.36))
			_vibrate(28)


func _on_racer_wing_boosted(racer: FairyRacer, pos: Vector3) -> void:
	_spawn_burst(pos, Color(0.54, 0.86, 1.0) if racer.fairy_type == GameData.FAIRY_STAR else Color(1.0, 0.66, 0.88))
	if racer == player_fairy:
		audio.play_sfx("wing_flap", 1.0, -3.0)
		_cam_fov_boost = maxf(_cam_fov_boost, 5.5)
		_vibrate(20)


func _on_racer_updraft_saved(racer: FairyRacer) -> void:
	if racer == player_fairy:
		audio.play_sfx("updraft", 1.0, -3.0)
		hud.show_callout("OPWAARTSE WIND!", Color(0.68, 0.95, 1.0))


func _on_racer_finished(racer: FairyRacer, finish_time: float) -> void:
	if state != State.RACING:
		return
	if racer == player_fairy:
		_player_won = (not ai_fairy.finished) or (finish_time <= ai_fairy.finish_time)
		_newly_earned_trophy = data.record_finish(data.selected_course, _player_won, finish_time)
		_spawn_burst(player_fairy.global_position, Color(1.0, 0.90, 0.25))
		_vibrate(90 if _player_won else 45)
		state = State.FINISH_COAST
		_finish_coast_timer = 1.05
		hud.set_countdown_text("FINISH!", Color(1.0, 0.92, 0.28))


func _vibrate(ms: int) -> void:
	if GameData.is_mobile_device():
		Input.vibrate_handheld(ms)


# ==================== AUTOMATED VISUAL VERIFICATION HOOK ====================

func _step_screenshot_sequence(dt: float) -> void:
	_ss_timer -= dt
	if _ss_timer > 0.0:
		return
	var out_dir := "/home/exl999/.gemini/antigravity/scratch/wolkenrace/blender/previews"
	if _ss_phase == 0:
		_save_viewport_png(out_dir + "/game_01_start.png")
		_start_race()
		state = State.RACING
		hud.set_countdown_text("")
		# Teleport mid-track right approaching a ring & cloud with AI visible ahead!
		player_fairy.progress = 116.0
		player_fairy.lateral = -0.8
		player_fairy.altitude = 3.2
		player_fairy.forward_speed = 46.0
		player_fairy.turbo_timer = 1.2
		player_fairy.combo_count = 3
		ai_fairy.progress = 132.0
		ai_fairy.lateral = 1.8
		ai_fairy.altitude = 3.4
		ai_fairy.forward_speed = 40.0
		_ss_phase = 1
		_ss_timer = 0.55
	elif _ss_phase == 1:
		_save_viewport_png(out_dir + "/game_02_sunny_race.png")
		# Test Course 3 (Starry Night) with Rainbow Fairy!
		data.selected_fairy = GameData.FAIRY_RAINBOW
		data.selected_course = 2
		_rebuild_fairies()
		_start_race()
		state = State.RACING
		hud.set_countdown_text("")
		player_fairy.progress = 195.0
		player_fairy.lateral = 1.0
		player_fairy.altitude = 3.6
		player_fairy.forward_speed = 50.0
		player_fairy.turbo_timer = 1.4
		_speedline_rainbow = 0.9
		ai_fairy.progress = 210.0
		ai_fairy.lateral = -1.6
		ai_fairy.altitude = 3.8
		ai_fairy.forward_speed = 42.0
		player_fairy._trail.reset_trail()
		ai_fairy._trail.reset_trail()
		_ss_phase = 2
		_ss_timer = 0.55
	elif _ss_phase == 2:
		_save_viewport_png(out_dir + "/game_03_starry_race.png")
		# Test Victory Trophy Podium!
		data.selected_course = 0
		course.build_course(0)
		_player_won = true
		_newly_earned_trophy = true
		player_fairy.finish_time = 46.8
		player_fairy.rings_collected = 18
		player_fairy.max_combo = 5
		_enter_podium()
		_ss_phase = 3
		_ss_timer = 0.85
	elif _ss_phase == 3:
		_save_viewport_png(out_dir + "/game_04_podium_trophy.png")
		get_tree().quit(0)


func _save_viewport_png(path: String) -> void:
	var img := get_viewport().get_texture().get_image()
	if img:
		img.save_png(path)
		print("[SCREENSHOT] Saved ", path)
