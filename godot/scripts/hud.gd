extends CanvasLayer
class_name RaceHUD

# Clean, joyful, low-text UI for kids on Samsung Galaxy Tab A9+ tablets!
# - Full-screen radial Speedlines overlay (behind HUD elements)
# - Live Start Screen overlaying the 3D hovering fairies (tap either fairy!)
# - Minimal In-Race HUD (live 2-fairy progress bar, 1e/2e badge, combo stars, boost meter, rival arrow)
# - Celebratory Podium Finish overlay & crisp Pause menu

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

# Panels
var _start_panel: Control
var _race_panel: Control
var _finish_panel: Control
var _pause_panel: Control

# Start screen widgets
var _trophy_badge_lbl: Label
var _mute_btn_menu: Button
var _fairy_btn_star: Button
var _fairy_btn_rainbow: Button
var _course_btns: Array[Button] = []
var _diff_btns: Array[Button] = []
var _steer_btn_menu: Button

# Race HUD widgets
var _pos_badge_lbl: Label
var _pos_panel: PanelContainer
var _combo_lbl: Label
var _boost_bar_fill: ColorRect
var _progress_track: Control
var _marker_player: PanelContainer
var _marker_ai: PanelContainer
var _marker_player_lbl: Label
var _marker_ai_lbl: Label
var _countdown_lbl: Label
var _callout_lbl: Label
var _callout_timer: float = 0.0
var _rival_badge: PanelContainer
var _rival_lbl: Label

# Finish screen widgets
var _fin_title_lbl: Label
var _fin_sub_lbl: Label
var _fin_stats_lbl: Label
var _fin_next_btn: Button

# Pause widgets
var _pause_steer_btn: Button
var _pause_mute_btn: Button


func _ready() -> void:
	layer = 10
	_build_speedlines()
	_build_start_screen()
	_build_race_hud()
	_build_finish_screen()
	_build_pause_menu()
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
	sb.shadow_color = Color(0.06, 0.12, 0.30, 0.22)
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
	btn.add_theme_stylebox_override("hover", _make_pill(bg.lightened(0.08), border, 3, radius, 18, 10))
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


