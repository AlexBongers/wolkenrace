extends CanvasLayer
class_name TouchControls

# Lean, zero-allocation Multi-Touch Controls for Samsung Galaxy Tab A9+!
# - Left half: floating virtual thumbstick with directional guide chevrons & active glow
# - Bottom-right: sparkling Vleugelslag / Boost orb with live radial charge ring!
# - Top-right: crisp Pause circle ('II')

signal pause_pressed()

var steer_vector: Vector2 = Vector2.ZERO
var boost_held: bool = false
var boost_just_pressed: bool = false

var _root: Control
var _stick_base: Control
var _stick_knob: Panel
var _stick_hint_lbl: Label
var _stick_touch_id: int = -1
var _stick_origin: Vector2 = Vector2.ZERO
var _stick_radius: float = 72.0

var _boost_btn: Control
var _boost_ring: Control
var _boost_panel: PanelContainer
var _boost_touch_id: int = -1
var _pause_btn: Button

var _sb_boost_ready: StyleBoxFlat
var _sb_boost_cool: StyleBoxFlat
var _was_boost_ready: bool = true
var _boost_charge: float = 1.0
var _pulse_t: float = 0.0

var _enabled_for_gameplay: bool = false
var _simple_mode: bool = false
var _force_preview: bool = false


class StickRingVisual extends Control:
	var simple_mode: bool = false
	var active_drag: bool = false

	func _draw() -> void:
		var c := size * 0.5
		var r := minf(c.x, c.y) - 4.0
		draw_circle(c, r, Color(0.10, 0.20, 0.44, 0.22 if active_drag else 0.14))
		draw_arc(c, r, 0.0, TAU, 32, Color(1.0, 1.0, 1.0, 0.86 if active_drag else 0.66), 3.5, true)
		draw_arc(c, r - 9.0, 0.0, TAU, 24, Color(0.68, 0.92, 1.0, 0.34 if active_drag else 0.20), 1.8, true)

		# Subtle directional chevron dots
		var dirs: Array[Vector2] = [Vector2.LEFT, Vector2.RIGHT]
		if not simple_mode:
			dirs.append(Vector2.UP)
			dirs.append(Vector2.DOWN)
		var col := Color(1.0, 1.0, 1.0, 0.72 if active_drag else 0.52)
		for d in dirs:
			var tip := c + d * (r - 12.0)
			var perp := Vector2(-d.y, d.x)
			var p1 := tip - d * 9.0 + perp * 7.0
			var p2 := tip - d * 9.0 - perp * 7.0
			draw_line(p1, tip, col, 2.6, true)
			draw_line(p2, tip, col, 2.6, true)


class BoostChargeRing extends Control:
	var charge: float = 1.0

	func _draw() -> void:
		var c := size * 0.5
		var r := minf(c.x, c.y) - 5.0
		draw_arc(c, r, 0.0, TAU, 32, Color(0.10, 0.16, 0.36, 0.42), 7.0, true)
		var frac := clampf(charge, 0.0, 1.0)
		if frac > 0.01:
			var ready := frac >= 0.25
			var arc_col := Color(1.0, 0.92, 0.34, 0.98) if ready else Color(0.64, 0.78, 0.96, 0.80)
			draw_arc(c, r, -PI * 0.5, -PI * 0.5 + TAU * frac, 32, arc_col, 7.5, true)
		if frac >= 0.98:
			draw_arc(c, r + 5.0, 0.0, TAU, 28, Color(1.0, 0.96, 0.52, 0.32), 3.0, true)


func _ready() -> void:
	layer = 12
	_sb_boost_ready = _make_circle_style(Color(0.98, 0.66, 0.10, 0.94), Color(1.0, 0.96, 0.78), 4, 68)
	_sb_boost_cool = _make_circle_style(Color(0.42, 0.48, 0.66, 0.68), Color(0.78, 0.84, 0.94, 0.72), 4, 68)
	_build_ui()
	set_gameplay_visible(false)


func _make_circle_style(bg: Color, border: Color, border_w: int = 4, radius: int = 48) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.shadow_color = Color(0.06, 0.14, 0.34, 0.26)
	sb.shadow_size = 0 if GameData.is_mobile_device() else 8
	sb.shadow_offset = Vector2(0, 4)
	return sb


