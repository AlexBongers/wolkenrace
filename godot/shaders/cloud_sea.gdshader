shader_type spatial;
render_mode unshaded, fog_disabled;

// Dreamy sunlit sea of clouds far below the course — single plane, opaque, zero overdraw!
uniform vec3 color_light : source_color = vec3(1.0, 0.99, 0.98);
uniform vec3 color_shadow : source_color = vec3(0.72, 0.86, 0.99);
uniform vec3 color_horizon : source_color = vec3(0.54, 0.82, 1.0);

varying vec3 v_world;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = v_world.xz * 0.014 + vec2(TIME * 0.025, -TIME * 0.018);
	float b1 = 0.5 + 0.5 * sin(uv.x * 2.1 + cos(uv.y * 1.7));
	float b2 = 0.5 + 0.5 * cos(uv.y * 2.8 - sin(uv.x * 2.4 + 1.2));
	float b3 = 0.5 + 0.5 * sin((uv.x + uv.y) * 1.35 + TIME * 0.12);
	float billow = smoothstep(0.18, 0.86, b1 * 0.45 + b2 * 0.35 + b3 * 0.20);

	float dist = length(v_world.xz - CAMERA_POSITION_WORLD.xz);
	float haze = smoothstep(260.0, 950.0, dist);

	vec3 col = mix(color_shadow, color_light, billow);
	col = mix(col, color_horizon, haze * 0.82);
	ALBEDO = col;
}