func _build_start_screen() -> void:
	_start_panel = Control.new()
	_start_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_start_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_start_panel)

	# --- TOP BAR: Title, Trophy Count, Sound Mute ---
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

	# Left trophy badge
	var tr_panel := PanelContainer.new()
	tr_panel.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.96, 0.80, 0.92), Color(1.0, 0.78, 0.16), 3, 24, 18, 8))
	top_bar.add_child(tr_panel)
	_trophy_badge_lbl = Label.new()
	_trophy_badge_lbl.text = "Trofeeën: 0 / 3"
	_trophy_badge_lbl.add_theme_font_size_override("font_size", 20)
	_trophy_badge_lbl.add_theme_color_override("font_color", Color(0.45, 0.25, 0.04))
	tr_panel.add_child(_trophy_badge_lbl)

	var sp_l := Control.new()
	sp_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top_bar.add_child(sp_l)

	# Grand storybook title!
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

	# --- CENTER LEFT/RIGHT FAIRY PICK BUTTONS (cleanly below the hovering 3D fairies!) ---
	_fairy_btn_star = Button.new()
	_fairy_btn_star.anchor_left = 0.08
	_fairy_btn_star.anchor_right = 0.40
	_fairy_btn_star.anchor_top = 0.63
	_fairy_btn_star.anchor_bottom = 0.63
	_fairy_btn_star.offset_top = 4
	_fairy_btn_star.offset_bottom = 62
	_fairy_btn_star.text = "STERRENVLEUGELS"
	_fairy_btn_star.pressed.connect(func(): fairy_chosen.emit(GameData.FAIRY_STAR))
	_start_panel.add_child(_fairy_btn_star)

	_fairy_btn_rainbow = Button.new()
	_fairy_btn_rainbow.anchor_left = 0.60
	_fairy_btn_rainbow.anchor_right = 0.92
	_fairy_btn_rainbow.anchor_top = 0.63
	_fairy_btn_rainbow.anchor_bottom = 0.63
	_fairy_btn_rainbow.offset_top = 4
	_fairy_btn_rainbow.offset_bottom = 62
	_fairy_btn_rainbow.text = "REGENBOOGVLEUGELS"
	_fairy_btn_rainbow.pressed.connect(func(): fairy_chosen.emit(GameData.FAIRY_RAINBOW))
	_start_panel.add_child(_fairy_btn_rainbow)

	# --- BOTTOM DOCK: Courses + Difficulty + Steering + BIG START BUTTON! ---
	var dock := PanelContainer.new()
	dock.anchor_left = 0.03
	dock.anchor_right = 0.97
	dock.anchor_top = 1.0
	dock.anchor_bottom = 1.0
	dock.offset_top = -176
	dock.offset_bottom = -18
	dock.add_theme_stylebox_override("panel", _make_pill(Color(0.98, 0.99, 1.0, 0.88), Color(1.0, 1.0, 1.0, 0.95), 3, 28, 20, 14))
	_start_panel.add_child(dock)

	var dock_v := VBoxContainer.new()
	dock_v.add_theme_constant_override("separation", 12)
	dock.add_child(dock_v)

	# Row 1: 3 Course Cards
	var row_courses := HBoxContainer.new()
	row_courses.alignment = BoxContainer.ALIGNMENT_CENTER
	row_courses.add_theme_constant_override("separation", 14)
	dock_v.add_child(row_courses)

	_course_btns.clear()
	for i in range(GameData.COURSES.size()):
		var cbtn := Button.new()
		cbtn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cbtn.custom_minimum_size = Vector2(0, 52)
		var idx := i
		cbtn.pressed.connect(func(): course_chosen.emit(idx))
		row_courses.add_child(cbtn)
		_course_btns.append(cbtn)

	# Row 2: Speed/Difficulty + Steering toggle + BIG START RACE button
	var row_go := HBoxContainer.new()
	row_go.alignment = BoxContainer.ALIGNMENT_CENTER
	row_go.add_theme_constant_override("separation", 12)
	dock_v.add_child(row_go)

	_diff_btns.clear()
	for i in range(GameData.DIFFICULTIES.size()):
		var dbtn := Button.new()
		dbtn.custom_minimum_size = Vector2(138, 60)
		var did := i
		dbtn.pressed.connect(func(): difficulty_chosen.emit(did))
		row_go.add_child(dbtn)
		_diff_btns.append(dbtn)

	_steer_btn_menu = Button.new()
	_steer_btn_menu.custom_minimum_size = Vector2(182, 60)
	_steer_btn_menu.pressed.connect(func(): steering_toggled.emit(true))
	row_go.add_child(_steer_btn_menu)

	var start_btn := Button.new()
	start_btn.text = "START RACE!"
	start_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	start_btn.custom_minimum_size = Vector2(240, 62)
	_style_button(start_btn, Color(0.14, 0.78, 0.44), Color(0.86, 1.0, 0.90), Color.WHITE, 28, 28)
	start_btn.pressed.connect(func(): start_race_pressed.emit())
	row_go.add_child(start_btn)


