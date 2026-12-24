shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform float intensity = 1.0;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void fragment() {
	vec2 uv = UV;
	float t = TIME * 1.9;
	float n = vnoise(vec2(uv.x * 3.4, uv.y * 1.8 - t));
	float n2 = vnoise(vec2(uv.x * 7.0 + 3.0, uv.y * 3.2 - t * 1.6));
	// 火苗：底部宽，顶部被噪声撕开
	float body = 1.0 - abs(uv.x - 0.5 + (n - 0.5) * 0.34) * 1.75;
	float top = 1.0 - smoothstep(0.32, 1.02, uv.y + (n2 - 0.5) * 0.34);
	float f = clamp(body, 0.0, 1.0) * clamp(top, 0.0, 1.0);
	f = pow(f, 1.25);
	vec3 hot = vec3(1.0, 0.95, 0.72);
	vec3 warm = vec3(1.0, 0.40, 0.06);
	vec3 c = mix(warm, hot, pow(f, 2.4));
	ALBEDO = c * f * intensity * 1.05;
	ALPHA = 1.0;
}