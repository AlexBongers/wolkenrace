shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

// Soft feathered radial contact shadow beneath fairies over clouds!
uniform vec4 shadow_color : source_color = vec4(0.14, 0.24, 0.56, 0.46);

varying vec2 v_local_xz;

void vertex() {
	v_local_xz = VERTEX.xz;
}

void fragment() {
	float r = length(v_local_xz) / 1.22;
	float falloff = exp(-r * r * 3.4) * (1.0 - smoothstep(0.72, 1.0, r));
	ALBEDO = shadow_color.rgb;
	ALPHA = clamp(falloff * shadow_color.a, 0.0, 0.55);
}