func _build_race_hud() -> void:
	_race_panel = Control.new()
	_race_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_race_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_race_panel)

	# --- TOP LEFT: Position Badge (1e / 2e) + Ring Combo + Boost Energy Bar ---
	var tl_box := VBoxContainer.new()
	tl_box.position = Vector2(22, 18)
	tl_box.add_theme_constant_override("separation", 8)
	tl_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_race_panel.add_child(tl_box)

	var row_top := HBoxContainer.new()
	row_top.add_theme_constant_override("separation", 10)
	row_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tl_box.add_child(row_top)

	_pos_panel = PanelContainer.new()
	_pos_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pos_panel.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.80, 0.14, 0.94), Color.WHITE, 3, 22, 18, 6))
	row_top.add_child(_pos_panel)

	_pos_badge_lbl = Label.new()
	_pos_badge_lbl.text = "1e"
	_pos_badge_lbl.add_theme_font_size_override("font_size", 32)
	_pos_badge_lbl.add_theme_color_override("font_color", Color.WHITE)
	_pos_badge_lbl.add_theme_color_override("font_outline_color", Color(0.55, 0.28, 0.02))
	_pos_badge_lbl.add_theme_constant_override("outline_size", 5)
	_pos_panel.add_child(_pos_badge_lbl)

	_combo_lbl = Label.new()
	_combo_lbl.text = ""
	_combo_lbl.add_theme_font_size_override("font_size", 24)
	_combo_lbl.add_theme_color_override("font_color", Color(1.0, 0.94, 0.42))
	_combo_lbl.add_theme_color_override("font_outline_color", Color(0.18, 0.24, 0.56))
	_combo_lbl.add_theme_constant_override("outline_size", 6)
	row_top.add_child(_combo_lbl)

	# Compact Golden Boost Energy Bar
	var boost_bg := Panel.new()
	boost_bg.custom_minimum_size = Vector2(180, 18)
	boost_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	boost_bg.add_theme_stylebox_override("panel", _make_pill(Color(0.10, 0.16, 0.34, 0.55), Color(1, 1, 1, 0.80), 2, 9, 0, 0))
	tl_box.add_child(boost_bg)

	_boost_bar_fill = ColorRect.new()
	_boost_bar_fill.position = Vector2(3, 3)
	_boost_bar_fill.size = Vector2(174, 12)
	_boost_bar_fill.color = Color(1.0, 0.82, 0.18)
	_boost_bar_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	boost_bg.add_child(_boost_bar_fill)

	# --- TOP CENTER: Live 2-Fairy Race Progress Bar (Start -> Finish!) ---
	var prog_shell := PanelContainer.new()
	prog_shell.anchor_left = 0.5
	prog_shell.anchor_right = 0.5
	prog_shell.offset_left = -250
	prog_shell.offset_top = 20
	prog_shell.offset_right = 250
	prog_shell.offset_bottom = 66
	prog_shell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prog_shell.add_theme_stylebox_override("panel", _make_pill(Color(0.98, 0.99, 1.0, 0.84), Color(1, 1, 1, 0.95), 3, 23, 18, 6))
	_race_panel.add_child(prog_shell)

	_progress_track = Control.new()
	_progress_track.custom_minimum_size = Vector2(460, 32)
	_progress_track.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prog_shell.add_child(_progress_track)

	var line_bg := ColorRect.new()
	line_bg.position = Vector2(14, 13)
	line_bg.size = Vector2(432, 7)
	line_bg.color = Color(0.76, 0.87, 0.98)
	line_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_progress_track.add_child(line_bg)

	var fin_flag := Label.new()
	fin_flag.text = "FINISH"
	fin_flag.position = Vector2(404, -2)
	fin_flag.add_theme_font_size_override("font_size", 11)
	fin_flag.add_theme_color_override("font_color", Color(0.24, 0.36, 0.68))
	_progress_track.add_child(fin_flag)

	# Rival & Player tokens slightly staggered vertically so BOTH stay visible even neck-and-neck!
	_marker_ai = _make_token(Color(0.98, 0.44, 0.72), "AI")
	_marker_ai.position.y = -4
	_marker_ai_lbl = _marker_ai.get_child(0) as Label
	_progress_track.add_child(_marker_ai)

	_marker_player = _make_token(Color(0.22, 0.62, 1.0), "JIJ")
	_marker_player.position.y = 8
	_marker_player_lbl = _marker_player.get_child(0) as Label
	_progress_track.add_child(_marker_player)

	# --- RIVAL INDICATOR (when AI is close behind or off to the side) ---
	_rival_badge = PanelContainer.new()
	_rival_badge.visible = false
	_rival_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rival_badge.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.98, 0.94, 0.90), Color(1.0, 0.48, 0.76), 3, 18, 12, 4))
	_race_panel.add_child(_rival_badge)

	_rival_lbl = Label.new()
	_rival_lbl.add_theme_font_size_override("font_size", 16)
	_rival_lbl.add_theme_color_override("font_color", Color(0.18, 0.22, 0.44))
	_rival_badge.add_child(_rival_lbl)

	# --- CENTER COUNTDOWN & BRIEF EXCITING CALLOUT ---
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
	_callout_lbl.anchor_top = 0.22
	_callout_lbl.anchor_bottom = 0.22
	_callout_lbl.offset_left = -260
	_callout_lbl.offset_right = 260
	_callout_lbl.offset_top = -32
	_callout_lbl.offset_bottom = 32
	_callout_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_callout_lbl.add_theme_font_size_override("font_size", 36)
	_callout_lbl.add_theme_color_override("font_color", Color(1.0, 0.96, 0.45))
	_callout_lbl.add_theme_color_override("font_outline_color", Color(0.24, 0.14, 0.54))
	_callout_lbl.add_theme_constant_override("outline_size", 8)
	_callout_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_callout_lbl.visible = false
	_race_panel.add_child(_callout_lbl)


