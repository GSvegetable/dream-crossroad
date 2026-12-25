shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_schlick_ggx;
// 蚀刻/磨砂玻璃：半透明 + 背光自发光（窗外街灯）。
// 夜里从屋里看窗，玻璃主要是屋内的镜像 —— 用烘好的室内全景按菲涅尔加权反上来。

uniform sampler2D pattern_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D pano_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(0.60, 0.66, 0.62);
uniform vec3 glow : source_color = vec3(0.40, 0.55, 0.80);
uniform float glow_energy = 0.6;
uniform float alpha = 0.30;
uniform float pattern_mix = 1.0;
uniform float rough = 0.25;
uniform float pano_strength = 0.85;

// 等距柱状全景采样（u 常数由 calib_pano.py 标定）
vec3 pano_lookup(sampler2D tex, vec3 dir) {
	float u = fract(atan(dir.z, dir.x) * 0.15915494 + 0.75);
	float v = acos(clamp(dir.y, -1.0, 1.0)) * 0.31830989;
	return texture(tex, vec2(u, v)).rgb;
}

void fragment() {
	float p = pattern_mix > 0.0 ? texture(pattern_tex, UV).r : 0.5;
	ALBEDO = tint;
	ALPHA = clamp(alpha + p * 0.45 * pattern_mix, 0.0, 1.0);
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float fres = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0);
	vec3 env = pano_lookup(pano_tex, reflect(-v, n));
	EMISSION = glow * glow_energy * (0.55 + 0.9 * p) + env * fres * pano_strength;
	ROUGHNESS = rough;
	SPECULAR = 0.6;
	METALLIC = 0.0;
}
