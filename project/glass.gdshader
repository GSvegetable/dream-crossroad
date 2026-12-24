shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_schlick_ggx;
// 蚀刻/磨砂玻璃：半透明 + 背光自发光（窗外街灯）。

uniform sampler2D pattern_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(0.60, 0.66, 0.62);
uniform vec3 glow : source_color = vec3(0.40, 0.55, 0.80);
uniform float glow_energy = 0.6;
uniform float alpha = 0.30;
uniform float pattern_mix = 1.0;
uniform float rough = 0.25;

void fragment() {
	float p = pattern_mix > 0.0 ? texture(pattern_tex, UV).r : 0.5;
	ALBEDO = tint;
	ALPHA = clamp(alpha + p * 0.45 * pattern_mix, 0.0, 1.0);
	EMISSION = glow * glow_energy * (0.55 + 0.9 * p);
	ROUGHNESS = rough;
	SPECULAR = 0.6;
	METALLIC = 0.0;
}
