extends CanvasLayer
class_name TouchControls

# Kid-friendly Multi-Touch Controls for Samsung Galaxy Tab A9+!
# - Left half: smooth floating Virtual Thumbstick (left/right + up/down in Free mode,
#   or horizontal steering in Simple mode).
# - Bottom-right: big sparkling Vleugelslag / Boost button!
# - Auto-shows on touch devices (or when screen is touched), auto-hides if Bluetooth gamepad connected.

signal pause_pressed()

var steer_vector: Vector2 = Vector2.ZERO  # x = left/right (-1..1), y = down/up (-1..1, +1 = up!)
var boost_held: bool = false
var boost_just_pressed: bool = false

var _root: Control
var _stick_base: Panel
var _stick_knob: Panel
var _stick_hint_lbl: Label
var _stick_touch_id: int = -1
var _stick_origin: Vector2 = Vector2.ZERO
var _stick_radius: float = 72.0

var _boost_btn: PanelContainer
var _boost_touch_id: int = -1
var _boost_fill_bar: ColorRect
var _pause_btn: Button

var _enabled_for_gameplay: bool = false
var _simple_mode: bool = false
var _force_preview: bool = false


func _ready() -> void:
	layer = 12
	_build_ui()
	set_gameplay_visible(false)


func _make_circle_style(bg: Color, border: Color, border_w: int = 4, radius: int = 48) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.shadow_color = Color(0.06, 0.14, 0.34, 0.25)
	sb.shadow_size = 0 if GameData.is_mobile_device() else 8
	sb.shadow_offset = Vector2(0, 4)
	return sb


func _build_ui() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	# --- TOP RIGHT: Clean circular Pause button ('II') ---
	_pause_btn = Button.new()
	_pause_btn.text = "II"
	_pause_btn.anchor_left = 1.0
	_pause_btn.anchor_right = 1.0
	_pause_btn.offset_left = -78
	_pause_btn.offset_top = 18
	_pause_btn.offset_right = -20
	_pause_btn.offset_bottom = 76
	_pause_btn.focus_mode = Control.FOCUS_NONE
	_pause_btn.add_theme_font_size_override("font_size", 21)
	_pause_btn.add_theme_color_override("font_color", Color(0.14, 0.22, 0.44))
	var psb := _make_circle_style(Color(1.0, 0.99, 0.96, 0.90), Color(0.24, 0.72, 1.0), 3, 29)
	_pause_btn.add_theme_stylebox_override("normal", psb)
	_pause_btn.add_theme_stylebox_override("hover", psb)
	_pause_btn.add_theme_stylebox_override("pressed", psb)
	_pause_btn.pressed.connect(func(): pause_pressed.emit())
	_root.add_child(_pause_btn)

	# --- BOTTOM LEFT: Floating Virtual Thumbstick ---
	_stick_base = Panel.new()
	_stick_base.size = Vector2(160, 160)
	_stick_base.anchor_left = 0.0
	_stick_base.anchor_top = 1.0
	_stick_base.anchor_right = 0.0
	_stick_base.anchor_bottom = 1.0
	_stick_base.offset_left = 54
	_stick_base.offset_top = -216
	_stick_base.offset_right = 214
	_stick_base.offset_bottom = -56
	_stick_base.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stick_base.add_theme_stylebox_override(
		"panel",
		_make_circle_style(Color(1.0, 1.0, 1.0, 0.22), Color(1.0, 1.0, 1.0, 0.74), 4, 80)
	)
	_root.add_child(_stick_base)

	_stick_knob = Panel.new()
	_stick_knob.size = Vector2(74, 74)
	_stick_knob.position = Vector2(43, 43)
	_stick_knob.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stick_knob.add_theme_stylebox_override(
		"panel",
		_make_circle_style(Color(0.32, 0.80, 1.0, 0.90), Color.WHITE, 4, 37)
	)
	_stick_base.add_child(_stick_knob)

	_stick_hint_lbl = Label.new()
	_stick_hint_lbl.text = "STUUR"
	_stick_hint_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stick_hint_lbl.position = Vector2(0, 164)
	_stick_hint_lbl.size = Vector2(160, 24)
	_stick_hint_lbl.add_theme_font_size_override("font_size", 14)
	_stick_hint_lbl.add_theme_color_override("font_color", Color(1, 1, 1, 0.88))
	_stick_hint_lbl.add_theme_color_override("font_outline_color", Color(0.10, 0.20, 0.42, 0.85))
	_stick_hint_lbl.add_theme_constant_override("outline_size", 4)
	_stick_hint_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stick_base.add_child(_stick_hint_lbl)

	# --- BOTTOM RIGHT: Big Joyful Sparkling Wing-Flap / Boost Button! ---
	_boost_btn = PanelContainer.new()
	_boost_btn.anchor_left = 1.0
	_boost_btn.anchor_top = 1.0
	_boost_btn.anchor_right = 1.0
	_boost_btn.anchor_bottom = 1.0
	_boost_btn.offset_left = -204
	_boost_btn.offset_top = -206
	_boost_btn.offset_right = -56
	_boost_btn.offset_bottom = -58
	_boost_btn.custom_minimum_size = Vector2(148, 148)
	_boost_btn.pivot_offset = Vector2(74, 74)
	_boost_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boost_btn.add_theme_stylebox_override(
		"panel",
		_make_circle_style(Color(1.0, 0.72, 0.14, 0.90), Color(1.0, 0.98, 0.86), 5, 74)
	)
	_root.add_child(_boost_btn)

	var vb := VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 2)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boost_btn.add_child(vb)

	var b_title := Label.new()
	b_title.text = "BOOST!"
	b_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b_title.add_theme_font_size_override("font_size", 26)
	b_title.add_theme_color_override("font_color", Color.WHITE)
	b_title.add_theme_color_override("font_outline_color", Color(0.68, 0.32, 0.04))
	b_title.add_theme_constant_override("outline_size", 5)
	b_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(b_title)

	var b_sub := Label.new()
	b_sub.text = "Vleugelslag"
	b_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b_sub.add_theme_font_size_override("font_size", 14)
	b_sub.add_theme_color_override("font_color", Color(1.0, 0.98, 0.88))
	b_sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(b_sub)


