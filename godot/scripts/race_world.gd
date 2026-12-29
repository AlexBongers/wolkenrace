extends Node3D
class_name RaceWorld

# Main Wolkenrace 3D Controller (v4 — Lean, Silky, 100% Blender Assets, Built-in FPS Benchmark!):
# - Live 3D Start Showcase with both v4 Blender fairies & spinning Rainbow Ring
# - Frame-rate independent exponential spring chase camera with curve look-ahead & dynamic FOV
# - Blender 3D star burst & confetti particle meshes (zero raw Godot meshes!)
# - Sculpted Blender 1e/2e Award Podium Stand + gleaming Golden Winged Trophy ceremony
# - Supports --screenshot-test, --benchmark (live FPS/drawcall profiler), and Android telemetry!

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

var _showcase_ring: Node3D
var _podium_award: Node3D
var _confetti_particles: GPUParticles3D
var _burst_pool: Array[GPUParticles3D] = []
var _burst_idx: int = 0
var _scn_trophy_gold: PackedScene
var _scn_medal_silver: PackedScene
var _scn_ring_rainbow: PackedScene
var _cached_star_mesh: Mesh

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

# Automated Screenshot & Live FPS Benchmark Modes
var _screenshot_mode: bool = false
var _ss_phase: int = 0
var _ss_timer: float = 0.0

var _benchmark_mode: bool = false
var _bench_course: int = 0
var _bench_phase_t: float = 0.0
var _bench_warmup: float = 0.8
var _bench_dts: PackedFloat32Array = PackedFloat32Array()
var _fps_log_accum: float = 0.0


static func _exp_alpha(rate: float, dt: float) -> float:
	return 1.0 - exp(-rate * dt)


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


func _ready() -> void:
	data.load_save()

	_scn_trophy_gold = load("res://assets/models/trophy_gold.glb")
	_scn_medal_silver = load("res://assets/models/medal_silver.glb")
	_scn_ring_rainbow = load("res://assets/models/ring_rainbow.glb")
	var star_scn := load("res://assets/models/sky_star.glb") as PackedScene
	_cached_star_mesh = _extract_first_mesh(star_scn)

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

	for arg in OS.get_cmdline_user_args():
		if arg == "--screenshot-test":
			_screenshot_mode = true
			_ss_phase = 0
			_ss_timer = 0.65
			get_window().unresizable = true
			get_window().size = Vector2i(1280, 720)
			audio.set_muted(true)
			touch.set_force_preview(true)
		elif arg == "--benchmark":
			_benchmark_mode = true
			_bench_course = 0
			_bench_phase_t = 0.0
			_bench_warmup = 0.8
			get_window().unresizable = true
			get_window().size = Vector2i(1280, 720)
			audio.set_muted(true)
			touch.set_force_preview(true)
			hud.set_fps_visible(true)
			_start_benchmark_course(0)
		elif arg == "--show-fps":
			hud.set_fps_visible(true)


func _connect_racer_signals(r: FairyRacer) -> void:
	r.cloud_bounced.connect(_on_racer_cloud_bounced)
	r.ring_passed.connect(_on_racer_ring_passed)
	r.star_collected.connect(_on_racer_star_collected)
	r.wing_boosted.connect(_on_racer_wing_boosted)
	r.updraft_saved.connect(_on_racer_updraft_saved)
	r.slipstream_triggered.connect(_on_racer_slipstream)
	r.finished_race.connect(_on_racer_finished)


func _init_burst_pool() -> void:
	"""3D Blender Star Burst Pool (zero raw Godot SphereMesh!)."""
	var pool_sz := 4 if GameData.is_mobile_device() else 6
	for i in range(pool_sz):
		var gp := GPUParticles3D.new()
		gp.one_shot = true
		gp.explosiveness = 0.92
		gp.amount = 14 if GameData.is_mobile_device() else 22
		gp.lifetime = 0.65
		gp.emitting = false
		var pm := ParticleProcessMaterial.new()
		pm.direction = Vector3(0, 1, 0)
		pm.spread = 180.0
		pm.initial_velocity_min = 4.0
		pm.initial_velocity_max = 10.5
		pm.gravity = Vector3(0, -4.5, 0)
		pm.angular_velocity_min = -240.0
		pm.angular_velocity_max = 240.0
		pm.scale_min = 0.25
		pm.scale_max = 0.52
		gp.process_material = pm
		if _cached_star_mesh:
			gp.draw_pass_1 = _cached_star_mesh
		add_child(gp)
		_burst_pool.append(gp)


