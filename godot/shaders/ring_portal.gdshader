shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

// Shimmering fairy boost portal vortex inside speed rings!
// Features smooth camera-proximity fade so passing through a ring never blocks or washes out the lens!
uniform vec4 core_color : source_color = vec4(1.0, 0.88, 0.32, 0.34);
uniform float is_rainbow = 0.0;
uniform float pulse_boost = 0.0;

varying vec3 v_world_pos;

vec3 rainbow_col(float t) {
	return 0.55 + 0.45 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = (UV - vec2(0.5)) * 2.0;
	float r = length(p);
	float ang = atan(p.y, p.x);

	// Smoothly fade out portal film when camera gets within 7m so center view stays crystal-clear!
	float cam_dist = distance(v_world_pos, CAMERA_POSITION_WORLD);
	float cam_fade = smoothstep(2.5, 8.2, cam_dist);

	float disc_mask = 1.0 - smoothstep(0.90, 1.0, r);
	// Luminous halo hugging the inner rim -> crystal-clear center sightline!
	float rim = smoothstep(0.56, 0.94, r);
	float swirl = 0.5 + 0.5 * sin(ang * 5.0 + r * 7.5 - TIME * 5.5);
	float ring_wave = 0.5 + 0.5 * sin(r * 14.0 - TIME * 8.0);
	float sparkle = pow(max(0.0, sin(ang * 8.0 - TIME * 3.8) * sin(r * 9.0 + TIME * 4.5)), 4.0);

	vec3 base_c = is_rainbow > 0.5 ? rainbow_col(ang * 0.15915 + TIME * 0.52) : core_color.rgb;
	vec3 col = mix(base_c, vec3(1.0, 0.99, 0.92), sparkle * 0.52 + pulse_boost * 0.42);
	float alpha = (0.02 + rim * 0.28 + swirl * rim * 0.18 + ring_wave * 0.04 + sparkle * 0.14 + pulse_boost * 0.26) * disc_mask * cam_fade;
	ALBEDO = col * (1.15 + pulse_boost * 0.70);
	ALPHA = clamp(alpha, 0.0, 0.62);
}
