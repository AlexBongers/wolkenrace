shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

// Shimmering fairy boost portal vortex inside speed rings — mobile-tuned!
// Camera proximity fade runs in vertex() (4 verts vs 80k pixels!) + fast multiply-chain sparkles!
uniform vec4 core_color : source_color = vec4(1.0, 0.88, 0.32, 0.34);
uniform float is_rainbow = 0.0;
uniform float pulse_boost = 0.0;

varying float v_cam_fade;

vec3 rainbow_col(float t) {
	return 0.55 + 0.45 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void vertex() {
	vec3 wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_cam_fade = smoothstep(2.6, 8.4, distance(wpos, CAMERA_POSITION_WORLD));
}

void fragment() {
	vec2 p = (UV - vec2(0.5)) * 2.0;
	float r2 = dot(p, p);
	if (r2 > 1.0 || v_cam_fade <= 0.01) {
		ALPHA = 0.0;
		ALBEDO = vec3(0.0);
	} else {
		float r = sqrt(r2);
		float ang = atan(p.y, p.x);

		float disc_mask = 1.0 - smoothstep(0.90, 1.0, r);
		float rim = smoothstep(0.56, 0.94, r);
		float swirl = 0.5 + 0.5 * sin(ang * 5.0 + r * 7.5 - TIME * 5.5);
		float sp_raw = max(0.0, sin(ang * 8.0 - TIME * 3.8) * sin(r * 9.0 + TIME * 4.5));
		float sp2 = sp_raw * sp_raw;
		float sparkle = sp2 * sp2;

		vec3 base_c = is_rainbow > 0.5 ? rainbow_col(ang * 0.15915 + TIME * 0.52) : core_color.rgb;
		vec3 col = mix(base_c, vec3(1.0, 0.99, 0.92), sparkle * 0.50 + pulse_boost * 0.42);
		float alpha = (0.02 + rim * 0.28 + swirl * rim * 0.18 + sparkle * 0.14 + pulse_boost * 0.26) * disc_mask * v_cam_fade;
		ALBEDO = col * (1.15 + pulse_boost * 0.70);
		ALPHA = clamp(alpha, 0.0, 0.62);
	}
}
