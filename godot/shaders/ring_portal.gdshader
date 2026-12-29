shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

// Shimmering fairy boost portal glow inside speed rings!
uniform vec4 core_color : source_color = vec4(1.0, 0.92, 0.45, 0.34);
uniform float is_rainbow = 0.0;
uniform float pulse_boost = 0.0;

vec3 rainbow_col(float t) {
	return 0.55 + 0.45 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void fragment() {
	vec2 p = (UV - vec2(0.5)) * 2.0;
	float r = length(p);
	float ang = atan(p.y, p.x);

	// Soft luminous halo concentrated near the inner edge so center stays crystal-clear to see through!
	float disc_mask = 1.0 - smoothstep(0.92, 1.0, r);
	float rim = smoothstep(0.45, 0.95, r);
	float swirl = 0.5 + 0.5 * sin(ang * 4.0 + r * 6.0 - TIME * 5.0);
	float ring_wave = 0.5 + 0.5 * sin(r * 12.0 - TIME * 7.5);

	vec3 base_c = is_rainbow > 0.5 ? rainbow_col(ang * 0.15915 + TIME * 0.45) : core_color.rgb;
	float alpha = (0.06 + rim * 0.24 + swirl * rim * 0.14 + ring_wave * 0.06 + pulse_boost * 0.28) * disc_mask;
	ALBEDO = base_c * (1.2 + pulse_boost * 0.8);
	ALPHA = clamp(alpha, 0.0, 0.62);
}
