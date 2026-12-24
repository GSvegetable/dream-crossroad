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
	float t = TIME * 1.5;
	float w = vnoise(vec2(uv.x * 4.0 + 11.0, uv.y * 2.2 - t * 1.2));
	float w2 = vnoise(vec2(uv.x * 9.0 + 3.0, uv.y * 4.5 - t * 2.0));
	// 火舌：底部宽，往上收窄并被噪声扯歪、撕成几条
	float x = (uv.x - 0.5) * 2.0 + (w - 0.5) * 1.1 * uv.y;
	float width = mix(0.98, 0.10, pow(uv.y, 0.75));
	float body = clamp(1.0 - abs(x) / width, 0.0, 1.0);
	float tongues = smoothstep(0.30, 0.78, w2 + (1.0 - uv.y) * 0.6);
	float fade = 1.0 - smoothstep(0.50, 1.0, uv.y + (w - 0.5) * 0.35);
	float f = pow(body * tongues * fade, 1.15);
	vec3 hot = vec3(1.0, 0.92, 0.62);
	vec3 warm = vec3(1.0, 0.34, 0.04);
	vec3 c = mix(warm, hot, pow(f, 1.7));
	ALBEDO = c * f * intensity;
	ALPHA = 1.0;
}
