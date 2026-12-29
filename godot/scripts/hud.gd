extends CanvasLayer
class_name RaceHUD

# Lean, zero-per-frame-allocation, ultra-clean Nintendo-style UI for Samsung Galaxy Tab A9+!
# Pre-caches all StyleBoxFlat objects once at _ready() so 60 FPS stays rock-solid with zero GC churn.

signal fairy_chosen(fairy_id: String)
signal course_chosen(course_id: int)
signal difficulty_chosen(diff_id: int)
signal steering_toggled(simple: bool)
signal mute_toggled()
signal start_race_pressed()
signal resume_pressed()
signal restart_pressed()
signal next_course_pressed()
signal back_to_menu_pressed()

var _speedlines_rect: ColorRect
var _speedlines_mat: ShaderMaterial

var _start_panel: Control
var _race_panel: Control
var _finish_panel: Control
var _pause_panel: Control

# Start widgets
var _trophy_badge_lbl: Label
var _mute_btn_menu: Button
var _fairy_btn_star: Button
var _fairy_btn_rainbow: Button
var _course_btns: Array[Button] = []
var _diff_btns: Array[Button] = []
var _steer_btn_menu: Button

# Race widgets
var _pos_badge_lbl: Label
var _pos_panel: PanelContainer
var _stars_lbl: Label
var _combo_lbl: Label
var _boost_bar_fill: ColorRect
var _progress_track: Control
var _marker_player: PanelContainer
var _marker_ai: PanelContainer
var _countdown_lbl: Label
var _callout_lbl: Label
var _callout_timer: float = 0.0
var _rival_badge: PanelContainer
var _rival_lbl: Label
var _fps_lbl: Label

# Cached StyleBoxes (ZERO per-frame StyleBoxFlat.new()!)
var _sb_pos_1st: StyleBoxFlat
var _sb_pos_2nd: StyleBoxFlat
var _sb_tok_star: StyleBoxFlat
var _sb_tok_rb: StyleBoxFlat
var _last_first_place: int = -1
var _last_player_fairy: String = ""
var _last_stars_shown: int = -1
var _last_combo_shown: int = -1

# Finish widgets
var _fin_title_lbl: Label
var _fin_sub_lbl: Label
var _fin_stats_lbl: Label
var _fin_next_btn: Button

# Pause widgets
var _pause_steer_btn: Button
var _pause_mute_btn: Button


func _ready() -> void:
	layer = 10
	_sb_pos_1st = _make_pill(Color(1.0, 0.78, 0.12, 0.95), Color.WHITE, 3, 22, 18, 5)
	_sb_pos_2nd = _make_pill(Color(0.52, 0.70, 0.92, 0.94), Color.WHITE, 3, 22, 18, 5)
	_sb_tok_star = _make_pill(Color(0.18, 0.50, 1.0), Color.WHITE, 2, 13, 6, 1)
	_sb_tok_rb = _make_pill(Color(0.98, 0.34, 0.66), Color.WHITE, 2, 13, 6, 1)

	_build_speedlines()
	_build_start_screen()
	_build_race_hud()
	_build_finish_screen()
	_build_pause_menu()
	_build_fps_badge()
	show_mode("start")


func _make_pill(bg: Color, border: Color, border_w: int = 3, radius: int = 20, pad_h: int = 16, pad_v: int = 10) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = pad_h
	sb.content_margin_right = pad_h
	sb.content_margin_top = pad_v
	sb.content_margin_bottom = pad_v
	sb.shadow_color = Color(0.06, 0.12, 0.30, 0.20)
	sb.shadow_size = 0 if GameData.is_mobile_device() else 8
	sb.shadow_offset = Vector2(0, 4)
	return sb


func _style_button(btn: Button, bg: Color, border: Color, text_col: Color = Color.WHITE, font_sz: int = 20, radius: int = 22) -> void:
	btn.focus_mode = Control.FOCUS_NONE
	btn.add_theme_font_size_override("font_size", font_sz)
	btn.add_theme_color_override("font_color", text_col)
	btn.add_theme_color_override("font_hover_color", text_col)
	btn.add_theme_color_override("font_pressed_color", text_col)
	btn.add_theme_stylebox_override("normal", _make_pill(bg, border, 3, radius, 18, 10))
	btn.add_theme_stylebox_override("hover", _make_pill(bg.lightened(0.07), border, 3, radius, 18, 10))
	btn.add_theme_stylebox_override("pressed", _make_pill(bg.darkened(0.10), border, 3, radius, 18, 10))


