extends MeshInstance3D
class_name RibbonTrail

# Lightweight, 60-FPS dynamic 3D fairy flight trail!
# - Star fairy: glowing golden-azure stardust ribbon
# - Rainbow fairy: vivid flowing multi-band rainbow ribbon!

@export var max_points: int = 28
@export var base_width: float = 0.58
@export var is_rainbow: bool = false

var _im: ImmediateMesh
var _points: Array[Vector3] = []
var _rights: Array[Vector3] = []
var _sample_accum: float = 0.0
var _active: bool = true
var _width_mult: float = 1.0


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	_im = ImmediateMesh.new()
	mesh = _im
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.no_depth_test = false
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	material_override = mat


func reset_trail() -> void:
	global_transform = Transform3D.IDENTITY
	_points.clear()
	_rights.clear()
	if _im:
		_im.clear_surfaces()


func set_trail_active(enabled: bool) -> void:
	_active = enabled
	if not enabled:
		reset_trail()


func push_sample(world_pos: Vector3, right_vec: Vector3, width_scale: float, delta: float) -> void:
	if not _active:
		return
	_width_mult = lerpf(_width_mult, width_scale, minf(1.0, delta * 8.0))
	_sample_accum += delta
	if _points.is_empty() or _sample_accum >= 0.018 or _points[0].distance_to(world_pos) > 0.45:
		_sample_accum = 0.0
		_points.push_front(world_pos)
		_rights.push_front(right_vec.normalized())
		while _points.size() > max_points:
			_points.pop_back()
			_rights.pop_back()
	else:
		_points[0] = world_pos
		_rights[0] = right_vec.normalized()

	_rebuild_mesh()


func _rebuild_mesh() -> void:
	_im.clear_surfaces()
	var n := _points.size()
	if n < 2:
		return

	if is_rainbow:
		# 6 vivid side-by-side rainbow stripes flowing boldly behind Regenboogvleugels!
		var band_colors := [
			Color(1.0, 0.22, 0.42),
			Color(1.0, 0.58, 0.12),
			Color(1.0, 0.90, 0.18),
			Color(0.18, 0.92, 0.52),
			Color(0.16, 0.76, 1.0),
			Color(0.66, 0.32, 1.0),
		]
		var num_bands := band_colors.size()
		var total_w := base_width * 2.15 * _width_mult
		for b in range(num_bands):
			var u0 := -0.5 + float(b) / float(num_bands)
			var u1 := -0.5 + float(b + 1) / float(num_bands)
			var bc: Color = band_colors[b]
			_im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
			for i in range(n):
				var t := float(i) / float(n - 1)
				var taper := (1.0 - t * 0.52)
				var alpha := (1.0 - t) * (1.0 - t * 0.5) * 0.92
				var p := _points[i]
				var r := _rights[i] * total_w * taper
				# Slight downward drift as trail fades so chase camera ALWAYS sees the full rainbow width!
				var drop := Vector3.DOWN * (t * 0.55)
				var col := Color(bc.r, bc.g, bc.b, alpha)
				_im.surface_set_color(col)
				_im.surface_add_vertex(p + drop + r * u0)
				_im.surface_set_color(col)
				_im.surface_add_vertex(p + drop + r * u1)
			_im.surface_end()
	else:
		# Luminous gold-core & starlight-blue ribbon for Sterrenvleugels!
		var total_w := base_width * 1.55 * _width_mult
		_im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
		for i in range(n):
			var t := float(i) / float(n - 1)
			var taper := (1.0 - t * 0.60)
			var alpha := (1.0 - t) * (1.0 - t * 0.55) * 0.88
			var p := _points[i]
			var r := _rights[i] * total_w * 0.5 * taper
			var drop := Vector3.DOWN * (t * 0.50)
			var c_edge := Color(0.28, 0.66, 1.0, alpha * 0.90)
			var c_gold := Color(1.0, 0.88, 0.32, alpha)
			var col := c_gold.lerp(c_edge, clampf(t * 1.25, 0.0, 1.0))
			_im.surface_set_color(col)
			_im.surface_add_vertex(p + drop - r)
			_im.surface_set_color(col)
			_im.surface_add_vertex(p + drop + r)
		_im.surface_end()
