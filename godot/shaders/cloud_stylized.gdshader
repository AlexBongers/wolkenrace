shader_type spatial;
render_mode unshaded, cull_back;

// Storybook plush cumulus cloud shader for Wolkenrace!
// - Dynamic course-themed sunlit top, warm/cool shaded belly & silver-lining Fresnel rim
// - Smooth aerial horizon fog blend for lush Pixar depth
// - Smooth 4x4 Bayer camera-proximity fade so NO cloud ever blocks the camera view!
// - Zero texture reads -> ultra-fast on mobile Adreno 619 (GL Compatibility & Forward+)!

uniform vec3 top_color : source_color = vec3(0.96, 0.97, 0.98);
uniform vec3 mid_color : source_color = vec3(0.86, 0.92, 0.98);
uniform vec3 shadow_color : source_color = vec3(0.58, 0.74, 0.94);
uniform vec3 rim_color : source_color = vec3(1.00, 0.97, 0.88);
uniform vec3 fog_color : source_color = vec3(0.70, 0.89, 1.00);
uniform vec3 sun_dir = vec3(0.35, 0.65, -0.66);
uniform float rim_strength = 0.34;
uniform float cam_fade_near = 3.2;
uniform float cam_fade_far = 7.6;
uniform float fog_begin = 210.0;
uniform float fog_end = 780.0;

varying vec3 v_world_pos;
varying vec3 v_world_norm;

float bayer4(vec2 frag_pos) {
	int x = int(mod(frag_pos.x, 4.0));
	int y = int(mod(frag_pos.y, 4.0));
	int idx = x + y * 4;
	float m[16] = float[16](
		0.03125, 0.53125, 0.15625, 0.65625,
		0.78125, 0.28125, 0.90625, 0.40625,
		0.21875, 0.71875, 0.09375, 0.59375,
		0.96875, 0.46875, 0.84375, 0.34375
	);
	return m[idx];
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_norm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	float cam_dist = distance(v_world_pos, CAMERA_POSITION_WORLD);
	if (cam_dist < cam_fade_far) {
		float vis = smoothstep(cam_fade_near, cam_fade_far, cam_dist);
		if (vis < bayer4(FRAGCOORD.xy)) {
			discard;
		}
	}

	vec3 n = normalize(v_world_norm);
	vec3 l = normalize(sun_dir);
	vec3 v = normalize(CAMERA_POSITION_WORLD - v_world_pos);

	float ndl = dot(n, l) * 0.5 + 0.5;
	float up_grad = clamp(n.y * 0.5 + 0.5, 0.0, 1.0);
	float light_t = clamp(ndl * 0.58 + up_grad * 0.42, 0.0, 1.0);

	vec3 col = mix(shadow_color, mid_color, smoothstep(0.12, 0.58, light_t));
	col = mix(col, top_color, smoothstep(0.52, 0.94, light_t));

	float fresnel = pow(1.0 - max(dot(n, v), 0.0), 2.6);
	float backlit = 0.45 + 0.55 * max(dot(n, l) * 0.5 + 0.5, 0.0);
	col = mix(col, rim_color, fresnel * backlit * rim_strength);

	// Soft aerial depth haze melting distant clouds seamlessly into the horizon!
	float fog_t = smoothstep(fog_begin, fog_end, cam_dist);
	col = mix(col, fog_color, fog_t * 0.72);

	ALBEDO = col;
}