func _build_speedlines() -> void:
	_speedlines_rect = ColorRect.new()
	_speedlines_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_speedlines_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_speedlines_mat = ShaderMaterial.new()
	_speedlines_mat.shader = load("res://shaders/speedlines.gdshader")
	_speedlines_mat.set_shader_parameter("intensity", 0.0)
	_speedlines_rect.material = _speedlines_mat
	add_child(_speedlines_rect)


func set_speedlines(intensity: float, tint: Color, rainbow_mix: float = 0.0) -> void:
	if _speedlines_mat:
		_speedlines_mat.set_shader_parameter("intensity", clampf(intensity, 0.0, 1.0))
		_speedlines_mat.set_shader_parameter("tint_color", tint)
		_speedlines_mat.set_shader_parameter("rainbow_mix", clampf(rainbow_mix, 0.0, 1.0))


func _build_fps_badge() -> void:
	_fps_lbl = Label.new()
	_fps_lbl.anchor_left = 1.0
	_fps_lbl.anchor_right = 1.0
	_fps_lbl.offset_left = -150
	_fps_lbl.offset_top = 82
	_fps_lbl.offset_right = -20
	_fps_lbl.offset_bottom = 108
	_fps_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_fps_lbl.add_theme_font_size_override("font_size", 15)
	_fps_lbl.add_theme_color_override("font_color", Color(0.95, 1.0, 0.62))
	_fps_lbl.add_theme_color_override("font_outline_color", Color(0.08, 0.14, 0.30))
	_fps_lbl.add_theme_constant_override("outline_size", 4)
	_fps_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fps_lbl.visible = false
	add_child(_fps_lbl)


func set_fps_visible(show_fps: bool) -> void:
	if _fps_lbl:
		_fps_lbl.visible = show_fps


func update_fps_text(fps: float) -> void:
	if _fps_lbl and _fps_lbl.visible:
		_fps_lbl.text = "%.0f FPS" % fps


