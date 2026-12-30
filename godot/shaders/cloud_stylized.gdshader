shader_type spatial;
render_mode unshaded, cull_back;

// Ultra-fast Adreno 619 TBDR storybook cloud shader!
// - Zero discard -> 100% Hardware Early-Z / LRZ enabled on mobile GPUs!
// - Smooth vertex-lit 3-stop painterly cloud gradient + Fresnel rim + aerial fog ->
//   1-instruction fragment shader (`ALBEDO = v_col`) across half the screen!

uniform vec3 top_color : source_color = vec3(0.96, 0.97, 0.98);
uniform vec3 mid_color : source_color = vec3(0.86, 0.92, 0.98);
uniform vec3 shadow_color : source_color = vec3(0.58, 0.74, 0.94);
uniform vec3 rim_color : source_color = vec3(1.00, 0.97, 0.88);
uniform vec3 fog_color : source_color = vec3(0.70, 0.89, 1.00);
uniform vec3 sun_dir = vec3(0.35, 0.65, -0.66);
uniform float rim_strength = 0.34;
uniform float fog_begin = 210.0;
uniform float fog_end = 780.0;

varying vec3 v_col;

void vertex() {
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 n = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 l = normalize(sun_dir);
	vec3 to_cam = CAMERA_POSITION_WORLD - world_pos;
	float cam_dist = length(to_cam);
	vec3 v = to_cam / max(cam_dist, 0.001);

	float ndl = dot(n, l) * 0.5 + 0.5;
	float up_grad = clamp(n.y * 0.5 + 0.5, 0.0, 1.0);
	float light_t = clamp(ndl * 0.58 + up_grad * 0.42, 0.0, 1.0);

	vec3 col = mix(shadow_color, mid_color, smoothstep(0.12, 0.58, light_t));
	col = mix(col, top_color, smoothstep(0.52, 0.94, light_t));

	float f1 = 1.0 - max(dot(n, v), 0.0);
	float fresnel = f1 * f1 * f1;
	float backlit = 0.45 + 0.55 * ndl;
	col = mix(col, rim_color, fresnel * backlit * rim_strength);

	float fog_t = smoothstep(fog_begin, fog_end, cam_dist);
	v_col = mix(col, fog_color, fog_t * 0.72);
}

void fragment() {
	ALBEDO = v_col;
}