func _spawn_burst(pos: Vector3) -> void:
	var gp := _burst_pool[_burst_idx]
	_burst_idx = (_burst_idx + 1) % _burst_pool.size()
	gp.global_position = pos
	gp.restart()
	gp.emitting = true


func _init_confetti() -> void:
	"""3D Blender Star Confetti Shower for the Victory Podium!"""
	_confetti_particles = GPUParticles3D.new()
	_confetti_particles.amount = 48 if GameData.is_mobile_device() else 84
	_confetti_particles.lifetime = 3.2
	_confetti_particles.emitting = false
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(6.0, 1.0, 4.5)
	pm.direction = Vector3(0, -1, 0)
	pm.spread = 35.0
	pm.initial_velocity_min = 1.4
	pm.initial_velocity_max = 3.4
	pm.gravity = Vector3(0, -1.6, 0)
	pm.angular_velocity_min = -180.0
	pm.angular_velocity_max = 180.0
	pm.scale_min = 0.24
	pm.scale_max = 0.48
	_confetti_particles.process_material = pm
	if _cached_star_mesh:
		_confetti_particles.draw_pass_1 = _cached_star_mesh
	add_child(_confetti_particles)


func _rebuild_fairies() -> void:
	player_fairy.setup(data.selected_fairy, false)
	ai_fairy.setup(GameData.other_fairy(data.selected_fairy), true)


func _clear_extra_props() -> void:
	if _showcase_ring and is_instance_valid(_showcase_ring):
		remove_child(_showcase_ring)
		_showcase_ring.queue_free()
		_showcase_ring = null
	if _podium_award and is_instance_valid(_podium_award):
		remove_child(_podium_award)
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

	var center := course.track_to_world(12.0, 0.0, 1.6)
	var star_racer := player_fairy if data.selected_fairy == GameData.FAIRY_STAR else ai_fairy
	var rb_racer := ai_fairy if data.selected_fairy == GameData.FAIRY_STAR else player_fairy
	star_racer.set_showcase_pose(center + Vector3(-2.15, 0.50, 0.0), 160.0)
	rb_racer.set_showcase_pose(center + Vector3( 2.15, 0.50, 0.0), -160.0)

	_showcase_ring = _scn_ring_rainbow.instantiate() as Node3D
	_showcase_ring.position = center + Vector3(0.0, 1.55, -5.2)
	_showcase_ring.scale = Vector3(1.18, 1.18, 1.18)
	add_child(_showcase_ring)

	cam.fov = 50.0
	cam.global_position = center + Vector3(0.0, 1.65, 9.0)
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
	star_racer.set_showcase_pose(center + Vector3(-2.15, 0.50, 0.0), 160.0)
	rb_racer.set_showcase_pose(center + Vector3( 2.15, 0.50, 0.0), -160.0)


func _on_course_chosen(cid: int) -> void:
	data.selected_course = clampi(cid, 0, GameData.COURSES.size() - 1)
	data.save_progress()
	audio.play_sfx("ui_click", 1.0 + cid * 0.08, -4.0)
	course.build_course(data.selected_course)
	_reposition_showcase_fairies()
	if _showcase_ring and is_instance_valid(_showcase_ring):
		var center := course.track_to_world(12.0, 0.0, 1.6)
		_showcase_ring.position = center + Vector3(0.0, 1.55, -5.2)
		cam.global_position = center + Vector3(0.0, 1.65, 9.0)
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
	course.reset_collectibles_and_rings()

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
	# In automated benchmark mode, fly actively through rings & clouds so full gameplay is profiled!
	if _benchmark_mode:
		var ai_steer := player_fairy._compute_ai_steering(course, GameData.DIFFICULTIES[1], _elapsed, ai_fairy.progress)
		return {"steer": Vector2(ai_steer.x, ai_steer.y), "boost_tap": ai_steer.z > 0.5, "boost_hold": false}

	var steer := Vector2.ZERO
	var boost_tap := false
	var boost_hold := false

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

	if touch.steer_vector.length() > 0.05:
		steer = touch.steer_vector
	if touch.consume_boost_tap():
		boost_tap = true
	if touch.boost_held:
		boost_hold = true

	return {"steer": steer, "boost_tap": boost_tap, "boost_hold": boost_hold}