func _build_start_screen() -> void:
	_start_panel = Control.new()
	_start_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_start_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_start_panel)

	var top_bar := HBoxContainer.new()
	top_bar.anchor_left = 0.0
	top_bar.anchor_right = 1.0
	top_bar.offset_left = 26
	top_bar.offset_top = 18
	top_bar.offset_right = -26
	top_bar.offset_bottom = 86
	top_bar.alignment = BoxContainer.ALIGNMENT_CENTER
	top_bar.add_theme_constant_override("separation", 18)
	_start_panel.add_child(top_bar)

	var tr_panel := PanelContainer.new()
	tr_panel.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.96, 0.80, 0.92), Color(1.0, 0.78, 0.16), 3, 24, 18, 8))
	top_bar.add_child(tr_panel)
	_trophy_badge_lbl = Label.new()
	_trophy_badge_lbl.text = "Trofeeën: 0 / 3"
	_trophy_badge_lbl.add_theme_font_size_override("font_size", 19)
	_trophy_badge_lbl.add_theme_color_override("font_color", Color(0.45, 0.25, 0.04))
	tr_panel.add_child(_trophy_badge_lbl)

	var sp_l := Control.new()
	sp_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top_bar.add_child(sp_l)

	var title_lbl := Label.new()
	title_lbl.text = "WOLKENRACE"
	title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_lbl.add_theme_font_size_override("font_size", 46)
	title_lbl.add_theme_color_override("font_color", Color(1.0, 0.99, 0.92))
	title_lbl.add_theme_color_override("font_outline_color", Color(0.16, 0.34, 0.76))
	title_lbl.add_theme_constant_override("outline_size", 10)
	top_bar.add_child(title_lbl)

	var sp_r := Control.new()
	sp_r.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top_bar.add_child(sp_r)

	_mute_btn_menu = Button.new()
	_mute_btn_menu.text = "Geluid: AAN"
	_style_button(_mute_btn_menu, Color(1.0, 0.98, 0.95, 0.92), Color(0.24, 0.70, 1.0), Color(0.12, 0.24, 0.48), 18, 22)
	_mute_btn_menu.pressed.connect(func(): mute_toggled.emit())
	top_bar.add_child(_mute_btn_menu)

	_fairy_btn_star = Button.new()
	_fairy_btn_star.anchor_left = 0.07
	_fairy_btn_star.anchor_right = 0.41
	_fairy_btn_star.anchor_top = 0.63
	_fairy_btn_star.anchor_bottom = 0.63
	_fairy_btn_star.offset_top = 4
	_fairy_btn_star.offset_bottom = 60
	_fairy_btn_star.pressed.connect(func(): fairy_chosen.emit(GameData.FAIRY_STAR))
	_start_panel.add_child(_fairy_btn_star)

	_fairy_btn_rainbow = Button.new()
	_fairy_btn_rainbow.anchor_left = 0.59
	_fairy_btn_rainbow.anchor_right = 0.93
	_fairy_btn_rainbow.anchor_top = 0.63
	_fairy_btn_rainbow.anchor_bottom = 0.63
	_fairy_btn_rainbow.offset_top = 4
	_fairy_btn_rainbow.offset_bottom = 60
	_fairy_btn_rainbow.pressed.connect(func(): fairy_chosen.emit(GameData.FAIRY_RAINBOW))
	_start_panel.add_child(_fairy_btn_rainbow)

	var dock := PanelContainer.new()
	dock.anchor_left = 0.03
	dock.anchor_right = 0.97
	dock.anchor_top = 1.0
	dock.anchor_bottom = 1.0
	dock.offset_top = -172
	dock.offset_bottom = -16
	dock.add_theme_stylebox_override("panel", _make_pill(Color(0.98, 0.99, 1.0, 0.88), Color(1.0, 1.0, 1.0, 0.96), 3, 28, 20, 14))
	_start_panel.add_child(dock)

	var dock_v := VBoxContainer.new()
	dock_v.add_theme_constant_override("separation", 10)
	dock.add_child(dock_v)

	var row_courses := HBoxContainer.new()
	row_courses.alignment = BoxContainer.ALIGNMENT_CENTER
	row_courses.add_theme_constant_override("separation", 12)
	dock_v.add_child(row_courses)

	_course_btns.clear()
	for i in range(GameData.COURSES.size()):
		var cbtn := Button.new()
		cbtn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cbtn.custom_minimum_size = Vector2(0, 50)
		var idx := i
		cbtn.pressed.connect(func(): course_chosen.emit(idx))
		row_courses.add_child(cbtn)
		_course_btns.append(cbtn)

	var row_go := HBoxContainer.new()
	row_go.alignment = BoxContainer.ALIGNMENT_CENTER
	row_go.add_theme_constant_override("separation", 12)
	dock_v.add_child(row_go)

	_diff_btns.clear()
	for i in range(GameData.DIFFICULTIES.size()):
		var dbtn := Button.new()
		dbtn.custom_minimum_size = Vector2(134, 58)
		var did := i
		dbtn.pressed.connect(func(): difficulty_chosen.emit(did))
		row_go.add_child(dbtn)
		_diff_btns.append(dbtn)

	_steer_btn_menu = Button.new()
	_steer_btn_menu.custom_minimum_size = Vector2(178, 58)
	_steer_btn_menu.pressed.connect(func(): steering_toggled.emit(true))
	row_go.add_child(_steer_btn_menu)

	var start_btn := Button.new()
	start_btn.text = "START RACE!"
	start_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	start_btn.custom_minimum_size = Vector2(230, 60)
	_style_button(start_btn, Color(0.14, 0.78, 0.44), Color(0.86, 1.0, 0.90), Color.WHITE, 27, 28)
	start_btn.pressed.connect(func(): start_race_pressed.emit())
	row_go.add_child(start_btn)


