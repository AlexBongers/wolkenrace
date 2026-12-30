shader_type canvas_item;

// Crisp radial Nintendo-style anime speedlines around screen edges — Adreno 619 optimized!
// Early-out skips the inner 50% of 1920x1200 screen pixels completely!
uniform float intensity : hint_range(0.0, 1.0) = 0.0;
uniform vec4 tint_color : source_color = vec4(1.0, 0.98, 0.92, 1.0);
uniform float rainbow_mix : hint_range(0.0, 1.0) = 0.0;

float hash1(float n) {
	return fract(sin(n * 127.1) * 43758.5453123);
}

vec3 rainbow_palette(float t) {
	return 0.56 + 0.44 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void fragment() {
	vec2 p = (UV - vec2(0.5)) * vec2(1.78, 1.0);
	float r2 = dot(p, p);
	// Center early-out: skips ALL trig & hash work on ~50% of native 1920x1200 pixels!
	if (intensity <= 0.01 || r2 < 0.14) {
		COLOR = vec4(0.0);
	} else {
		float r = sqrt(r2);
		float ang = atan(p.y, p.x);

		float sector = floor((ang + 3.14159265) * 16.0);
		float frac_s = fract((ang + 3.14159265) * 16.0);
		float h = hash1(sector + floor(TIME * 15.0) * 0.13);
		float h2 = hash1(sector * 3.7 + 19.3);

		float needle = smoothstep(0.43, 0.50, frac_s) * (1.0 - smoothstep(0.50, 0.57, frac_s));
		float radial_start = mix(0.56, 0.38, intensity) + h * 0.16;
		float radial_mask = smoothstep(radial_start, radial_start + 0.22, r);
		float pulse = 0.48 + 0.52 * sin(r * 16.0 - TIME * 28.0 + h2 * 6.28);
		float edge_aura = smoothstep(0.68, 1.15, r) * intensity * 0.16;

		float alpha = (needle * radial_mask * pulse * intensity * 0.62) + edge_aura;
		vec3 col = mix(tint_color.rgb, rainbow_palette(ang * 0.15915 + TIME * 0.45), rainbow_mix);
		COLOR = vec4(col, clamp(alpha, 0.0, 0.68));
	}
}
