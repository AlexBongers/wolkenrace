extends MeshInstance3D
class_name RibbonTrail

# Silky, shader-powered 60-FPS dynamic 3D fairy flight trail!
# Single triangle strip with smooth UV mapping -> 1 draw call, feathered glow,
# scrolling fairy stardust sparkles, and vivid 6-band rainbow shimmer!

@export var max_points: int = 28
@export var base_width: float = 0.62
@export var is_rainbow: bool = false

var _im: ImmediateMesh
var _mat: ShaderMaterial
var _points: Array[Vector3] = []
var _rights: Array[Vector3] = []
var _sample_accum: float = 0.0
var _active: bool = true
var _width_mult: float = 1.0
var _boost_glow: float = 0.0


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	_im = ImmediateMesh.new()
	mesh = _im
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/ribbon_trail.gdshader")
	_mat.set_shader_parameter("is_rainbow", 1.0 if is_rainbow else 0.0)
	_mat.set_shader_parameter("boost_glow", 0.0)
	material_override = _mat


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


func push_sample(world_pos: Vector3, right_vec: Vector3, width_scale: float, delta: float, boost_01: float = 0.0) -> void:
	if not _active:
		return
	var alpha_smooth := 1.0 - exp(-9.0 * delta)
	_width_mult = lerpf(_width_mult, width_scale, alpha_smooth)
	_boost_glow = lerpf(_boost_glow, clampf(boost_01, 0.0, 1.0), alpha_smooth)
	if _mat:
		_mat.set_shader_parameter("boost_glow", _boost_glow)

	var rn := right_vec.normalized()
	if not _rights.is_empty() and _rights[0].dot(rn) < 0.0:
		rn = -rn

	_sample_accum += delta
	if _points.is_empty() or _sample_accum >= 0.016 or _points[0].distance_to(world_pos) > 0.42:
		_sample_accum = 0.0
		_points.push_front(world_pos)
		_rights.push_front(rn)
		while _points.size() > max_points:
			_points.pop_back()
			_rights.pop_back()
	else:
		_points[0] = world_pos
		_rights[0] = rn

	_rebuild_mesh()


func _rebuild_mesh() -> void:
	_im.clear_surfaces()
	var n := _points.size()
	if n < 2:
		return

	var total_w := base_width * (2.10 if is_rainbow else 1.55) * _width_mult
	_im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in range(n):
		var t := float(i) / float(n - 1)
		# Gentle swell right behind fairy, then graceful silk taper to the tail tip
		var swell := sin(minf(t * 5.0, 1.0) * PI * 0.5)
		var taper := (0.45 + 0.55 * swell) * (1.0 - t * 0.58)
		var p := _points[i]
		var r := _rights[i] * (total_w * 0.5 * taper)
		# Subtle float downward so chase camera always sees full width cleanly
		var drop := Vector3.DOWN * (t * 0.42)
		_im.surface_set_uv(Vector2(0.0, t))
		_im.surface_add_vertex(p + drop - r)
		_im.surface_set_uv(Vector2(1.0, t))
		_im.surface_add_vertex(p + drop + r)
	_im.surface_end()
