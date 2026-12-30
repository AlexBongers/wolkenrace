shader_type sky;

// Dreamy Nintendo/Pixar storybook sky for all 3 Wolkenrace courses!
// Supports sunny cirrus wisps, golden-hour sunset bloom, and starry Aurora Borealis night!
// Zero texture fetches -> ultra-fast on mobile OpenGL ES 3.0 & Vulkan!

uniform vec3 sky_top : source_color = vec3(0.10, 0.44, 0.92);
uniform vec3 sky_mid : source_color = vec3(0.28, 0.68, 0.98);
uniform vec3 sky_horizon : source_color = vec3(0.70, 0.90, 1.00);
uniform vec3 ground_bottom : source_color = vec3(0.32, 0.64, 0.94);

uniform vec3 sun_dir = vec3(0.35, 0.52, -0.78);
uniform vec3 sun_color : source_color = vec3(1.00, 0.95, 0.78);
uniform float sun_glow_strength = 0.65;

uniform float cirrus_strength = 0.35;
uniform vec3 cirrus_color : source_color = vec3(1.0, 0.99, 0.96);

uniform float starry_amount = 0.0;
uniform float aurora_strength = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float y = d.y;

	// Smooth 3-stop storybook sky gradient
	vec3 col;
	if (y >= 0.0) {
		float t_low = smoothstep(0.0, 0.34, y);
		float t_hi = smoothstep(0.24, 0.88, y);
		col = mix(sky_horizon, sky_mid, t_low);
		col = mix(col, sky_top, t_hi);
	} else {
		float tg = smoothstep(0.0, -0.35, y);
		col = mix(sky_horizon, ground_bottom, tg);
	}

	// Soft luminous sun / atmospheric glow near horizon
	vec3 sdir = normalize(sun_dir);
	float sun_dot = max(dot(d, sdir), 0.0);
	float sun_halo = pow(sun_dot, 7.0) * 0.42 + pow(sun_dot, 48.0) * 0.58;
	float sun_disc = smoothstep(0.9975, 0.9992, sun_dot) * 0.95;
	col += sun_color * (sun_halo * sun_glow_strength + sun_disc * (1.0 - starry_amount * 0.85));

	// Gentle drifting high-altitude cirrus wisps (day & sunset!)
	if (cirrus_strength > 0.01 && y > 0.04) {
		vec2 dome_uv = d.xz / (y + 0.38);
		float w1 = sin(dome_uv.x * 1.45 + TIME * 0.018 + sin(dome_uv.y * 1.2) * 0.8);
		float w2 = cos(dome_uv.y * 1.95 - TIME * 0.014 + dome_uv.x * 0.65);
		float wisp = smoothstep(0.32, 0.92, 0.5 + 0.5 * w1 * w2);
		float band = smoothstep(0.05, 0.25, y) * (1.0 - smoothstep(0.55, 0.90, y));
		col = mix(col, cirrus_color, wisp * band * cirrus_strength * 0.48);
	}

	// Magical Aurora Borealis curtains & twinkling starfield on Starry Night!
	if (starry_amount > 0.01 && y > 0.02) {
		// Soft Milky Way indigo-violet glow band
		float mw = exp(-pow((d.x * 0.65 + d.z * 0.45 - 0.15) * 2.8, 2.0)) * smoothstep(0.05, 0.45, y);
		col += vec3(0.14, 0.12, 0.34) * mw * starry_amount;

		// Waving emerald-aqua-orchid Aurora ribbons!
		if (aurora_strength > 0.01) {
			float az = atan(d.x, -d.z);
			float wave = sin(az * 2.4 + TIME * 0.22) * 0.10 + sin(az * 5.2 - TIME * 0.34) * 0.045;
			float ribbon_y = 0.28 + wave;
			float curtain = exp(-pow((y - ribbon_y) * 9.5, 2.0)) * (0.60 + 0.40 * sin(az * 9.0 + TIME * 0.55));
			float curtain2 = exp(-pow((y - (ribbon_y + 0.13 + sin(az * 3.1 - TIME * 0.18) * 0.06)) * 11.0, 2.0)) * (0.55 + 0.45 * cos(az * 7.5 - TIME * 0.42));
			vec3 aur_c1 = mix(vec3(0.16, 0.96, 0.72), vec3(0.32, 0.68, 1.0), 0.5 + 0.5 * sin(az * 1.8 + TIME * 0.15));
			vec3 aur_c2 = mix(vec3(0.66, 0.34, 1.0), vec3(1.0, 0.44, 0.84), 0.5 + 0.5 * cos(az * 2.2 - TIME * 0.12));
			col += (aur_c1 * curtain * 0.42 + aur_c2 * curtain2 * 0.30) * aurora_strength * smoothstep(0.04, 0.18, y);
		}

		// Crisp twinkling procedural distant stars
		vec2 suv = vec2(atan(d.x, d.z) * 28.0, asin(clamp(y, 0.0, 1.0)) * 56.0);
		vec2 cell = floor(suv);
		vec2 f = fract(suv) - 0.5;
		float rnd = hash21(cell);
		if (rnd > 0.83) {
			vec2 jitter = vec2(hash21(cell + 17.3), hash21(cell + 43.1)) - 0.5;
			float dist = length(f - jitter * 0.55);
			float size = mix(0.04, 0.11, fract(rnd * 31.7));
			float star = smoothstep(size, size * 0.15, dist);
			float twink = 0.62 + 0.38 * sin(TIME * (2.2 + fract(rnd * 19.3) * 3.5) + rnd * 62.8);
			vec3 st_col = mix(vec3(0.84, 0.92, 1.0), vec3(1.0, 0.94, 0.72), fract(rnd * 73.1));
			col += st_col * star * twink * starry_amount * smoothstep(0.04, 0.22, y) * 1.15;
		}
	}

	COLOR = col;
}
