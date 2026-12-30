shader_type spatial;
render_mode unshaded, fog_disabled;

// Adreno 619 optimized sea of clouds far below the course — 1 plane, opaque, ~50% fewer trig ops!
uniform vec3 color_light : source_color = vec3(0.95, 0.97, 1.0);
uniform vec3 color_shadow : source_color = vec3(0.56, 0.78, 0.96);
uniform vec3 color_horizon : source_color = vec3(0.62, 0.86, 1.0);
uniform vec3 color_highlight : source_color = vec3(1.0, 0.98, 0.92);

varying vec2 v_world_xz;

void vertex() {
	v_world_xz = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec2 uv = v_world_xz * 0.012 + vec2(TIME * 0.022, -TIME * 0.016);
	float b1 = 0.5 + 0.5 * sin(uv.x * 2.1 + cos(uv.y * 1.7));
	float b2 = 0.5 + 0.5 * cos(uv.y * 2.7 - sin(uv.x * 2.3 + 1.1));
	float b3 = 0.5 + 0.5 * sin((uv.x + uv.y) * 1.55 + TIME * 0.10);
	float billow = smoothstep(0.16, 0.88, b1 * 0.46 + b2 * 0.36 + b3 * 0.18);
	float crest = smoothstep(0.70, 0.96, billow);

	vec2 d = v_world_xz - CAMERA_POSITION_WORLD.xz;
	float haze = smoothstep(44100.0, 846400.0, dot(d, d));

	vec3 col = mix(color_shadow, color_light, billow);
	col = mix(col, color_highlight, crest * 0.36);
	ALBEDO = mix(col, color_horizon, haze * 0.86);
}