func _build_ui() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	_pause_btn = Button.new()
	_pause_btn.text = "II"
	_pause_btn.anchor_left = 1.0
	_pause_btn.anchor_right = 1.0
	_pause_btn.offset_left = -78
	_pause_btn.offset_top = 16
	_pause_btn.offset_right = -20
	_pause_btn.offset_bottom = 74
	_pause_btn.focus_mode = Control.FOCUS_NONE
	_pause_btn.add_theme_font_size_override("font_size", 21)
	_pause_btn.add_theme_color_override("font_color", Color(0.14, 0.22, 0.46))
	var psb := _make_circle_style(Color(1.0, 0.99, 0.96, 0.92), Color(0.24, 0.72, 1.0), 3, 29)
	_pause_btn.add_theme_stylebox_override("normal", psb)
	_pause_btn.add_theme_stylebox_override("hover", psb)
	_pause_btn.add_theme_stylebox_override("pressed", psb)
	_pause_btn.pressed.connect(func(): pause_pressed.emit())
	_root.add_child(_pause_btn)

	# --- LEFT FLOATING THUMBSTICK ---
	_stick_base = StickRingVisual.new()
	_stick_base.size = Vector2(164, 164)
	_stick_base.anchor_left = 0.0
	_stick_base.anchor_top = 1.0
	_stick_base.anchor_right = 0.0
	_stick_base.anchor_bottom = 1.0
	_stick_base.offset_left = 50
	_stick_base.offset_top = -220
	_stick_base.offset_right = 214
	_stick_base.offset_bottom = -56
	_stick_base.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_stick_base)

	_stick_knob = Panel.new()
	_stick_knob.size = Vector2(72, 72)
	_stick_knob.position = Vector2(46, 46)
	_stick_knob.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stick_knob.add_theme_stylebox_override("panel", _make_circle_style(Color(0.26, 0.78, 1.0, 0.94), Color.WHITE, 4, 36))
	_stick_base.add_child(_stick_knob)

	_stick_hint_lbl = Label.new()
	_stick_hint_lbl.text = "STUUR"
	_stick_hint_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stick_hint_lbl.position = Vector2(0, 168)
	_stick_hint_lbl.size = Vector2(164, 24)
	_stick_hint_lbl.add_theme_font_size_override("font_size", 14)
	_stick_hint_lbl.add_theme_color_override("font_color", Color(1, 1, 1, 0.92))
	_stick_hint_lbl.add_theme_color_override("font_outline_color", Color(0.10, 0.20, 0.42, 0.88))
	_stick_hint_lbl.add_theme_constant_override("outline_size", 4)
	_stick_hint_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stick_base.add_child(_stick_hint_lbl)

	# --- RIGHT BOOST BUTTON WITH LIVE RADIAL CHARGE RING ---
	_boost_btn = Control.new()
	_boost_btn.anchor_left = 1.0
	_boost_btn.anchor_top = 1.0
	_boost_btn.anchor_right = 1.0
	_boost_btn.anchor_bottom = 1.0
	_boost_btn.offset_left = -214
	_boost_btn.offset_top = -216
	_boost_btn.offset_right = -50
	_boost_btn.offset_bottom = -52
	_boost_btn.pivot_offset = Vector2(82, 82)
	_boost_btn.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_boost_btn)

	_boost_panel = PanelContainer.new()
	_boost_panel.position = Vector2(14, 14)
	_boost_panel.size = Vector2(136, 136)
	_boost_panel.custom_minimum_size = Vector2(136, 136)
	_boost_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boost_panel.add_theme_stylebox_override("panel", _sb_boost_ready)
	_boost_btn.add_child(_boost_panel)

	var vb := VBoxContainer.new()
	vb.alignment = BoxContainer.ALIGNMENT_CENTER
	vb.add_theme_constant_override("separation", 1)
	vb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boost_panel.add_child(vb)

	var b_star := Label.new()
	b_star.text = "★"
	b_star.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b_star.add_theme_font_size_override("font_size", 20)
	b_star.add_theme_color_override("font_color", Color(1.0, 0.98, 0.72))
	b_star.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(b_star)

	var b_title := Label.new()
	b_title.text = "BOOST!"
	b_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b_title.add_theme_font_size_override("font_size", 25)
	b_title.add_theme_color_override("font_color", Color.WHITE)
	b_title.add_theme_color_override("font_outline_color", Color(0.62, 0.28, 0.02))
	b_title.add_theme_constant_override("outline_size", 5)
	b_title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(b_title)

	var b_sub := Label.new()
	b_sub.text = "Vleugelslag"
	b_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b_sub.add_theme_font_size_override("font_size", 13)
	b_sub.add_theme_color_override("font_color", Color(1.0, 0.98, 0.88))
	b_sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vb.add_child(b_sub)

	_boost_ring = BoostChargeRing.new()
	_boost_ring.set_anchors_preset(Control.PRESET_FULL_RECT)
	_boost_ring.pivot_offset = Vector2(82, 82)
	_boost_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boost_btn.add_child(_boost_ring)


