shader_type spatial;
render_mode unshaded, fog_disabled;

// Dreamy sunlit/sunset/moonlit sea of clouds far below the course — single plane, opaque, zero overdraw!
uniform vec3 color_light : source_color = vec3(0.95, 0.97, 1.0);
uniform vec3 color_shadow : source_color = vec3(0.56, 0.78, 0.96);
uniform vec3 color_horizon : source_color = vec3(0.62, 0.86, 1.0);
uniform vec3 color_highlight : source_color = vec3(1.0, 0.98, 0.92);

varying vec3 v_world;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = v_world.xz * 0.012 + vec2(TIME * 0.022, -TIME * 0.016);
	float b1 = 0.5 + 0.5 * sin(uv.x * 2.1 + cos(uv.y * 1.7 + 0.4));
	float b2 = 0.5 + 0.5 * cos(uv.y * 2.7 - sin(uv.x * 2.3 + 1.1));
	float b3 = 0.5 + 0.5 * sin((uv.x * 0.85 + uv.y * 1.15) * 1.6 + TIME * 0.10);
	float fine = 0.5 + 0.5 * sin(uv.x * 5.2 - uv.y * 4.1 + b1 * 2.0);
	float billow = smoothstep(0.16, 0.88, b1 * 0.42 + b2 * 0.34 + b3 * 0.16 + fine * 0.08);
	float crest = smoothstep(0.70, 0.96, billow);

	float dist = length(v_world.xz - CAMERA_POSITION_WORLD.xz);
	float haze = smoothstep(210.0, 920.0, dist);

	vec3 col = mix(color_shadow, color_light, billow);
	col = mix(col, color_highlight, crest * 0.38);
	col = mix(col, color_horizon, haze * 0.86);
	ALBEDO = col;
}
