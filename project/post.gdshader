shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float vignette_strength = 0.42;
uniform float grain_amount = 0.030;
uniform float aberration = 1.5;
uniform float saturation = 0.93;
uniform vec3 tint : source_color = vec3(1.0, 0.95, 0.88);
// 0 = Compatibility（网页版）：screen texture 是色调映射后的显示值
// 1 = Forward+/Mobile（安卓）：screen texture 是线性 HDR，曝光与 AgX 在这张卡之后才做
uniform int hdr_mode = 0;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 c = uv - vec2(0.5);
	float d = length(c);
	float ab = aberration * 0.0018 * d * d;
	vec3 col;
	col.r = texture(screen_tex, uv + c * ab).r;
	col.g = texture(screen_tex, uv).g;
	col.b = texture(screen_tex, uv - c * ab).b;
	float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
	col = mix(vec3(lum), col, saturation);
	col *= tint;
	// 暗部抬一点：这间屋子不该有死黑
	// 显示值空间抬 0.03 是抬 3%；线性 HDR 里抬同样的量会被曝光和 AgX 放大近十倍，
	// 房间会发灰发闷，所以那边换成线性域里等效的小量。
	if (hdr_mode == 1) {
		col += vec3(0.0016, 0.0013, 0.0011) * (1.0 - clamp(lum * 2.0, 0.0, 1.0));
	} else {
		col += vec3(0.030, 0.025, 0.021) * (1.0 - clamp(lum * 2.0, 0.0, 1.0));
	}
	float v = smoothstep(1.05, 0.25, d);
	col *= mix(1.0, v, vignette_strength);
	float g = hash21(uv * vec2(1920.0, 1080.0) + vec2(TIME * 41.0, TIME * 23.0)) - 0.5;
	col += g * grain_amount * (hdr_mode == 1 ? 0.25 : 1.0);
	COLOR = vec4(max(col, vec3(0.0)), 1.0);
}