func _process(delta: float) -> void:
	if not _root or not _root.visible:
		return
	# Zero-redraw GPU-transform pulse when boost is full (eliminates per-frame 2D draw_arc CPU work!)
	if _boost_charge >= 0.98 and _boost_ring:
		_pulse_t += delta
		var sc := 1.0 + 0.024 * sin(_pulse_t * 5.0)
		_boost_ring.scale = Vector2(sc, sc)
	elif _boost_ring and _boost_ring.scale != Vector2.ONE:
		_boost_ring.scale = Vector2.ONE


func set_simple_mode(simple: bool) -> void:
	_simple_mode = simple
	if _stick_hint_lbl:
		_stick_hint_lbl.text = "LINKS / RECHTS" if simple else "STUUR"
	if _stick_base is StickRingVisual:
		(_stick_base as StickRingVisual).simple_mode = simple
		_stick_base.queue_redraw()


func set_force_preview(enabled: bool) -> void:
	_force_preview = enabled
	_refresh_visibility()


func set_gameplay_visible(active: bool) -> void:
	_enabled_for_gameplay = active
	if not active:
		reset_inputs()
	_refresh_visibility()


func set_boost_charge(charge_01: float) -> void:
	var c := clampf(charge_01, 0.0, 1.0)
	var crossed_full := (c >= 0.98) != (_boost_charge >= 0.98)
	if (absf(c - _boost_charge) > 0.018 or crossed_full) and _boost_ring is BoostChargeRing:
		_boost_charge = c
		(_boost_ring as BoostChargeRing).charge = c
		_boost_ring.queue_redraw()
	if not _boost_panel:
		return
	var ready := c >= 0.25
	if ready != _was_boost_ready:
		_was_boost_ready = ready
		_boost_panel.add_theme_stylebox_override("panel", _sb_boost_ready if ready else _sb_boost_cool)


func is_touch_platform() -> bool:
	return _force_preview or OS.has_feature("android") or OS.has_feature("ios") or DisplayServer.is_touchscreen_available()


func _refresh_visibility() -> void:
	if not _root:
		return
	var has_pad := Input.get_connected_joypads().size() > 0
	_root.visible = _enabled_for_gameplay and (_force_preview or (is_touch_platform() and not has_pad))
	if _pause_btn:
		_pause_btn.visible = _enabled_for_gameplay


func reset_inputs() -> void:
	steer_vector = Vector2.ZERO
	boost_held = false
	boost_just_pressed = false
	_stick_touch_id = -1
	_boost_touch_id = -1
	if _stick_knob:
		_stick_knob.position = Vector2(46, 46)
	if _stick_base is StickRingVisual:
		(_stick_base as StickRingVisual).active_drag = false
		_stick_base.queue_redraw()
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
	if (_boost_btn and _boost_btn.get_global_rect().grow(42.0).has_point(pos)) or pos.x >= vp_size.x * 0.56:
		if _boost_touch_id == -1:
			_boost_touch_id = idx
			boost_held = true
			boost_just_pressed = true
			_boost_btn.scale = Vector2(0.90, 0.90)
			return
	if pos.x < vp_size.x * 0.56 and _stick_touch_id == -1:
		_stick_touch_id = idx
		var center_clamp := Vector2(clampf(pos.x, 96.0, vp_size.x * 0.44), clampf(pos.y, vp_size.y * 0.34, vp_size.y - 96.0))
		_stick_origin = center_clamp
		_stick_base.global_position = center_clamp - _stick_base.size * 0.5
		if _stick_base is StickRingVisual:
			(_stick_base as StickRingVisual).active_drag = true
			_stick_base.queue_redraw()
		_update_stick(pos)


func _handle_touch_drag(idx: int, pos: Vector2) -> void:
	if idx == _stick_touch_id:
		_update_stick(pos)


func _handle_touch_up(idx: int) -> void:
	if idx == _stick_touch_id:
		_stick_touch_id = -1
		steer_vector = Vector2.ZERO
		_stick_knob.position = Vector2(46, 46)
		var vp_size := get_viewport().get_visible_rect().size
		_stick_base.global_position = Vector2(50.0, vp_size.y - 220.0)
		if _stick_base is StickRingVisual:
			(_stick_base as StickRingVisual).active_drag = false
			_stick_base.queue_redraw()
	elif idx == _boost_touch_id:
		_boost_touch_id = -1
		boost_held = false
		_boost_btn.scale = Vector2.ONE


func _update_stick(pos: Vector2) -> void:
	var delta := pos - _stick_origin
	if delta.length() > _stick_radius:
		delta = delta.normalized() * _stick_radius
	var norm := delta / _stick_radius
	steer_vector = Vector2.ZERO if norm.length() < 0.08 else Vector2(norm.x, 0.0 if _simple_mode else -norm.y)
	_stick_knob.position = Vector2(46, 46) + Vector2(delta.x, 0.0 if _simple_mode else delta.y)