func _process(delta: float) -> void:
	var raw_dt := delta
	var dt := minf(delta, 0.05)
	_elapsed += dt

	# Periodic FPS readout for Android logcat & live FPS badge!
	_fps_log_accum += raw_dt
	if _fps_log_accum >= 0.5:
		var fps_now := Engine.get_frames_per_second()
		hud.update_fps_text(fps_now)
		if OS.has_feature("android") or _benchmark_mode:
			var dc := Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
			var prims := Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
			print("[WOLKENRACE_PERF] state=%d course=%d fps=%d draw_calls=%d prims=%d" % [int(state), data.selected_course, fps_now, int(dc), int(prims)])
		_fps_log_accum = 0.0

	if _screenshot_mode:
		_step_screenshot_sequence(dt)
	elif _benchmark_mode:
		_step_benchmark(raw_dt)

	if state == State.PAUSED:
		return

	var focus_prog := 0.0
	if state == State.PODIUM:
		focus_prog = course.track_length
	elif state == State.RACING or state == State.FINISH_COAST or state == State.COUNTDOWN:
		focus_prog = player_fairy.progress
	course.update_animations(dt, _elapsed, focus_prog, true)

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
	player_fairy.update_idle_animation(dt, _elapsed, 0.16)
	ai_fairy.update_idle_animation(dt, _elapsed, 0.16)
	if _showcase_ring and is_instance_valid(_showcase_ring):
		_showcase_ring.rotation.z += dt * 0.22
	var center := course.track_to_world(12.0, 0.0, 1.6)
	var sway := Vector3(sin(_elapsed * 0.45) * 0.40, sin(_elapsed * 0.7) * 0.12, 0.0)
	cam.global_position = center + Vector3(0.0, 1.65, 9.0) + sway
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

	var f := course.sample_frame(player_fairy.progress)
	var target_cam := player_fairy.global_position - (f["forward"] as Vector3) * 8.2 + Vector3.UP * 3.2
	cam.global_position = cam.global_position.lerp(target_cam, _exp_alpha(6.5, dt))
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

	player_fairy.step_race(dt, _elapsed, course, diff_cfg, inp["steer"], inp["boost_tap"], inp["boost_hold"], data.simple_steering, ai_fairy, _race_time)
	ai_fairy.step_race(dt, _elapsed, course, diff_cfg, Vector2.ZERO, false, false, false, player_fairy, _race_time)

	_update_race_camera_and_fx(dt, diff_cfg)

	var finish_d := course.track_length - 28.0
	touch.set_boost_charge(player_fairy.boost_energy)
	hud.update_race_hud(
		dt, player_fairy.progress, ai_fairy.progress, finish_d,
		data.selected_fairy, player_fairy.stars_collected, player_fairy.combo_count,
		player_fairy.boost_energy, cam, ai_fairy.global_position
	)


func _process_finish_coast(dt: float) -> void:
	var diff_cfg: Dictionary = GameData.DIFFICULTIES[data.selected_difficulty]
	player_fairy.step_race(dt, _elapsed, course, diff_cfg, Vector2.ZERO, false, false, true, ai_fairy, _race_time)
	ai_fairy.step_race(dt, _elapsed, course, diff_cfg, Vector2.ZERO, false, false, false, player_fairy, _race_time)
	_update_race_camera_and_fx(dt, diff_cfg)

	_finish_coast_timer -= dt
	if _finish_coast_timer <= 0.0:
		_enter_podium()