func _build_race_hud() -> void:
	_race_panel = Control.new()
	_race_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_race_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_race_panel)

	# --- TOP LEFT: Position Badge (1e/2e) + Golden Star Counter + Boost Bar ---
	var tl_box := VBoxContainer.new()
	tl_box.position = Vector2(22, 16)
	tl_box.add_theme_constant_override("separation", 7)
	tl_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_race_panel.add_child(tl_box)

	var row_top := HBoxContainer.new()
	row_top.add_theme_constant_override("separation", 10)
	row_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tl_box.add_child(row_top)

	_pos_panel = PanelContainer.new()
	_pos_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pos_panel.add_theme_stylebox_override("panel", _sb_pos_1st)
	row_top.add_child(_pos_panel)

	_pos_badge_lbl = Label.new()
	_pos_badge_lbl.text = "1e"
	_pos_badge_lbl.add_theme_font_size_override("font_size", 30)
	_pos_badge_lbl.add_theme_color_override("font_color", Color.WHITE)
	_pos_badge_lbl.add_theme_color_override("font_outline_color", Color(0.55, 0.28, 0.02))
	_pos_badge_lbl.add_theme_constant_override("outline_size", 5)
	_pos_panel.add_child(_pos_badge_lbl)

	var star_pill := PanelContainer.new()
	star_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	star_pill.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.97, 0.84, 0.92), Color(1.0, 0.80, 0.18), 3, 20, 14, 5))
	row_top.add_child(star_pill)

	_stars_lbl = Label.new()
	_stars_lbl.text = "★ 0"
	_stars_lbl.add_theme_font_size_override("font_size", 22)
	_stars_lbl.add_theme_color_override("font_color", Color(0.56, 0.34, 0.02))
	star_pill.add_child(_stars_lbl)

	_combo_lbl = Label.new()
	_combo_lbl.text = ""
	_combo_lbl.add_theme_font_size_override("font_size", 23)
	_combo_lbl.add_theme_color_override("font_color", Color(1.0, 0.94, 0.42))
	_combo_lbl.add_theme_color_override("font_outline_color", Color(0.18, 0.24, 0.56))
	_combo_lbl.add_theme_constant_override("outline_size", 6)
	row_top.add_child(_combo_lbl)

	var boost_bg := Panel.new()
	boost_bg.custom_minimum_size = Vector2(190, 16)
	boost_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	boost_bg.add_theme_stylebox_override("panel", _make_pill(Color(0.10, 0.16, 0.34, 0.54), Color(1, 1, 1, 0.84), 2, 8, 0, 0))
	tl_box.add_child(boost_bg)

	_boost_bar_fill = ColorRect.new()
	_boost_bar_fill.position = Vector2(3, 3)
	_boost_bar_fill.size = Vector2(184, 10)
	_boost_bar_fill.color = Color(1.0, 0.82, 0.18)
	_boost_bar_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	boost_bg.add_child(_boost_bar_fill)

	# --- TOP CENTER: Live 2-Fairy Race Progress Bar ---
	var prog_shell := PanelContainer.new()
	prog_shell.anchor_left = 0.5
	prog_shell.anchor_right = 0.5
	prog_shell.offset_left = -245
	prog_shell.offset_top = 12
	prog_shell.offset_right = 245
	prog_shell.offset_bottom = 76
	prog_shell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prog_shell.add_theme_stylebox_override("panel", _make_pill(Color(0.98, 0.99, 1.0, 0.88), Color(1, 1, 1, 0.96), 3, 30, 18, 6))
	_race_panel.add_child(prog_shell)

	_progress_track = Control.new()
	_progress_track.custom_minimum_size = Vector2(450, 48)
	_progress_track.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prog_shell.add_child(_progress_track)

	var line_bg := ColorRect.new()
	line_bg.position = Vector2(14, 21)
	line_bg.size = Vector2(422, 6)
	line_bg.color = Color(0.76, 0.87, 0.98)
	line_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_progress_track.add_child(line_bg)

	var fin_flag := Label.new()
	fin_flag.text = "FINISH"
	fin_flag.position = Vector2(394, 2)
	fin_flag.add_theme_font_size_override("font_size", 11)
	fin_flag.add_theme_color_override("font_color", Color(0.24, 0.36, 0.68))
	_progress_track.add_child(fin_flag)

	_marker_ai = _make_token(_sb_tok_rb, "AI")
	_marker_ai.position.y = 1
	_progress_track.add_child(_marker_ai)

	_marker_player = _make_token(_sb_tok_star, "JIJ")
	_marker_player.position.y = 21
	_progress_track.add_child(_marker_player)

	# --- RIVAL INDICATOR ---
	_rival_badge = PanelContainer.new()
	_rival_badge.visible = false
	_rival_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rival_badge.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.98, 0.94, 0.90), Color(1.0, 0.48, 0.76), 3, 18, 12, 4))
	_race_panel.add_child(_rival_badge)

	_rival_lbl = Label.new()
	_rival_lbl.add_theme_font_size_override("font_size", 16)
	_rival_lbl.add_theme_color_override("font_color", Color(0.18, 0.22, 0.44))
	_rival_badge.add_child(_rival_lbl)

	# --- COUNTDOWN & BRIEF EXCITING CALLOUT ---
	_countdown_lbl = Label.new()
	_countdown_lbl.anchor_left = 0.5
	_countdown_lbl.anchor_right = 0.5
	_countdown_lbl.anchor_top = 0.38
	_countdown_lbl.anchor_bottom = 0.38
	_countdown_lbl.offset_left = -220
	_countdown_lbl.offset_right = 220
	_countdown_lbl.offset_top = -60
	_countdown_lbl.offset_bottom = 60
	_countdown_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_countdown_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_countdown_lbl.add_theme_font_size_override("font_size", 88)
	_countdown_lbl.add_theme_color_override("font_color", Color(1.0, 0.95, 0.35))
	_countdown_lbl.add_theme_color_override("font_outline_color", Color(0.16, 0.28, 0.72))
	_countdown_lbl.add_theme_constant_override("outline_size", 14)
	_countdown_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_countdown_lbl.visible = false
	_race_panel.add_child(_countdown_lbl)

	_callout_lbl = Label.new()
	_callout_lbl.anchor_left = 0.5
	_callout_lbl.anchor_right = 0.5
	_callout_lbl.anchor_top = 0.21
	_callout_lbl.anchor_bottom = 0.21
	_callout_lbl.offset_left = -260
	_callout_lbl.offset_right = 260
	_callout_lbl.offset_top = -30
	_callout_lbl.offset_bottom = 30
	_callout_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_callout_lbl.add_theme_font_size_override("font_size", 35)
	_callout_lbl.add_theme_color_override("font_color", Color(1.0, 0.96, 0.45))
	_callout_lbl.add_theme_color_override("font_outline_color", Color(0.24, 0.14, 0.54))
	_callout_lbl.add_theme_constant_override("outline_size", 8)
	_callout_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_callout_lbl.visible = false
	_race_panel.add_child(_callout_lbl)