func _make_token(bg: Color, txt: String) -> PanelContainer:
	var pc := PanelContainer.new()
	pc.size = Vector2(36, 28)
	pc.position = Vector2(6, 2)
	pc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pc.add_theme_stylebox_override("panel", _make_pill(bg, Color.WHITE, 2, 14, 6, 2))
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

	# Top celebration banner (leaves entire center wide open for 3D podium + trophy!)
	var top_card := PanelContainer.new()
	top_card.anchor_left = 0.5
	top_card.anchor_right = 0.5
	top_card.offset_left = -360
	top_card.offset_top = 22
	top_card.offset_right = 360
	top_card.offset_bottom = 132
	top_card.add_theme_stylebox_override("panel", _make_pill(Color(1.0, 0.99, 0.94, 0.92), Color(1.0, 0.78, 0.16), 4, 28, 24, 10))
	_finish_panel.add_child(top_card)

	var tv := VBoxContainer.new()
	tv.alignment = BoxContainer.ALIGNMENT_CENTER
	tv.add_theme_constant_override("separation", 2)
	top_card.add_child(tv)

	_fin_title_lbl = Label.new()
	_fin_title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_fin_title_lbl.add_theme_font_size_override("font_size", 40)
	_fin_title_lbl.add_theme_color_override("font_color", Color(0.95, 0.54, 0.04))
	_fin_title_lbl.add_theme_color_override("font_outline_color", Color.WHITE)
	_fin_title_lbl.add_theme_constant_override("outline_size", 6)
	tv.add_child(_fin_title_lbl)

	_fin_sub_lbl = Label.new()
	_fin_sub_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_fin_sub_lbl.add_theme_font_size_override("font_size", 20)
	_fin_sub_lbl.add_theme_color_override("font_color", Color(0.18, 0.28, 0.54))
	tv.add_child(_fin_sub_lbl)

	# Bottom bar: compact stats + big Replay / Next / Menu buttons!
	var bot_v := VBoxContainer.new()
	bot_v.anchor_left = 0.5
	bot_v.anchor_right = 0.5
	bot_v.anchor_top = 1.0
	bot_v.anchor_bottom = 1.0
	bot_v.offset_left = -380
	bot_v.offset_right = 380
	bot_v.offset_top = -132
	bot_v.offset_bottom = -22
	bot_v.alignment = BoxContainer.ALIGNMENT_CENTER
	bot_v.add_theme_constant_override("separation", 10)
	_finish_panel.add_child(bot_v)

	var stat_pill := PanelContainer.new()
	stat_pill.add_theme_stylebox_override("panel", _make_pill(Color(0.98, 0.99, 1.0, 0.88), Color(0.60, 0.82, 1.0), 2, 18, 16, 6))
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
	replay_btn.custom_minimum_size = Vector2(215, 58)
	_style_button(replay_btn, Color(0.14, 0.78, 0.44), Color(0.86, 1.0, 0.90), Color.WHITE, 22, 26)
	replay_btn.pressed.connect(func(): restart_pressed.emit())
	btn_row.add_child(replay_btn)

	_fin_next_btn = Button.new()
	_fin_next_btn.text = "Volgende baan!"
	_fin_next_btn.custom_minimum_size = Vector2(225, 58)
	_style_button(_fin_next_btn, Color(0.20, 0.62, 1.0), Color(0.88, 0.96, 1.0), Color.WHITE, 22, 26)
	_fin_next_btn.pressed.connect(func(): next_course_pressed.emit())
	btn_row.add_child(_fin_next_btn)

	var menu_btn := Button.new()
	menu_btn.text = "Startscherm"
	menu_btn.custom_minimum_size = Vector2(180, 58)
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

	# Fairy selection buttons highlight
	var star_sel := (data.selected_fairy == GameData.FAIRY_STAR)
	_fairy_btn_star.text = ("JIJ: STERRENVLEUGELS" if star_sel else "STERRENVLEUGELS (AI)")
	_style_button(
		_fairy_btn_star,
		Color(0.20, 0.44, 0.94, 0.96) if star_sel else Color(0.96, 0.98, 1.0, 0.80),
		Color(1.0, 0.86, 0.24) if star_sel else Color(0.55, 0.74, 0.98),
		Color.WHITE if star_sel else Color(0.18, 0.28, 0.54),
		20 if star_sel else 17,
		26
	)
	_fairy_btn_rainbow.text = ("JIJ: REGENBOOGVLEUGELS" if not star_sel else "REGENBOOGVLEUGELS (AI)")
	_style_button(
		_fairy_btn_rainbow,
		Color(0.96, 0.34, 0.64, 0.96) if not star_sel else Color(0.96, 0.98, 1.0, 0.80),
		Color(1.0, 0.86, 0.24) if not star_sel else Color(0.96, 0.64, 0.82),
		Color.WHITE if not star_sel else Color(0.36, 0.16, 0.38),
		20 if not star_sel else 17,
		26
	)

	# Course cards (with won Trophy indicator!)
	for i in range(_course_btns.size()):
		var cfg: Dictionary = GameData.COURSES[i]
		var won := bool(data.trophies[i])
		var sel := (data.selected_course == i)
		var tag := "  [TROFEE]" if won else ""
		_course_btns[i].text = "%d. %s%s" % [i + 1, str(cfg["name"]), tag]
		var acc: Color = cfg["accent"]
		_style_button(
			_course_btns[i],
			acc if sel else Color(0.95, 0.97, 1.0),
			Color(1.0, 0.84, 0.20) if sel else acc.lightened(0.35),
			Color.WHITE if sel else Color(0.16, 0.24, 0.44),
			18,
			20
		)

	# Difficulty star buttons
	for i in range(_diff_btns.size()):
		var dcfg: Dictionary = GameData.DIFFICULTIES[i]
		var sel := (data.selected_difficulty == i)
		var stars := "*".repeat(int(dcfg["stars"]))
		_diff_btns[i].text = "%s %s" % [stars, str(dcfg["label"])]
		_style_button(
			_diff_btns[i],
			Color(1.0, 0.72, 0.16) if sel else Color(0.95, 0.97, 1.0),
			Color.WHITE if sel else Color(0.84, 0.86, 0.94),
			Color.WHITE if sel else Color(0.24, 0.28, 0.46),
			18,
			22
		)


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
	_callout_lbl.scale = Vector2(1.22, 1.22)
	_callout_lbl.pivot_offset = _callout_lbl.size * 0.5
	var tw := create_tween()
	tw.tween_property(_callout_lbl, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func update_race_hud(
	delta: float,
	player_prog: float,
	ai_prog: float,
	finish_dist: float,
	player_fairy: String,
	combo: int,
	boost_charge: float,
	cam: Camera3D,
	ai_world_pos: Vector3,
) -> void:
	if _callout_timer > 0.0:
		_callout_timer -= delta
		if _callout_timer <= 0.0:
			_callout_lbl.visible = false

	# 1e / 2e Position badge
	var first := (player_prog >= ai_prog)
	_pos_badge_lbl.text = "1e" if first else "2e"
	var pbg := Color(1.0, 0.78, 0.12, 0.95) if first else Color(0.56, 0.72, 0.92, 0.94)
	_pos_panel.add_theme_stylebox_override("panel", _make_pill(pbg, Color.WHITE, 3, 22, 18, 6))

	# Ring Combo stars
	if combo >= 2:
		_combo_lbl.text = "x%d COMBO!" % combo
	elif combo == 1:
		_combo_lbl.text = "RING!"
	else:
		_combo_lbl.text = ""

	# Boost energy bar
	_boost_bar_fill.size.x = 174.0 * clampf(boost_charge, 0.0, 1.0)
	_boost_bar_fill.color = Color(1.0, 0.84, 0.18) if boost_charge >= 0.25 else Color(0.68, 0.74, 0.88)

	# Progress bar markers!
	var p_frac := clampf(player_prog / maxf(finish_dist, 1.0), 0.0, 1.0)
	var a_frac := clampf(ai_prog / maxf(finish_dist, 1.0), 0.0, 1.0)
	var track_w := 412.0
	_marker_ai.position.x = 6.0 + a_frac * track_w
	_marker_player.position.x = 6.0 + p_frac * track_w
	var p_col := Color(0.20, 0.52, 1.0) if player_fairy == GameData.FAIRY_STAR else Color(0.98, 0.36, 0.68)
	var a_col := Color(0.98, 0.36, 0.68) if player_fairy == GameData.FAIRY_STAR else Color(0.20, 0.52, 1.0)
	_marker_player.add_theme_stylebox_override("panel", _make_pill(p_col, Color.WHITE, 2, 14, 6, 2))
	_marker_ai.add_theme_stylebox_override("panel", _make_pill(a_col, Color.WHITE, 2, 14, 6, 2))

	# Subtle rival distance indicator if AI is slightly offscreen or trailing close behind!
	var gap_m := int(round(ai_prog - player_prog))
	var vp := get_viewport().get_visible_rect().size
	if cam and absf(float(gap_m)) >= 4.0 and absf(float(gap_m)) <= 120.0:
		var behind_cam := cam.is_position_behind(ai_world_pos)
		var sp := cam.unproject_position(ai_world_pos)
		var on_screen := (not behind_cam) and sp.x > 60.0 and sp.x < vp.x - 60.0 and sp.y > 70.0 and sp.y < vp.y - 70.0
		if not on_screen:
			_rival_badge.visible = true
			if behind_cam:
				_rival_lbl.text = "AI achter je: %dm" % absi(gap_m)
				_rival_badge.position = Vector2(vp.x * 0.5 - 88.0, vp.y - 68.0)
			else:
				var sx := clampf(sp.x - 74.0, 24.0, vp.x - 190.0)
				var sy := clampf(sp.y - 20.0, 96.0, vp.y - 110.0)
				_rival_lbl.text = "AI vooruit: %dm" % absi(gap_m)
				_rival_badge.position = Vector2(sx, sy)
		else:
			_rival_badge.visible = false
	else:
		_rival_badge.visible = false


func show_finish_summary(won: bool, course_id: int, finish_time: float, rings: int, max_combo: int, newly_earned: bool) -> void:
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

	_fin_stats_lbl.text = "Tijd: %.1f sec   |   Ringen: %d   |   Beste combo: x%d" % [finish_time, rings, maxi(max_combo, 1)]
	_fin_next_btn.visible = (course_id < GameData.COURSES.size() - 1)
	show_mode("finish")