func _update_race_camera_and_fx(dt: float, diff_cfg: Dictionary) -> void:
	var p_d := minf(player_fairy.progress, course.track_length - 1.0)
	var f := course.sample_frame(p_d)
	var f_ahead := course.sample_frame(minf(p_d + 24.0, course.track_length - 1.0))
	var fwd: Vector3 = f["forward"]
	var right: Vector3 = f["right"]

	var base_spd := float(diff_cfg["player_base_speed"])
	var max_spd := float(diff_cfg["player_max_speed"])
	var speed_norm := clampf((player_fairy.forward_speed - base_spd * 0.72) / maxf(max_spd - base_spd * 0.72, 10.0), 0.0, 1.3)

	_cam_fov_boost = lerpf(_cam_fov_boost, 0.0, _exp_alpha(3.8, dt))
	var target_fov := 61.0 + clampf(speed_norm, 0.0, 1.15) * 18.0 + _cam_fov_boost
	cam.fov = lerpf(cam.fov, clampf(target_fov, 60.0, 86.0), _exp_alpha(7.0, dt))

	var pull_back := 8.1 + speed_norm * 1.35
	var desired_pos := player_fairy.global_position - fwd * pull_back + Vector3.UP * (3.05 - clampf(player_fairy.vel_alt * 0.04, -0.5, 0.7)) - right * (player_fairy.vel_lat * 0.042)
	cam.global_position = cam.global_position.lerp(desired_pos, _exp_alpha(10.5, dt))

	if _cam_shake > 0.0:
		_cam_shake = maxf(0.0, _cam_shake - dt * 3.8)
		cam.global_position += Vector3(sin(_elapsed * 58.0) * _cam_shake * 0.20, cos(_elapsed * 64.0) * _cam_shake * 0.16, 0.0)

	# Smooth look-ahead curves gracefully into upcoming bends!
	var look_fwd := fwd.lerp(f_ahead["forward"] as Vector3, 0.35).normalized()
	cam.look_at(player_fairy.global_position + look_fwd * 22.0 + Vector3.UP * 1.05, Vector3.UP)
	_cam_roll = lerpf(_cam_roll, clampf(-player_fairy.vel_lat * 0.008, -0.13, 0.13), _exp_alpha(6.5, dt))
	cam.rotate_object_local(Vector3.BACK, _cam_roll)

	_speedline_rainbow = maxf(0.0, _speedline_rainbow - dt * 0.85)
	var sl_int := clampf((speed_norm - 0.42) * 1.10 + (0.32 if player_fairy.turbo_timer > 0.0 else 0.0), 0.0, 0.92)
	var tint := Color(1.0, 0.96, 0.74) if data.selected_fairy == GameData.FAIRY_STAR else Color(1.0, 0.86, 0.98)
	hud.set_speedlines(sl_int, tint, _speedline_rainbow)
	audio.update_wind_speed(clampf(speed_norm, 0.0, 1.1), state == State.RACING)


func _enter_podium() -> void:
	state = State.PODIUM
	touch.set_gameplay_visible(false)
	audio.update_wind_speed(0.0, false)
	audio.duck_music_for_fanfare(2.8)
	audio.play_sfx("victory_fanfare" if _player_won else "second_place", 1.0, -0.5)

	var fin_d := course.track_length - 12.0
	_podium_center = course.track_to_world(fin_d, 0.0, -1.15)
	var tb := course.track_basis(fin_d)
	var yaw_toward_cam := rad_to_deg(atan2(tb.z.x, tb.z.z))

	if course.podium_stand_node:
		course.podium_stand_node.position = _podium_center
		course.podium_stand_node.basis = tb
		course.podium_stand_node.visible = true

	var winner := player_fairy if _player_won else ai_fairy
	var runner_up := ai_fairy if _player_won else player_fairy

	# Stand fairies directly above the sculpted 1e golden step & 2e silver step of podium_stand.glb!
	winner.set_podium_pose(_podium_center + tb.x * -1.15 + Vector3.UP * 1.38, yaw_toward_cam - 12.0, true)
	runner_up.set_podium_pose(_podium_center + tb.x * 2.15 + tb.z * 0.36 + Vector3.UP * 0.88, yaw_toward_cam + 20.0, false)

	_podium_award = (_scn_trophy_gold if _player_won else _scn_medal_silver).instantiate() as Node3D
	_podium_award.position = _podium_center + tb.x * 0.48 - tb.z * 0.16 + Vector3.UP * 0.88
	_podium_award.scale = Vector3(1.12, 1.12, 1.12) if _player_won else Vector3(1.05, 1.05, 1.05)
	add_child(_podium_award)

	_confetti_particles.global_position = _podium_center + Vector3.UP * 6.4
	_confetti_particles.emitting = true
	_podium_orbit = 0.0

	var f0 := course.sample_frame(fin_d)
	cam.fov = 50.0
	cam.global_position = _podium_center + (f0["forward"] as Vector3) * 6.6 + Vector3.UP * 2.65
	cam.look_at(_podium_center + Vector3.UP * 2.05, Vector3.UP)

	hud.show_finish_summary(
		_player_won, data.selected_course, player_fairy.finish_time,
		player_fairy.rings_collected, player_fairy.stars_collected,
		player_fairy.max_combo, _newly_earned_trophy
	)