func _make_token(sb: StyleBoxFlat, txt: String) -> PanelContainer:
	var pc := PanelContainer.new()
	pc.size = Vector2(36, 26)
	pc.position = Vector2(6, 2)
	pc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.add_theme_stylebox_override("panel", sb)
	var l := Label.new()
	l.text = txt
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", 12)
	l.add_theme_color_override("font_color", Color.WHITE)
	pc.add_child(l)
	return pc


func _build_finish_screen() -> void:
	_finish_panel = Control.new()
	_finish_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_finish_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_finish_panel)

	var top_card := PanelContainer.new()
	top_card.anchor_left = 0.5
	top_card.anchor_right = 0.5
	top_card.offset_left = -360
	top_card.offset_top = 20
	top_card.offset_right = 360
	top_card.offset_bottom = 126
	top_card.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.99, 0.94, 0.92), Color(1.0, 0.78, 0.16), 4, 28, 24, 10))
	_finish_panel.add_child(top_card)

	var tv := VBoxContainer.new()
	tv.alignment = BoxContainer.ALIGNMENT_CENTER
	tv.add_theme_constant_override("separation", 2)
	top_card.add_child(tv)

	_fin_title_lbl = Label.new()
	_fin_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_fin_title_lbl.add_theme_font_size_override("font_size", 38)
	_fin_title_lbl.add_theme_color_override("font_color", Color(0.95, 0.54, 0.04))
	_fin_title_lbl.add_theme_color_override("font_outline_color", Color.WHITE)
	_fin_title_lbl.add_theme_constant_override("outline_size", 6)
	tv.add_child(_fin_title_lbl)

	_fin_sub_lbl = Label.new()
	_fin_sub_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_fin_sub_lbl.add_theme_font_size_override("font_size", 19)
	_fin_sub_lbl.add_theme_color_override("font_color", Color(0.18, 0.28, 0.54))
	tv.add_child(_fin_sub_lbl)

	var bot_v := VBoxContainer.new()
	bot_v.anchor_left = 0.5
	bot_v.anchor_right = 0.5
	bot_v.anchor_top = 1.0
	bot_v.anchor_bottom = 1.0
	bot_v.offset_left = -390
	bot_v.offset_right = 390
	bot_v.offset_top = -128
	bot_v.offset_bottom = -20
	bot_v.alignment = BoxContainer.ALIGNMENT_CENTER
	bot_v.add_theme_constant_override("separation", 10)
	_finish_panel.add_child(bot_v)

	var stat_pill := PanelContainer.new()
	stat_pill.add_theme_stylebox_override("panel", _make_pill(Color(0.98, 0.99, 1.0, 0.90), Color(0.60, 0.82, 1.0), 2, 18, 16, 6))
	bot_v.add_child(stat_pill)

	_fin_stats_lbl = Label.new()
	_fin_stats_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_fin_stats_lbl.add_theme_font_size_override("font_size", 18)
	_fin_stats_lbl.add_theme_color_override("font_color", Color(0.16, 0.24, 0.46))
	stat_pill.add_child(_fin_stats_lbl)

	var btn_row := HBoxContainer.new()
	btn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	btn_row.add_theme_constant_override("separation", 14)
	bot_v.add_child(btn_row)

	var replay_btn := Button.new()
	replay_btn.text = "Nog een keer!"
	replay_btn.custom_minimum_size = Vector2(215, 56)
	_style_button(replay_btn, Color(0.14, 0.78, 0.44), Color(0.86, 1.0, 0.90), Color.WHITE, 22, 26)
	replay_btn.pressed.connect(func(): restart_pressed.emit())
	btn_row.add_child(replay_btn)

	_fin_next_btn = Button.new()
	_fin_next_btn.text = "Volgende baan!"
	_fin_next_btn.custom_minimum_size = Vector2(225, 56)
	_style_button(_fin_next_btn, Color(0.20, 0.62, 1.0), Color(0.88, 0.96, 1.0), Color.WHITE, 22, 26)
	_fin_next_btn.pressed.connect(func(): next_course_pressed.emit())
	btn_row.add_child(_fin_next_btn)

	var menu_btn := Button.new()
	menu_btn.text = "Startscherm"
	menu_btn.custom_minimum_size = Vector2(180, 56)
	_style_button(menu_btn, Color(1.0, 0.98, 0.95, 0.95), Color(0.68, 0.78, 0.94), Color(0.16, 0.24, 0.48), 20, 26)
	menu_btn.pressed.connect(func(): back_to_menu_pressed.emit())
	btn_row.add_child(menu_btn)


