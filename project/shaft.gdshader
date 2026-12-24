shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled;
// 窗外街灯透过蚀刻玻璃在烟雾里拉出的光柱（Compatibility 渲染器没有体积雾，用加色面片糊出来）。
// 每片面片内部按横向切成若干明暗不同的光束，才不会糊成一团雾。

uniform vec3 color : source_color = vec3(0.50, 0.64, 1.0);
uniform float energy = 0.22;
uniform float seed = 0.0;

float hash11(float p) {
	p = fract(p * 0.1031);
	p *= p + 33.33;
	p *= p + p;
	return fract(p);
}

void fragment() {
	float across = 1.0 - abs(UV.x - 0.5) * 2.0;
	across = smoothstep(0.0, 1.0, across);
	float bx = UV.x * 13.0;
	float band = floor(bx);
	float streak = mix(0.22, 1.0, hash11(band + seed * 17.0));
	float fr = fract(bx);
	streak *= smoothstep(0.0, 0.45, fr) * smoothstep(1.0, 0.55, fr);
	float along = smoothstep(0.0, 0.05, UV.y) * (1.0 - smoothstep(0.20, 1.0, UV.y));
	float drift = 0.85 + 0.15 * sin(TIME * 0.3 + seed * 5.0 + band * 0.7);
	float facing = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.6);
	ALBEDO = color * energy * across * streak * along * drift * facing;
	ALPHA = 1.0;
}