func _process_podium(dt: float) -> void:
	player_fairy.update_idle_animation(dt, _elapsed, 0.13)
	ai_fairy.update_idle_animation(dt, _elapsed, 0.11)
	if _podium_award and is_instance_valid(_podium_award):
		_podium_award.rotation.y += dt * 1.35
		_podium_award.position.y = _podium_center.y + 0.88 + sin(_elapsed * 2.6) * 0.08

	_podium_orbit += dt * 0.28
	var f := course.sample_frame(course.track_length - 12.0)
	var fwd_dir := f["forward"] as Vector3
	var right_dir := f["right"] as Vector3
	var cam_offset := (fwd_dir * cos(sin(_podium_orbit) * 0.34) + right_dir * sin(sin(_podium_orbit) * 0.34)) * 6.6 + Vector3.UP * 2.65
	cam.fov = lerpf(cam.fov, 50.0, _exp_alpha(4.5, dt))
	cam.global_position = cam.global_position.lerp(_podium_center + cam_offset, _exp_alpha(5.5, dt))
	cam.look_at(_podium_center + Vector3.UP * 2.05, Vector3.UP)


# ==================== RACER EVENT CALLBACKS ====================

func _on_racer_cloud_bounced(racer: FairyRacer, is_boost: bool, chain: int, pos: Vector3) -> void:
	_spawn_burst(pos)
	if racer == player_fairy:
		audio.play_sfx("cloud_boost" if is_boost else "cloud_bounce", 1.0 + mini(chain, 5) * 0.04, -1.5 if is_boost else -3.0)
		if is_boost:
			_cam_fov_boost = maxf(_cam_fov_boost, 8.5)
			_cam_shake = maxf(_cam_shake, 0.65)
			hud.show_callout("TURBO WOLK!", Color(1.0, 0.90, 0.26))
			_vibrate(45)
		elif chain >= 3:
			hud.show_callout("WOLKENSPRONG x%d!" % chain, Color(0.86, 0.96, 1.0))
			_vibrate(22)
		else:
			_vibrate(20)


func _on_racer_ring_passed(racer: FairyRacer, is_rainbow: bool, combo: int, pos: Vector3) -> void:
	_spawn_burst(pos)
	if racer == player_fairy:
		audio.play_ring_pass(is_rainbow, combo)
		_cam_fov_boost = maxf(_cam_fov_boost, 12.0 if is_rainbow else 7.5)
		_cam_shake = maxf(_cam_shake, 0.80 if is_rainbow else 0.42)
		if is_rainbow:
			_speedline_rainbow = 1.0
			hud.show_callout("REGENBOOG TURBO!", Color(1.0, 0.72, 0.96))
			_vibrate(60)
		else:
			if combo >= 3:
				hud.show_callout("COMBO x%d!" % combo, Color(1.0, 0.94, 0.36))
			_vibrate(28)


func _on_racer_star_collected(racer: FairyRacer, total_stars: int, pos: Vector3) -> void:
	_spawn_burst(pos)
	if racer == player_fairy:
		audio.play_sfx("ui_click", 1.08 + float(mini(total_stars, 10)) * 0.045, -2.5)
		_vibrate(14)


func _on_racer_wing_boosted(racer: FairyRacer, pos: Vector3) -> void:
	_spawn_burst(pos)
	if racer == player_fairy:
		audio.play_sfx("wing_flap", 1.0, -3.0)
		_cam_fov_boost = maxf(_cam_fov_boost, 5.5)
		_vibrate(20)


func _on_racer_updraft_saved(racer: FairyRacer) -> void:
	if racer == player_fairy:
		audio.play_sfx("updraft", 1.0, -3.0)
		hud.show_callout("OPWAARTSE WIND!", Color(0.68, 0.95, 1.0))


func _on_racer_slipstream(racer: FairyRacer) -> void:
	if racer == player_fairy:
		audio.play_sfx("wing_flap", 1.25, -2.0)
		_cam_fov_boost = maxf(_cam_fov_boost, 9.0)
		hud.show_callout("SLIPSTREAM!", Color(0.58, 0.95, 1.0))
		_vibrate(35)