func set_simple_mode(simple: bool) -> void:
	_simple_mode = simple
	if _stick_hint_lbl:
		_stick_hint_lbl.text = "LINKS / RECHTS" if simple else "STUUR"


func set_force_preview(enabled: bool) -> void:
	_force_preview = enabled
	_refresh_visibility()


func set_gameplay_visible(active: bool) -> void:
	_enabled_for_gameplay = active
	if not active:
		reset_inputs()
	_refresh_visibility()


func set_boost_charge(charge_01: float) -> void:
	if not _boost_btn:
		return
	var ready := charge_01 >= 0.25
	var bg := Color(1.0, 0.72, 0.14, 0.92) if ready else Color(0.58, 0.56, 0.64, 0.65)
	var border := Color(1.0, 0.98, 0.85) if ready else Color(0.86, 0.86, 0.92, 0.7)
	_boost_btn.add_theme_stylebox_override("panel", _make_circle_style(bg, border, 5, 74))


func is_touch_platform() -> bool:
	return _force_preview or OS.has_feature("android") or OS.has_feature("ios") or DisplayServer.is_touchscreen_available()


func _refresh_visibility() -> void:
	if not _root:
		return
	var has_pad := Input.get_connected_joypads().size() > 0
	_root.visible = _enabled_for_gameplay and (_force_preview or (is_touch_platform() and not has_pad))
	if _pause_btn:
		# Keep pause button accessible on desktop/tablet even without full touch overlay!
		_pause_btn.visible = _enabled_for_gameplay


func reset_inputs() -> void:
	steer_vector = Vector2.ZERO
	boost_held = false
	boost_just_pressed = false
	_stick_touch_id = -1
	_boost_touch_id = -1
	if _stick_knob:
		_stick_knob.position = Vector2(43, 43)
	if _boost_btn:
		_boost_btn.scale = Vector2.ONE


func consume_boost_tap() -> bool:
	var tapped := boost_just_pressed
	boost_just_pressed = false
	return tapped


func _input(event: InputEvent) -> void:
	if not _enabled_for_gameplay:
		return
	if event is InputEventScreenTouch and not _root.visible:
		_root.visible = true
	if not _root.visible:
		return

	if event is InputEventScreenTouch:
		var st := event as InputEventScreenTouch
		if st.pressed:
			_handle_touch_down(st.index, st.position)
		else:
			_handle_touch_up(st.index)
	elif event is InputEventScreenDrag:
		var sd := event as InputEventScreenDrag
		_handle_touch_drag(sd.index, sd.position)


func _handle_touch_down(idx: int, pos: Vector2) -> void:
	if _pause_btn and _pause_btn.get_global_rect().grow(10.0).has_point(pos):
		return

	var vp_size := get_viewport().get_visible_rect().size
	# Right half (or generous hit area around Boost button) -> Boost / Wing-flap!
	if (_boost_btn and _boost_btn.get_global_rect().grow(42.0).has_point(pos)) or pos.x >= vp_size.x * 0.56:
		if _boost_touch_id == -1:
			_boost_touch_id = idx
			boost_held = true
			boost_just_pressed = true
			_boost_btn.scale = Vector2(0.90, 0.90)
			return

	# Left half -> Floating thumbstick!
	if pos.x < vp_size.x * 0.56 and _stick_touch_id == -1:
		_stick_touch_id = idx
		var center_clamp := Vector2(
			clampf(pos.x, 96.0, vp_size.x * 0.44),
			clampf(pos.y, vp_size.y * 0.34, vp_size.y - 96.0)
		)
		_stick_origin = center_clamp
		_stick_base.global_position = center_clamp - _stick_base.size * 0.5
		_update_stick(pos)


func _handle_touch_drag(idx: int, pos: Vector2) -> void:
	if idx == _stick_touch_id:
		_update_stick(pos)


func _handle_touch_up(idx: int) -> void:
	if idx == _stick_touch_id:
		_stick_touch_id = -1
		steer_vector = Vector2.ZERO
		_stick_knob.position = Vector2(43, 43)
		# Gently return stick base to home corner
		var vp_size := get_viewport().get_visible_rect().size
		_stick_base.global_position = Vector2(54.0, vp_size.y - 216.0)
	elif idx == _boost_touch_id:
		_boost_touch_id = -1
		boost_held = false
		_boost_btn.scale = Vector2.ONE


func _update_stick(pos: Vector2) -> void:
	var delta := pos - _stick_origin
	if delta.length() > _stick_radius:
		delta = delta.normalized() * _stick_radius
	var norm := delta / _stick_radius
	if norm.length() < 0.08:
		steer_vector = Vector2.ZERO
	else:
		# Screen Y down -> game flight Y up (push thumb UP to fly UP!)
		steer_vector = Vector2(norm.x, 0.0 if _simple_mode else -norm.y)
	var visual_delta := Vector2(delta.x, 0.0 if _simple_mode else delta.y)
	_stick_knob.position = Vector2(43, 43) + visual_delta