func _build_pause_menu() -> void:
	_pause_panel = ColorRect.new()
	_pause_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_pause_panel.color = Color(0.06, 0.12, 0.28, 0.56)
	add_child(_pause_panel)

	var card := PanelContainer.new()
	card.anchor_left = 0.5
	card.anchor_right = 0.5
	card.anchor_top = 0.5
	card.anchor_bottom = 0.5
	card.offset_left = -210
	card.offset_right = 210
	card.offset_top = -185
	card.offset_bottom = 185
	card.add_theme_stylebox_override("panel", _make_pill(Color(0.99, 0.99, 1.0, 0.96), Color(0.24, 0.70, 1.0), 4, 28, 28, 22))
	_pause_panel.add_child(card)

	var vb := VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 12)
	card.add_child(vb)

	var ttl := Label.new()
	ttl.text = "PAUZE"
	ttl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ttl.add_theme_font_size_override("font_size", 32)
	ttl.add_theme_color_override("font_color", Color(0.16, 0.26, 0.52))
	vb.add_child(ttl)

	var resume_b := Button.new()
	resume_b.text = "Verder vliegen!"
	_style_button(resume_b, Color(0.14, 0.78, 0.44), Color.WHITE, Color.WHITE, 22, 22)
	resume_b.pressed.connect(func(): resume_pressed.emit())
	vb.add_child(resume_b)

	var restart_b := Button.new()
	restart_b.text = "Opnieuw starten"
	_style_button(restart_b, Color(0.20, 0.62, 1.0), Color.WHITE, Color.WHITE, 20, 22)
	restart_b.pressed.connect(func(): restart_pressed.emit())
	vb.add_child(restart_b)

	_pause_steer_btn = Button.new()
	_pause_steer_btn.pressed.connect(func(): steering_toggled.emit(true))
	vb.add_child(_pause_steer_btn)

	_pause_mute_btn = Button.new()
	_pause_mute_btn.pressed.connect(func(): mute_toggled.emit())
	vb.add_child(_pause_mute_btn)

	var home_b := Button.new()
	home_b.text = "Terug naar startscherm"
	_style_button(home_b, Color(0.95, 0.96, 1.0), Color(0.70, 0.78, 0.92), Color(0.18, 0.24, 0.46), 19, 22)
	home_b.pressed.connect(func(): back_to_menu_pressed.emit())
	vb.add_child(home_b)


func show_mode(mode: String) -> void:
	_start_panel.visible = (mode == "start")
	_race_panel.visible = (mode == "race")
	_finish_panel.visible = (mode == "finish")
	_pause_panel.visible = (mode == "pause")
	if mode != "race":
		set_speedlines(0.0, Color.WHITE, 0.0)