func _on_racer_finished(racer: FairyRacer, finish_time: float) -> void:
	if state != State.RACING:
		return
	if racer == player_fairy:
		_player_won = (not ai_fairy.finished) or (finish_time <= ai_fairy.finish_time)
		_newly_earned_trophy = data.record_finish(data.selected_course, _player_won, finish_time)
		_spawn_burst(player_fairy.global_position)
		_vibrate(90 if _player_won else 45)
		state = State.FINISH_COAST
		_finish_coast_timer = 1.05
		hud.set_countdown_text("FINISH!", Color(1.0, 0.92, 0.28))


func _vibrate(ms: int) -> void:
	if GameData.is_mobile_device():
		Input.vibrate_handheld(ms)


# ==================== LIVE BENCHMARK & SCREENSHOT VERIFICATION ====================

func _start_benchmark_course(cid: int) -> void:
	data.selected_course = cid
	data.selected_fairy = GameData.FAIRY_STAR if cid % 2 == 0 else GameData.FAIRY_RAINBOW
	_rebuild_fairies()
	_start_race()
	state = State.RACING
	hud.set_countdown_text("")
	player_fairy.progress = 80.0
	ai_fairy.progress = 92.0
	player_fairy.forward_speed = 42.0
	ai_fairy.forward_speed = 40.0
	player_fairy._trail.reset_trail()
	ai_fairy._trail.reset_trail()
	_bench_phase_t = 0.0
	_bench_warmup = 0.7


func _step_benchmark(raw_dt: float) -> void:
	if _bench_warmup > 0.0:
		_bench_warmup -= raw_dt
		return
	if raw_dt > 0.0001:
		_bench_dts.append(raw_dt)
	_bench_phase_t += raw_dt
	if _bench_phase_t >= 3.5:
		_bench_course += 1
		if _bench_course < 3:
			_start_benchmark_course(_bench_course)
		else:
			_print_benchmark_report()
			get_tree().quit(0)


func _print_benchmark_report() -> void:
	var n := _bench_dts.size()
	if n == 0:
		return
	var arr: Array[float] = []
	var total := 0.0
	for v in _bench_dts:
		arr.append(v)
		total += v
	arr.sort()
	var avg_ms := (total / float(n)) * 1000.0
	var avg_fps := float(n) / maxf(total, 0.001)
	var p95_ms := arr[mini(n - 1, int(float(n) * 0.95))] * 1000.0
	var p95_fps := 1000.0 / maxf(p95_ms, 0.001)
	var dc := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	var prims := int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	print("=== WOLKENRACE BENCHMARK SUMMARY ===")
	print("Frames measured: %d (all 3 courses)" % n)
	print("Average FPS: %.1f (%.2f ms/frame)" % [avg_fps, avg_ms])
	print("P95 (worst 5%%) FPS: %.1f (%.2f ms/frame)" % [p95_fps, p95_ms])
	print("Draw calls: %d | Primitives: %d" % [dc, prims])
	print("Target >= 30 FPS: %s" % ("PASS" if p95_fps >= 30.0 else "FAIL"))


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
		player_fairy.progress = 116.0
		player_fairy.lateral = -0.8
		player_fairy.altitude = 3.2
		player_fairy.forward_speed = 46.0
		player_fairy.turbo_timer = 1.2
		player_fairy.combo_count = 3
		player_fairy.stars_collected = 6
		ai_fairy.progress = 132.0
		ai_fairy.lateral = 1.8
		ai_fairy.altitude = 3.4
		ai_fairy.forward_speed = 40.0
		player_fairy._trail.reset_trail()
		ai_fairy._trail.reset_trail()
		_ss_phase = 1
		_ss_timer = 0.55
	elif _ss_phase == 1:
		_save_viewport_png(out_dir + "/game_02_sunny_race.png")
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
		player_fairy.stars_collected = 8
		_speedline_rainbow = 0.85
		ai_fairy.progress = 212.0
		ai_fairy.lateral = -1.6
		ai_fairy.altitude = 3.8
		ai_fairy.forward_speed = 42.0
		player_fairy._trail.reset_trail()
		ai_fairy._trail.reset_trail()
		_ss_phase = 2
		_ss_timer = 0.55
	elif _ss_phase == 2:
		_save_viewport_png(out_dir + "/game_03_starry_race.png")
		data.selected_course = 0
		course.build_course(0)
		_player_won = true
		_newly_earned_trophy = true
		player_fairy.finish_time = 45.4
		player_fairy.rings_collected = 18
		player_fairy.stars_collected = 10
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
