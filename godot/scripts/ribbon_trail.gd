extends MeshInstance3D
class_name RibbonTrail

# Zero-allocation, shader-powered 60-FPS dynamic 3D fairy flight trail!
# Uses fixed-capacity PackedVector3Array ring buffer (zero push_front/pop_back shifts!)
# -> 1 draw call, feathered glow, scrolling stardust sparkles & vivid rainbow shimmer!

@export var max_points: int = 24
@export var base_width: float = 0.62
@export var is_rainbow: bool = false

var _im: ImmediateMesh
var _mat: ShaderMaterial
var _pts: PackedVector3Array = PackedVector3Array()
var _rts: PackedVector3Array = PackedVector3Array()
var _head: int = 0
var _count: int = 0
var _sample_accum: float = 0.0
var _sample_interval: float = 0.018
var _active: bool = true
var _width_mult: float = 1.0
var _boost_glow: float = 0.0


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	_im = ImmediateMesh.new()
	mesh = _im
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	_sample_interval = 0.024 if GameData.is_mobile_device() else 0.016
	_pts.resize(max_points)
	_rts.resize(max_points)

	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/ribbon_trail.gdshader")
	_mat.set_shader_parameter("is_rainbow", 1.0 if is_rainbow else 0.0)
	_mat.set_shader_parameter("boost_glow", 0.0)
	material_override = _mat


func reset_trail() -> void:
	global_transform = Transform3D.IDENTITY
	_head = 0
	_count = 0
	_sample_accum = 0.0
	if _im:
		_im.clear_surfaces()


func set_trail_active(enabled: bool) -> void:
	_active = enabled
	visible = enabled
	if not enabled:
		reset_trail()


func push_sample(world_pos: Vector3, right_vec: Vector3, width_scale: float, delta: float, boost_01: float = 0.0) -> void:
	if not _active:
		return
	if _pts.size() != max_points:
		_pts.resize(max_points)
		_rts.resize(max_points)
		_head = 0
		_count = 0

	var alpha_smooth := 1.0 - exp(-9.0 * delta)
	_width_mult = lerpf(_width_mult, width_scale, alpha_smooth)
	var prev_glow := _boost_glow
	_boost_glow = lerpf(_boost_glow, clampf(boost_01, 0.0, 1.0), alpha_smooth)
	if _mat and absf(_boost_glow - prev_glow) > 0.008:
		_mat.set_shader_parameter("boost_glow", _boost_glow)

	var rn := right_vec.normalized()
	if _count > 0 and _rts[_head].dot(rn) < 0.0:
		rn = -rn

	_sample_accum += delta
	if _count == 0 or _sample_accum >= _sample_interval or _pts[_head].distance_squared_to(world_pos) > 0.22:
		_sample_accum = 0.0
		_head = (_head - 1 + max_points) % max_points
		_pts[_head] = world_pos
		_rts[_head] = rn
		if _count < max_points:
			_count += 1
	else:
		_pts[_head] = world_pos
		_rts[_head] = rn

	_rebuild_mesh()


func _rebuild_mesh() -> void:
	_im.clear_surfaces()
	if _count < 2:
		return

	var total_w := base_width * (2.10 if is_rainbow else 1.55) * _width_mult
	var inv_n := 1.0 / float(_count - 1)
	_im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in range(_count):
		var idx := (_head + i) % max_points
		var t := float(i) * inv_n
		var swell := sin(minf(t * 5.0, 1.0) * PI * 0.5)
		var taper := (0.45 + 0.55 * swell) * (1.0 - t * 0.58)
		var p := _pts[idx]
		var r := _rts[idx] * (total_w * 0.5 * taper)
		var drop := Vector3(0.0, -t * 0.42, 0.0)
		_im.surface_set_uv(Vector2(0.0, t))
		_im.surface_add_vertex(p + drop - r)
		_im.surface_set_uv(Vector2(1.0, t))
		_im.surface_add_vertex(p + drop + r)
	_im.surface_end()
