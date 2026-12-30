shader_type sky;

// Adreno 619 optimized Nintendo/Pixar storybook sky for all 3 Wolkenrace courses!
// Fast polynomial falloffs (no exp/pow/atan/asin SFU stalls) + zero texture fetches!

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

float fast_bell(float x) {
	float t = max(0.0, 1.0 - x * x);
	return t * t;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float y = d.y;

	vec3 col;
	if (y >= 0.0) {
		col = mix(sky_horizon, sky_mid, smoothstep(0.0, 0.34, y));
		col = mix(col, sky_top, smoothstep(0.24, 0.88, y));
	} else {
		col = mix(sky_horizon, ground_bottom, smoothstep(0.0, -0.35, y));
	}

	// Fast multiply-chain sun glow (replaces expensive pow() on mobile!)
	float sd = max(dot(d, normalize(sun_dir)), 0.0);
	float s2 = sd * sd;
	float s4 = s2 * s2;
	float s8 = s4 * s4;
	float s32 = s8 * s8 * s8 * s8;
	float sun_halo = s8 * 0.44 + s32 * 0.56;
	float sun_disc = smoothstep(0.9975, 0.9992, sd) * 0.95;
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

	// Magical Aurora Borealis curtains & twinkling starfield on Starry Night (zero atan/asin/exp!)
	if (starry_amount > 0.01 && y > 0.03) {
		float y_vis = smoothstep(0.04, 0.20, y);
		float mw = fast_bell((d.x * 0.65 + d.z * 0.45 - 0.15) * 1.75) * y_vis;
		col += vec3(0.14, 0.12, 0.34) * mw * starry_amount;

		if (aurora_strength > 0.01) {
			float phase = d.x * 2.8 - d.z * 1.6;
			float wave = sin(phase + TIME * 0.22) * 0.10 + sin(phase * 2.1 - TIME * 0.34) * 0.045;
			float ry = 0.28 + wave;
			float c1 = fast_bell((y - ry) * 6.5) * (0.62 + 0.38 * sin(phase * 3.4 + TIME * 0.55));
			float c2 = fast_bell((y - (ry + 0.13 + sin(phase * 1.3 - TIME * 0.18) * 0.06)) * 7.2) * (0.58 + 0.42 * cos(phase * 2.8 - TIME * 0.42));
			vec3 aur_c1 = mix(vec3(0.16, 0.96, 0.72), vec3(0.32, 0.68, 1.0), 0.5 + 0.5 * sin(phase + TIME * 0.15));
			vec3 aur_c2 = mix(vec3(0.66, 0.34, 1.0), vec3(1.0, 0.44, 0.84), 0.5 + 0.5 * cos(phase * 1.2 - TIME * 0.12));
			col += (aur_c1 * c1 * 0.42 + aur_c2 * c2 * 0.30) * aurora_strength * y_vis;
		}

		// Fast planar-projected twinkling distant stars (zero atan/asin!)
		vec2 suv = (d.xz / (y + 0.34)) * 24.0;
		vec2 cell = floor(suv);
		vec2 f = fract(suv) - 0.5;
		float rnd = hash21(cell);
		if (rnd > 0.84) {
			vec2 jitter = vec2(hash21(cell + 17.3), hash21(cell + 43.1)) - 0.5;
			vec2 dv = f - jitter * 0.55;
			float d2 = dot(dv, dv);
			float star = smoothstep(0.012, 0.0008, d2);
			float twink = 0.64 + 0.36 * sin(TIME * (2.4 + fract(rnd * 19.3) * 3.2) + rnd * 62.8);
			vec3 st_col = mix(vec3(0.84, 0.92, 1.0), vec3(1.0, 0.94, 0.72), fract(rnd * 73.1));
			col += st_col * star * twink * starry_amount * y_vis * 1.15;
		}
	}

	COLOR = col;
}
