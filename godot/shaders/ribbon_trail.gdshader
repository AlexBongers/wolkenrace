shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

// Silky luminous fairy ribbon trail!
// UV.x = across ribbon width [0..1], UV.y = head (0) -> tail (1)
uniform float is_rainbow = 0.0;
uniform float boost_glow = 0.0;

vec3 rainbow_band(float u) {
	// Crisp yet silky 6-band pastel-vivid rainbow across width
	float x = clamp(u, 0.0, 1.0) * 5.0;
	vec3 c0 = vec3(1.00, 0.22, 0.46); // Rose
	vec3 c1 = vec3(1.00, 0.54, 0.14); // Orange
	vec3 c2 = vec3(1.00, 0.88, 0.18); // Gold
	vec3 c3 = vec3(0.18, 0.92, 0.54); // Mint
	vec3 c4 = vec3(0.16, 0.76, 1.00); // Sky
	vec3 c5 = vec3(0.66, 0.32, 1.00); // Violet
	vec3 col = mix(c0, c1, smoothstep(0.0, 1.0, x));
	col = mix(col, c2, smoothstep(1.0, 2.0, x));
	col = mix(col, c3, smoothstep(2.0, 3.0, x));
	col = mix(col, c4, smoothstep(3.0, 4.0, x));
	col = mix(col, c5, smoothstep(4.0, 5.0, x));
	return col;
}

void fragment() {
	float u = UV.x;
	float v = UV.y;

	// Soft feathered lateral edges & graceful head/tail dissolve
	float edge = smoothstep(0.0, 0.18, u) * smoothstep(1.0, 0.82, u);
	float head_fade = smoothstep(0.0, 0.08, v);
	float tail_fade = pow(clamp(1.0 - v, 0.0, 1.0), 1.65);

	// Flowing shimmer & twinkling stardust motes scrolling down the ribbon
	float shimmer = 0.5 + 0.5 * sin(v * 20.0 - TIME * 11.0 + u * 5.0);
	float mote = pow(max(0.0, sin(v * 34.0 - TIME * 16.0 + sin(u * 18.0) * 1.4) * sin(u * 22.0 + v * 10.0)), 6.0);

	vec3 col;
	float base_alpha;
	if (is_rainbow > 0.5) {
		col = rainbow_band(u);
		col = mix(col, vec3(1.0, 0.99, 0.96), mote * 0.65 + shimmer * 0.12 + boost_glow * 0.18);
		base_alpha = 0.78;
	} else {
		// Celestial golden core transitioning softly into royal-azure starlight aura!
		float center = exp(-pow((u - 0.5) * 3.4, 2.0));
		vec3 star_blue = vec3(0.24, 0.66, 1.00);
		vec3 star_gold = vec3(1.00, 0.90, 0.42);
		vec3 star_white = vec3(1.00, 0.98, 0.88);
		col = mix(star_blue, star_gold, clamp(center * 0.85 + (1.0 - v) * 0.35, 0.0, 1.0));
		col = mix(col, star_white, mote * 0.75 + center * shimmer * 0.25 + boost_glow * 0.20);
		base_alpha = 0.74;
	}

	float alpha = edge * head_fade * tail_fade * (base_alpha + boost_glow * 0.16);
	ALBEDO = col * (1.08 + boost_glow * 0.32);
	ALPHA = clamp(alpha, 0.0, 0.88);
}