func refresh_menu_state(data: GameData) -> void:
	_trophy_badge_lbl.text = "Trofeeën: %d / 3   |   Gewonnen: %d" % [data.trophy_count(), data.total_wins]
	var mute_txt := "Geluid: UIT" if data.music_muted else "Geluid: AAN"
	_mute_btn_menu.text = mute_txt
	_pause_mute_btn.text = mute_txt
	_style_button(_pause_mute_btn, Color(0.94, 0.96, 1.0), Color(0.56, 0.74, 0.98), Color(0.16, 0.24, 0.48), 19, 22)

	var steer_txt := "Sturen: Simpel" if data.simple_steering else "Sturen: Vrij 3D"
	_steer_btn_menu.text = steer_txt
	_pause_steer_btn.text = steer_txt
	var steer_bg := Color(0.96, 0.62, 0.22) if data.simple_steering else Color(0.46, 0.56, 0.96)
	_style_button(_steer_btn_menu, steer_bg, Color.WHITE, Color.WHITE, 18, 22)
	_style_button(_pause_steer_btn, steer_bg, Color.WHITE, Color.WHITE, 19, 22)

	var star_sel := (data.selected_fairy == GameData.FAIRY_STAR)
	_fairy_btn_star.text = ("JIJ: STERRENVLEUGELS" if star_sel else "STERRENVLEUGELS (AI)")
	_style_button(_fairy_btn_star, Color(0.20, 0.44, 0.94, 0.96) if star_sel else Color(0.96, 0.98, 1.0, 0.82), Color(1.0, 0.86, 0.24) if star_sel else Color(0.55, 0.74, 0.98), Color.WHITE if star_sel else Color(0.18, 0.28, 0.54), 19 if star_sel else 17, 26)
	_fairy_btn_rainbow.text = ("JIJ: REGENBOOGVLEUGELS" if not star_sel else "REGENBOOGVLEUGELS (AI)")
	_style_button(_fairy_btn_rainbow, Color(0.96, 0.34, 0.64, 0.96) if not star_sel else Color(0.96, 0.98, 1.0, 0.82), Color(1.0, 0.86, 0.24) if not star_sel else Color(0.96, 0.64, 0.82), Color.WHITE if not star_sel else Color(0.36, 0.16, 0.38), 19 if not star_sel else 17, 26)

	for i in range(_course_btns.size()):
		var cfg: Dictionary = GameData.COURSES[i]
		var won := bool(data.trophies[i])
		var sel := (data.selected_course == i)
		var tag := "  [TROFEE]" if won else ""
		_course_btns[i].text = "%d. %s%s" % [i + 1, str(cfg["name"]), tag]
		var acc: Color = cfg["accent"]
		_style_button(_course_btns[i], acc if sel else Color(0.95, 0.97, 1.0), Color(1.0, 0.84, 0.20) if sel else acc.lightened(0.35), Color.WHITE if sel else Color(0.16, 0.24, 0.44), 18, 20)

	for i in range(_diff_btns.size()):
		var dcfg: Dictionary = GameData.DIFFICULTIES[i]
		var sel := (data.selected_difficulty == i)
		_diff_btns[i].text = "%s %s" % ["*".repeat(int(dcfg["stars"])), str(dcfg["label"])]
		_style_button(_diff_btns[i], Color(1.0, 0.72, 0.16) if sel else Color(0.95, 0.97, 1.0), Color.WHITE if sel else Color(0.84, 0.86, 0.94), Color.WHITE if sel else Color(0.24, 0.28, 0.46), 18, 22)


func set_countdown_text(txt: String, col: Color = Color(1.0, 0.95, 0.35)) -> void:
	if txt.is_empty():
		_countdown_lbl.visible = false
		return
	_countdown_lbl.visible = true
	_countdown_lbl.text = txt
	_countdown_lbl.add_theme_color_override("font_color", col)
	_countdown_lbl.scale = Vector2(1.35, 1.35)
	_countdown_lbl.pivot_offset = _countdown_lbl.size * 0.5
	var tw := create_tween()
	tw.tween_property(_countdown_lbl, "scale", Vector2.ONE, 0.26).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func show_callout(txt: String, col: Color = Color(1.0, 0.95, 0.40)) -> void:
	_callout_lbl.text = txt
	_callout_lbl.add_theme_color_override("font_color", col)
	_callout_lbl.visible = true
	_callout_timer = 0.85
	_callout_lbl.scale = Vector2(1.20, 1.20)
	_callout_lbl.pivot_offset = _callout_lbl.size * 0.5
	var tw := create_tween()
	tw.tween_property(_callout_lbl, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func update_race_hud(
	delta: float,
	player_prog: float,
	ai_prog: float,
	finish_dist: float,
	player_fairy: String,
	stars: int,
	combo: int,
	boost_charge: float,
	cam: Camera3D,
	ai_world_pos: Vector3,
) -> void:
	if _callout_timer > 0.0:
		_callout_timer -= delta
		if _callout_timer <= 0.0:
			_callout_lbl.visible = false

	var first_int := 1 if (player_prog >= ai_prog) else 2
	if first_int != _last_first_place:
		_last_first_place = first_int
		_pos_badge_lbl.text = "1e" if first_int == 1 else "2e"
		_pos_panel.add_theme_stylebox_override("panel", _sb_pos_1st if first_int == 1 else _sb_pos_2nd)

	if stars != _last_stars_shown:
		_last_stars_shown = stars
		_stars_lbl.text = "★ %d" % stars

	if combo != _last_combo_shown:
		_last_combo_shown = combo
		if combo >= 2:
			_combo_lbl.text = "x%d COMBO!" % combo
		elif combo == 1:
			_combo_lbl.text = "RING!"
		else:
			_combo_lbl.text = ""

	_boost_bar_fill.size.x = 184.0 * clampf(boost_charge, 0.0, 1.0)
	_boost_bar_fill.color = Color(1.0, 0.84, 0.18) if boost_charge >= 0.25 else Color(0.68, 0.74, 0.88)

	var inv_fin := 1.0 / maxf(finish_dist, 1.0)
	_marker_ai.position.x = 6.0 + clampf(ai_prog * inv_fin, 0.0, 1.0) * 402.0
	_marker_player.position.x = 6.0 + clampf(player_prog * inv_fin, 0.0, 1.0) * 402.0

	if player_fairy != _last_player_fairy:
		_last_player_fairy = player_fairy
		var is_star := (player_fairy == GameData.FAIRY_STAR)
		_marker_player.add_theme_stylebox_override("panel", _sb_tok_star if is_star else _sb_tok_rb)
		_marker_ai.add_theme_stylebox_override("panel", _sb_tok_rb if is_star else _sb_tok_star)

	var gap_m := int(round(ai_prog - player_prog))
	var vp := get_viewport().get_visible_rect().size
	if cam and absi(gap_m) >= 5 and absi(gap_m) <= 120:
		var behind_cam := cam.is_position_behind(ai_world_pos)
		var sp := cam.unproject_position(ai_world_pos)
		var on_screen := (not behind_cam) and sp.x > 60.0 and sp.x < vp.x - 60.0 and sp.y > 70.0 and sp.y < vp.y - 70.0
		if not on_screen:
			_rival_badge.visible = true
			if behind_cam:
				_rival_lbl.text = "AI achter je: %dm" % absi(gap_m)
				_rival_badge.position = Vector2(vp.x * 0.5 - 88.0, vp.y - 68.0)
			else:
				_rival_lbl.text = "AI vooruit: %dm" % absi(gap_m)
				_rival_badge.position = Vector2(clampf(sp.x - 74.0, 24.0, vp.x - 190.0), clampf(sp.y - 20.0, 96.0, vp.y - 110.0))
		else:
			_rival_badge.visible = false
	else:
		_rival_badge.visible = false


func show_finish_summary(won: bool, course_id: int, finish_time: float, rings: int, stars: int, max_combo: int, newly_earned: bool) -> void:
	var cfg: Dictionary = GameData.COURSES[course_id]
	if won:
		_fin_title_lbl.text = "GEWONNEN! 1e PLEK!"
		_fin_title_lbl.add_theme_color_override("font_color", Color(0.95, 0.56, 0.04))
		var tname := str(cfg["trophy_name"])
		_fin_sub_lbl.text = ("Nieuwe trofee verdiend: %s!" % tname) if newly_earned else ("Trofee gewonnen: %s!" % tname)
	else:
		_fin_title_lbl.text = "KNAP GEVLOGEN! 2e PLEK!"
		_fin_title_lbl.add_theme_color_override("font_color", Color(0.24, 0.52, 0.94))
		_fin_sub_lbl.text = "Zilveren Wolkenmedaille — nog een keer voor de trofee!"

	_fin_stats_lbl.text = "Tijd: %.1f sec   |   Ringen: %d   |   Sterren: %d   |   Beste combo: x%d" % [finish_time, rings, stars, maxi(max_combo, 1)]
	_fin_next_btn.visible = (course_id < GameData.COURSES.size() - 1)
	show_mode("finish")
